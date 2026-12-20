#include "../microphone.h"
#include <math.h>
#include <string.h>
#include "pico/stdlib.h"
#include "hardware/clocks.h"
#include "hardware/dma.h"
#include "hardware/pio.h"
#include "hardware/structs/usb.h"
#include "hardware/sync.h"
#include "tusb.h"
#include "speaker.pio.h"
#include "../encoder.h"
#include "audio.h"

enum { rate = 48000, frames = 64, bus_count = MONA_SEPARATE_AMPS ? 2 : 1 };
static const uint clock_pin[] = {12, 16};  // LRCLK and DIN follow BCLK on each bus.
static uint32_t banks[2][bus_count][frames] __attribute__((aligned(256)));
static int channels[2][bus_count];
static uint32_t bank_mask[2];
static bool streaming, primed, dial_mute;
static int dial_db;
static uint32_t dial_events;
static uint8_t mute[3];
static int16_t level[3] = {-6 * 256, 0, 0};
static int32_t gain[2];
static uint32_t pcm_frames, audible_frames, short_blocks;

static void apply_levels(void) {
    for (int i = 0; i < 2; ++i) {
        float db = (level[0] + level[i + 1]) / 256.0f + dial_db;
        gain[i] = (mute[0] || mute[i + 1] || dial_mute) ? 0 : lroundf(32768 * powf(10, db / 20));
    }
}

void mona_audio_dial(int turn, int push) {
    ++dial_events;
    if (turn == DIAL_UP && dial_db < 0) dial_db += 2;
    if (turn == DIAL_DOWN && dial_db > -48) dial_db -= 2;
    if (push == DIAL_MUTE) dial_mute = !dial_mute;
    apply_levels();
}

static void configure_bus(uint sm, uint start) {
    uint bclk = clock_pin[sm];
    uint din = bclk + 2;
    pio_sm_config cfg = speaker_program_get_default_config(start);
    sm_config_set_out_pins(&cfg, din, 1);
    sm_config_set_sideset_pins(&cfg, bclk);
    sm_config_set_out_shift(&cfg, false, true, 32);
    sm_config_set_fifo_join(&cfg, PIO_FIFO_JOIN_TX);
    sm_config_set_clkdiv(&cfg, (float)clock_get_hz(clk_sys) / (rate * 64.0f));
    for (uint pin = bclk; pin <= din; ++pin) pio_gpio_init(pio0, pin);
    pio_sm_set_consecutive_pindirs(pio0, sm, bclk, 3, true);
    pio_sm_init(pio0, sm, start, &cfg);
    pio_sm_exec(pio0, sm, pio_encode_set(pio_x, 14));

    // Start every state machine with an identical silent FIFO and bit phase.
    while (!pio_sm_is_tx_fifo_full(pio0, sm)) pio_sm_put(pio0, sm, 0);
    for (int i = 0; i < 2; ++i) channels[i][sm] = dma_claim_unused_channel(true);
    for (int i = 0; i < 2; ++i) {
        dma_channel_config d = dma_channel_get_default_config(channels[i][sm]);
        channel_config_set_transfer_data_size(&d, DMA_SIZE_32);
        channel_config_set_dreq(&d, pio_get_dreq(pio0, sm, true));
        channel_config_set_read_increment(&d, true);
        channel_config_set_write_increment(&d, false);
        // Each aligned 256-byte buffer wraps to its start for its next turn.
        channel_config_set_ring(&d, false, 8);
        channel_config_set_chain_to(&d, channels[1 - i][sm]);
        dma_channel_configure(channels[i][sm], &d, &pio0->txf[sm], banks[i][sm], frames, false);
        bank_mask[i] |= 1u << channels[i][sm];
    }
}

void mona_audio_init(void) {
    apply_levels();
    uint start = pio_add_program(pio0, &speaker_program);
    for (uint sm = 0; sm < bus_count; ++sm) configure_bus(sm, start);
    dma_start_channel_mask(bank_mask[0]);
    pio_enable_sm_mask_in_sync(pio0, (1u << bus_count) - 1u);
}

static void fill_bank(uint32_t out[bus_count][frames]) {
    int16_t in[2 * frames];
    unsigned count = 0;
    if (streaming) {
        unsigned available = tud_audio_available();
        if (!primed && available >= CFG_TUD_AUDIO_FUNC_1_EP_OUT_SW_BUF_SZ / 2) primed = true;
        if (primed) {
            count = tud_audio_read(in, sizeof(in)) / 4;
            pcm_frames += count;
            if (count < frames) { ++short_blocks; primed = false; }
        }
    }
    for (unsigned i = 0; i < count; ++i) {
        int32_t left = (in[2*i] * gain[0]) >> 15;
        int32_t right = (in[2*i+1] * gain[1]) >> 15;
#if MONA_SEPARATE_AMPS
        // Each amplifier receives its own channel in both I2S time slots.
        out[0][i] = (uint16_t)left * 0x10001u;
        out[1][i] = (uint16_t)right * 0x10001u;
#else
        out[0][i] = ((uint32_t)(uint16_t)left << 16) | (uint16_t)right;
#endif
        if (left || right) ++audible_frames;
    }
    for (unsigned bus = 0; bus < bus_count; ++bus)
        memset(out[bus] + count, 0, (frames - count) * sizeof(out[bus][0]));
}

void mona_audio_task(void) {
    for (int i = 0; i < 2; ++i) {
        uint32_t mask = bank_mask[i];
        if ((dma_hw->intr & mask) != mask) continue;
        dma_hw->intr = mask;
        bool busy = false;
        for (unsigned bus = 0; bus < bus_count; ++bus)
            busy |= dma_channel_is_busy(channels[i][bus]);
        if (!busy) fill_bank(banks[i]);
    }
}

// The RP2 driver in the bundled TinyUSB leaves isochronous buffers armed at
// alternate setting zero. Retire them before a later start can re-arm them.
bool tud_audio_set_itf_close_EP_cb(uint8_t port, tusb_control_request_t const *r) {
    bool input = r->wIndex == 3;
    if (!input && r->wIndex != 2) return true;
    if (input) mic_stop();
    const uint32_t endpoints = input ? USB_EP_ABORT_EP4_IN_BITS :
        USB_EP_ABORT_EP2_OUT_BITS | USB_EP_ABORT_EP3_IN_BITS;
    uint32_t irq_state = save_and_disable_interrupts();
    hw_set_bits(&usb_hw->abort, endpoints);
    uint32_t started = time_us_32();
    while ((usb_hw->abort_done & endpoints) != endpoints && time_us_32()-started < 500)
        tight_loop_contents();
    if (input) {
        usb_dpram->ep_ctrl[3].in = 0;
        usb_dpram->ep_buf_ctrl[4].in = 0;
    } else {
        usb_dpram->ep_ctrl[1].out = 0;
        usb_dpram->ep_ctrl[2].in = 0;
        usb_dpram->ep_buf_ctrl[2].out = 0;
        usb_dpram->ep_buf_ctrl[3].in = 0;
    }
    hw_clear_bits(&usb_hw->buf_status, endpoints);
    hw_clear_bits(&usb_hw->abort_done, endpoints);
    hw_clear_bits(&usb_hw->abort, endpoints);
    restore_interrupts(irq_state);
    if (!input) streaming = primed = false;
    return true;
}

bool tud_audio_set_itf_cb(uint8_t port, tusb_control_request_t const *r) {
    if (r->wIndex == 2) {
        streaming = r->wValue == 1;
        primed = false;
    }
    return true;
}

void tud_umount_cb(void) { mic_stop(); streaming = primed = false; }

void tud_audio_feedback_params_cb(uint8_t func, uint8_t alt, audio_feedback_params_t *fb) {
    fb->method = AUDIO_FEEDBACK_METHOD_FIFO_COUNT;
    fb->sample_freq = rate;
}

bool tud_audio_get_req_entity_cb(uint8_t port, tusb_control_request_t const *r) {
    const audio_control_request_t *a = (const audio_control_request_t *)r;
    unsigned c = a->bChannelNumber;
    if (a->bEntityID == UAC2_ENTITY_CLOCK && a->bControlSelector == AUDIO_CS_CTRL_SAM_FREQ) {
        if (a->bRequest == AUDIO_CS_REQ_CUR) {
            int32_t hz = rate;
            return tud_audio_buffer_and_schedule_control_xfer(port, r, &hz, sizeof(hz));
        }
        if (a->bRequest == AUDIO_CS_REQ_RANGE) {
            audio_control_range_4_n_t(1) hz = {.wNumSubRanges=1, .subrange={{rate,rate,0}}};
            return tud_audio_buffer_and_schedule_control_xfer(port, r, &hz, sizeof(hz));
        }
    }
    if (a->bEntityID != UAC2_ENTITY_FEATURE_UNIT || c > 2) return false;
    if (a->bControlSelector == AUDIO_FU_CTRL_MUTE && a->bRequest == AUDIO_CS_REQ_CUR)
        return tud_audio_buffer_and_schedule_control_xfer(port, r, &mute[c], sizeof(mute[c]));
    if (a->bControlSelector != AUDIO_FU_CTRL_VOLUME) return false;
    if (a->bRequest == AUDIO_CS_REQ_CUR)
        return tud_audio_buffer_and_schedule_control_xfer(port, r, &level[c], sizeof(level[c]));
    if (a->bRequest == AUDIO_CS_REQ_RANGE) {
        audio_control_range_2_n_t(1) limits = {.wNumSubRanges=1, .subrange={{-48*256,0,256}}};
        return tud_audio_buffer_and_schedule_control_xfer(port, r, &limits, sizeof(limits));
    }
    return false;
}

bool tud_audio_set_req_entity_cb(uint8_t port, tusb_control_request_t const *r, uint8_t *data) {
    const audio_control_request_t *a = (const audio_control_request_t *)r;
    unsigned c = a->bChannelNumber;
    if (a->bRequest != AUDIO_CS_REQ_CUR) return false;
    if (a->bEntityID == UAC2_ENTITY_CLOCK && a->bControlSelector == AUDIO_CS_CTRL_SAM_FREQ)
        return r->wLength == 4 && tu_unaligned_read32(data) == rate;
    if (a->bEntityID != UAC2_ENTITY_FEATURE_UNIT || c > 2) return false;
    if (a->bControlSelector == AUDIO_FU_CTRL_MUTE && r->wLength == 1) {
        mute[c] = data[0] != 0;
    } else if (a->bControlSelector == AUDIO_FU_CTRL_VOLUME && r->wLength == 2) {
        int16_t db = (int16_t)tu_unaligned_read16(data);
        if (db < -48 * 256 || db > 0) return false;
        level[c] = db;
    } else {
        return false;
    }
    apply_levels();
    return true;
}

// Read-only production test: counts PCM frames handed to the I2S DMA buffers.
bool tud_vendor_control_xfer_cb(uint8_t port, uint8_t stage, tusb_control_request_t const *r) {
    if (r->bmRequestType != 0xc0 || r->bRequest != 0x53 || r->wValue || r->wIndex) return false;
    if (stage != CONTROL_STAGE_SETUP) return true;
    static uint32_t sample[7];
    sample[0] = pcm_frames;
    sample[1] = audible_frames;
    sample[2] = short_blocks;
    sample[3] = streaming;
    sample[4] = (uint32_t)dial_db;
    sample[5] = dial_mute;
    sample[6] = dial_events;
    return tud_control_xfer(port, r, sample, sizeof(sample));
}
