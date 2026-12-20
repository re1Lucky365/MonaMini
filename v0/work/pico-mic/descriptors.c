#include <string.h>
#include "tusb.h"
#include "pico/unique_id.h"

static const tusb_desc_device_t device = {
    .bLength = sizeof(tusb_desc_device_t),
    .bDescriptorType = TUSB_DESC_DEVICE,
    .bcdUSB = 0x0200,
    .bDeviceClass = TUSB_CLASS_MISC, .bDeviceSubClass = 2, .bDeviceProtocol = 1,
    .bMaxPacketSize0 = CFG_TUD_ENDPOINT0_SIZE,
    .idVendor = 0xcafe,   // TinyUSB example IDs for local prototypes
    .idProduct = 0x4004,
    .bcdDevice = 0x0300,
    .iManufacturer = 1, .iProduct = 2, .iSerialNumber = 3,
    .bNumConfigurations = 1,
};
static const uint8_t report[] = { TUD_HID_REPORT_DESC_KEYBOARD() };
static const uint8_t config[] = {
    TUD_CONFIG_DESCRIPTOR(1, 4, 0, TUD_CONFIG_DESC_LEN + TUD_HID_DESC_LEN + TUD_AUDIO_SPEAKER_STEREO_FB_DESC_LEN, 0, 400),
    TUD_HID_DESCRIPTOR(0, 2, HID_ITF_PROTOCOL_KEYBOARD, sizeof(report), 0x81, 8, 10),
    TUD_AUDIO_SPEAKER_STEREO_FB_DESCRIPTOR(1, 4, 2, 16, 0x02, CFG_TUD_AUDIO_FUNC_1_EP_OUT_SZ_MAX, 0x83, 3),
};

_Static_assert(sizeof(config) == TUD_CONFIG_DESC_LEN + TUD_HID_DESC_LEN + CFG_TUD_AUDIO_FUNC_1_DESC_LEN, "USB descriptor size mismatch");
uint8_t const *tud_descriptor_device_cb(void) { return (const uint8_t *)&device; }
uint8_t const *tud_descriptor_configuration_cb(uint8_t index) { return config; }
uint8_t const *tud_hid_descriptor_report_cb(uint8_t instance) { return report; }

uint16_t const *tud_descriptor_string_cb(uint8_t index, uint16_t langid) {
    static uint16_t result[32];
    if (index == 0) {
        result[0] = (TUSB_DESC_STRING << 8) | 4;
        result[1] = 0x0409;
        return result;
    }
    char serial[2 * PICO_UNIQUE_BOARD_ID_SIZE_BYTES + 1];
    const char *value;
    switch (index) {
        case 1: value = "Mona"; break;
        case 2: value = "Pico 2 Keypad"; break;
        case 4: value = "Mona Stereo"; break;
        case 5: value = "Mona INMP441"; break;
        case 3:
            pico_get_unique_board_id_string(serial, sizeof(serial));
            value = serial;
            break;
        default: return NULL;
    }
    size_t count = strlen(value);
    if (count > 31) count = 31;
    for (size_t i = 0; i < count; ++i) result[1 + i] = (uint8_t)value[i];
    result[0] = (TUSB_DESC_STRING << 8) | (2 + 2 * count);
    return result;
}
