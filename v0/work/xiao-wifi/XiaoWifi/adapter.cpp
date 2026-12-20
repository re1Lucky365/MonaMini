// A USB network adapter following Espressif's tusb_ncm Wi-Fi station example.
// The router supplies the host's IP address. The station handles only its own traffic.
#include <Arduino.h>
#include <USB.h>
#include <USBCDC.h>
#include <atomic>
#include "esp32-hal-tinyusb.h"
#include "device/usbd_pvt.h"
#include "esp_event.h"
#include "esp_mac.h"
#include "esp_wifi.h"
#include "esp_private/wifi.h"

static constexpr char ssid[] = "YOUR_WIFI_SSID";
static USBCDC control;
static std::atomic<bool> associated{false};
static std::atomic<int> reason{0};
static char macString[13];
static esp_err_t radioError;
static bool configured;
static char command[145];
static size_t used;

static uint16_t networkDescriptor(uint8_t *dst, uint8_t *itf) {
    uint8_t name = tinyusb_add_string_descriptor("Wi-Fi network");
    uint8_t mac = tinyusb_add_string_descriptor(macString);
    uint8_t bulk = tinyusb_get_free_duplex_endpoint();
    uint8_t notification = tinyusb_get_free_in_endpoint();
    if (!name || !mac || !bulk || !notification) return 0;
    uint8_t desc[] = {TUD_CDC_NCM_DESCRIPTOR(*itf, name, mac, uint8_t(0x80 | notification),
                           16, bulk, uint8_t(0x80 | bulk), 64, 1514, 16, 0)};
    *itf += 2;
    memcpy(dst, desc, sizeof(desc));
    return sizeof(desc);
}

struct ReceivedFrame { void *data; void *driverBuffer; uint16_t length; };

static void sendToHost(void *arg) {
    auto *frame = static_cast<ReceivedFrame *>(arg);
    if (tud_ready() && tud_network_can_xmit(frame->length)) {
        tud_network_xmit(frame->data, frame->length);
    }
    esp_wifi_internal_free_rx_buffer(frame->driverBuffer);
    free(frame);
}

static esp_err_t wifiReceived(void *data, uint16_t length, void *driverBuffer) {
    auto *frame = static_cast<ReceivedFrame *>(malloc(sizeof(ReceivedFrame)));
    if (frame && length <= 1514 && tud_ready()) {
        *frame = {data, driverBuffer, length};
        usbd_defer_func(sendToHost, frame, false);
    } else {
        esp_wifi_internal_free_rx_buffer(driverBuffer);
        free(frame);
    }
    return ESP_OK;
}

extern "C" bool tud_network_recv_cb(const uint8_t *src, uint16_t size) {
    if (associated && size >= 14 && size <= 1514)
        esp_wifi_internal_tx(WIFI_IF_STA, const_cast<uint8_t *>(src), size);
    tud_network_recv_renew();
    return true;
}
extern "C" uint16_t tud_network_xmit_cb(uint8_t *dst, void *src, uint16_t len) {
    memcpy(dst, src, len);
    return len;
}
extern "C" bool tud_network_default_link_state_cb(void) { return associated.load(); }
static void reportLink(void *) { tud_network_link_state(0, associated.load()); }
static void wifiEvent(void *, esp_event_base_t, int32_t event, void *data) {
    if (event == WIFI_EVENT_STA_CONNECTED) {
        esp_wifi_internal_reg_rxcb(WIFI_IF_STA, wifiReceived);
        reason = 0;
        associated = true;
        usbd_defer_func(reportLink, nullptr, false);
    } else if (event == WIFI_EVENT_STA_DISCONNECTED) {
        associated = false;
        reason = static_cast<wifi_event_sta_disconnected_t *>(data)->reason;
        esp_wifi_internal_reg_rxcb(WIFI_IF_STA, nullptr);
        usbd_defer_func(reportLink, nullptr, false);
        esp_wifi_connect();
    }
}

static esp_err_t startRadio() {
    esp_err_t e = esp_event_loop_create_default();
    if (e != ESP_OK && e != ESP_ERR_INVALID_STATE) return e;
    wifi_init_config_t init = WIFI_INIT_CONFIG_DEFAULT();
    if ((e = esp_wifi_init(&init)) != ESP_OK) return e;
    if ((e = esp_wifi_set_storage(WIFI_STORAGE_FLASH)) != ESP_OK) return e;
    if ((e = esp_event_handler_register(WIFI_EVENT, ESP_EVENT_ANY_ID, wifiEvent, nullptr)) != ESP_OK) return e;
    if ((e = esp_wifi_set_mode(WIFI_MODE_STA)) != ESP_OK) return e;
    if ((e = esp_wifi_start()) != ESP_OK) return e;
    wifi_config_t saved{};
    if (esp_wifi_get_config(WIFI_IF_STA, &saved) == ESP_OK && !memcmp(saved.sta.ssid, ssid, sizeof(ssid))) {
        configured = true;
        e = esp_wifi_connect();
    }
    explicit_bzero(&saved, sizeof(saved));
    return e;
}

static int hexDigit(char c) {
    if (c >= '0' && c <= '9') return c - '0';
    if (c >= 'a' && c <= 'f') return 10 + c - 'a';
    return -1;
}
static bool join(const char *hex) {
    size_t chars = strlen(hex);
    if (chars < 16 || chars > 128 || (chars % 2)) return false;
    wifi_config_t config{};
    memcpy(config.sta.ssid, ssid, sizeof(ssid));
    config.sta.threshold.authmode = WIFI_AUTH_WPA2_PSK;
    bool valid = true;
    for (size_t i = 0; i < chars / 2; ++i) {
        int a = hexDigit(hex[2*i]), b = hexDigit(hex[2*i+1]);
        if (a < 0 || b < 0) { valid = false; break; }
        config.sta.password[i] = (a << 4) | b;
    }
    bool saved = valid && esp_wifi_set_config(WIFI_IF_STA, &config) == ESP_OK;
    explicit_bzero(&config, sizeof(config));
    if (saved) { configured = true; esp_wifi_connect(); }
    return saved;
}

void setup() {
    uint8_t mac[6];
    esp_read_mac(mac, ESP_MAC_WIFI_STA);
    snprintf(macString, sizeof(macString), "%02X%02X%02X%02X%02X%02X",mac[0],mac[1],mac[2],mac[3],mac[4],mac[5]);
    control.setRxBufferSize(512);
    control.begin(115200);
    USB.productName("XIAO USB Wi-Fi");
    USB.serialNumber(macString);
    USB.usbAttributes(0x80);
    tinyusb_enable_interface(USB_INTERFACE_CUSTOM, TUD_CDC_NCM_DESC_LEN, networkDescriptor);
    USB.begin();
    radioError = startRadio();
}

void loop() {
    while (control.available()) {
        char c = control.read();
        if (c == '\r') continue;
        if (c == '\n') {
            command[used] = 0;
            if (!strcmp(command, "STATUS"))
                control.printf("XIAO-WIFI configured=%d associated=%d reason=%d radio=%d mac=%s\n",
                               configured, associated.load(), reason.load(), int(radioError), macString);
            else if (!strncmp(command, "JOIN ", 5))
                control.println(join(command + 5) ? "CONFIGURED" : "CONFIG-ERROR");
            explicit_bzero(command, sizeof(command));
            used = 0;
        } else if (used < sizeof(command)-1) command[used++] = c;
    }
    delay(5);
}
