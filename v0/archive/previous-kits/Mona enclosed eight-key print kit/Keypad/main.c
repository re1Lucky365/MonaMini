#include <string.h>
#include "pico/stdlib.h"
#include "tusb.h"
#include "hardware/uart.h"

bool get_bootsel_button(void);

enum { switch_count = 8, key_count = switch_count + 1, debounce_ms = 20 };
static const uint8_t pins[switch_count] = {0, 1, 2, 3, 4, 5, 6, 7};
static const uint8_t usages[key_count] = {
    HID_KEY_1, HID_KEY_2, HID_KEY_3, HID_KEY_4, HID_KEY_5, HID_KEY_6, HID_KEY_7, HID_KEY_8, HID_KEY_F13,
};

struct key_state {
    bool sampled;
    bool pressed;
    uint32_t changed_at;
};
static struct key_state keys[key_count];
static hid_keyboard_report_t current;

static uint16_t scan_keys(uint32_t now) {
    hid_keyboard_report_t next = {0};
    unsigned count = 0;
    uint16_t mask = 0;
    for (unsigned i = 0; i < key_count; ++i) {
        bool sample = i == switch_count ? get_bootsel_button() : !gpio_get(pins[i]);
        struct key_state *key = &keys[i];
        if (sample != key->sampled) {
            key->sampled = sample;
            key->changed_at = now;
        }
        if (now - key->changed_at >= debounce_ms) key->pressed = sample;
        if (key->pressed) {
            mask |= 1u << i;
            if (count < sizeof(next.keycode)) next.keycode[count] = usages[i];
            ++count;
        }
    }
    if (count > sizeof(next.keycode)) {
        // USB boot keyboards report ErrorRollOver when more than six keys are down.
        memset(next.keycode, 0x01, sizeof(next.keycode));
    }
    gpio_put(PICO_DEFAULT_LED_PIN, count != 0);
    current = next;
    return mask;
}

uint16_t tud_hid_get_report_cb(uint8_t instance, uint8_t id, hid_report_type_t type,
                               uint8_t *buf, uint16_t len) {
    if (type != HID_REPORT_TYPE_INPUT || id != 0) return 0;
    if (len > sizeof(current)) len = sizeof(current);
    memcpy(buf, &current, len);
    return len;
}

void tud_hid_set_report_cb(uint8_t instance, uint8_t id, hid_report_type_t type,
                           uint8_t const *buf, uint16_t len) {}

int main(void) {
    for (unsigned i = 0; i < switch_count; ++i) {
        gpio_init(pins[i]);
        gpio_set_dir(pins[i], GPIO_IN);
        gpio_pull_up(pins[i]);
    }
    gpio_init(PICO_DEFAULT_LED_PIN);
    gpio_set_dir(PICO_DEFAULT_LED_PIN, GPIO_OUT);
    uart_init(uart1, 115200);
    gpio_set_function(8, GPIO_FUNC_UART);
    uint32_t last_frame = 0;
    uint16_t sent_mask = 0xffff;
    tusb_rhport_init_t usb = {.role = TUSB_ROLE_DEVICE, .speed = TUSB_SPEED_FULL};
    tusb_init(0, &usb);

    hid_keyboard_report_t sent = {0};
    bool was_mounted = false;
    uint32_t sampled_at = 0;
    for (;;) {
        tud_task();
        uint32_t now = to_ms_since_boot(get_absolute_time());
        if (now - sampled_at >= 4) {
            sampled_at = now;
            uint16_t mask = scan_keys(now);
            if (mask != sent_mask || now - last_frame >= 100) {
                // Idle heartbeats let the Pi release held keys if this cable disconnects.
                uint8_t low = mask & 0xff;
                uint8_t high = mask >> 8;
                uint8_t frame[] = {0xa5, 0x5a, low, high, (uint8_t)(0xff ^ low ^ high)};
                uart_write_blocking(uart1, frame, sizeof(frame));
                sent_mask = mask;
                last_frame = now;
            }
        }
        if (!tud_mounted()) {
            was_mounted = false;
        } else if ((!was_mounted || memcmp(&current, &sent, sizeof(sent)) != 0) && tud_hid_ready()) {
            if (tud_hid_report(0, &current, sizeof(current))) {
                sent = current;
                was_mounted = true;
            }
        }
    }
}
