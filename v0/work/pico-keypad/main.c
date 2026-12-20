#include <string.h>
#include "pico/stdlib.h"
#include "tusb.h"

bool get_bootsel_button(void);
static bool pressed, reported;

static hid_keyboard_report_t keyboard_report(void) {
    hid_keyboard_report_t report = {0};
    if (pressed) report.keycode[0] = HID_KEY_F13;
    return report;
}

uint16_t tud_hid_get_report_cb(uint8_t instance, uint8_t id, hid_report_type_t type,
                               uint8_t *buf, uint16_t len) {
    if (type != HID_REPORT_TYPE_INPUT || id != 0) return 0;
    hid_keyboard_report_t report = keyboard_report();
    if (len > sizeof(report)) len = sizeof(report);
    memcpy(buf, &report, len);
    return len;
}

void tud_hid_set_report_cb(uint8_t instance, uint8_t id, hid_report_type_t type,
                           uint8_t const *buf, uint16_t len) {}

int main(void) {
    gpio_init(PICO_DEFAULT_LED_PIN);
    gpio_set_dir(PICO_DEFAULT_LED_PIN, GPIO_OUT);
    tusb_rhport_init_t usb = {.role = TUSB_ROLE_DEVICE, .speed = TUSB_SPEED_FULL};
    tusb_init(0, &usb);
    bool last_sample = false;
    uint32_t changed_at = 0, sampled_at = 0;
    for (;;) {
        tud_task();
        uint32_t now = to_ms_since_boot(get_absolute_time());
        if (now - sampled_at >= 4) {
            sampled_at = now;
            bool sample = get_bootsel_button();
            if (sample != last_sample) {
                last_sample = sample;
                changed_at = now;
            }
            if (now - changed_at >= 20) pressed = sample;
            gpio_put(PICO_DEFAULT_LED_PIN, pressed);
        }
        if (!tud_mounted()) {
            reported = false;
        } else if (reported != pressed && tud_hid_ready()) {
            hid_keyboard_report_t report = keyboard_report();
            if (tud_hid_report(0, &report, sizeof(report))) reported = pressed;
        }
    }
}
