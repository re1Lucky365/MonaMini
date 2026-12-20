// SPDX-License-Identifier: GPL-2.0
/* Connect the LCDWiki MPI3501 to the UP 7000's Pi-compatible GPIO chip. */
#include <linux/device.h>
#include <linux/dmi.h>
#include <linux/gpio/machine.h>
#include <linux/module.h>
#include <linux/platform_device.h>
#include <linux/spi/spi.h>
#include <linux/spi/spi_gpio.h>

#define UP_GPIO "Raspberry Pi compatible UP GPIO"
#define PANEL_BUS 35

/* Chip offsets are BCM numbers in the UP vendor driver, not header positions. */
static struct gpiod_lookup_table bus_gpios = {
    .dev_id = "spi_gpio.35",
    .table = {
        GPIO_LOOKUP(UP_GPIO, 11, "sck", GPIO_ACTIVE_HIGH),  /* pin 23 */
        GPIO_LOOKUP(UP_GPIO, 10, "mosi", GPIO_ACTIVE_HIGH), /* pin 19 */
        GPIO_LOOKUP(UP_GPIO, 9, "miso", GPIO_ACTIVE_HIGH),  /* pin 21 */
        /* spi_gpio's platform-data path drives the physical CS levels itself. */
        GPIO_LOOKUP_IDX(UP_GPIO, 8, "cs", 0, GPIO_ACTIVE_HIGH), /* pin 24, LCD */
        GPIO_LOOKUP_IDX(UP_GPIO, 7, "cs", 1, GPIO_ACTIVE_HIGH), /* pin 26, touch */
        {}
    }
};

static struct gpiod_lookup_table panel_gpios = {
    .dev_id = "spi35.0",
    .table = {
        GPIO_LOOKUP(UP_GPIO, 24, "dc", GPIO_ACTIVE_HIGH),   /* pin 18 */
        /* drm_mipi_dbi drives reset low, then high using logical values. */
        GPIO_LOOKUP(UP_GPIO, 25, "reset", GPIO_ACTIVE_HIGH), /* pin 22 */
        {}
    }
};

static const struct spi_gpio_platform_data bus_data = { .num_chipselect = 2 };
static struct platform_device *bus_device;
static struct spi_device *panel;

static int __init up7000_lcd_init(void)
{
    struct spi_board_info info = {
        .modalias = "ili9486",
        .chip_select = 0,
        .max_speed_hz = 4000000,
        .mode = SPI_MODE_0,
    };
    struct device *host;
    int ret;

    if (!dmi_match(DMI_BOARD_NAME, "UP-ADLN01") || !dmi_match(DMI_SYS_VENDOR, "AAEON"))
        return -ENODEV;

    gpiod_add_lookup_table(&bus_gpios);
    gpiod_add_lookup_table(&panel_gpios);
    bus_device = platform_device_register_data(NULL, "spi_gpio", PANEL_BUS,
                                               &bus_data, sizeof(bus_data));
    if (IS_ERR(bus_device)) {
        ret = PTR_ERR(bus_device);
        goto remove_tables;
    }
    host = device_find_child_by_name(&bus_device->dev, "spi35");
    if (!host) {
        ret = -ENODEV;
        goto remove_bus;
    }
    panel = spi_new_device(container_of(host, struct spi_controller, dev), &info);
    put_device(host);
    if (panel)
        return 0;
    ret = -ENODEV;
remove_bus:
    platform_device_unregister(bus_device);
remove_tables:
    gpiod_remove_lookup_table(&panel_gpios);
    gpiod_remove_lookup_table(&bus_gpios);
    return ret;
}

static void __exit up7000_lcd_exit(void)
{
    spi_unregister_device(panel);
    platform_device_unregister(bus_device);
    gpiod_remove_lookup_table(&panel_gpios);
    gpiod_remove_lookup_table(&bus_gpios);
}

module_init(up7000_lcd_init);
module_exit(up7000_lcd_exit);
MODULE_SOFTDEP("pre: upboard_fpga pinctrl_upboard spi_gpio ili9486");
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("UP 7000 header binding for the MPI3501 LCD");
