#include <math.h>
#include <stdio.h>
#include "pico/stdlib.h"
#include "hardware/clocks.h"
#include "hardware/watchdog.h"
#include "hardware/pio.h"
#include "../encoder.h"
#include "speaker.pio.h"

enum { clk = 9, dt = 10, sw = 11, bclk = 12, lrc = 13, din = 14, rate = 48000 };
static const uint sm = 0;
static uint left_turns, right_turns, pushes, releases, edges, completed;
static struct dial_state dial;
static int last_phase;
static uint8_t phase(void) {
    uint32_t pins = gpio_get_all();
    return (((pins >> clk) & 1u) << 1) | ((pins >> dt) & 1u);
}
static void poll_dial(void) {
    uint8_t p = phase();
    if (last_phase != p) { ++edges; last_phase = p; }
    int direction = dial_turn(&dial, p);
    if (direction == DIAL_UP) ++right_turns;
    if (direction == DIAL_DOWN) ++left_turns;
    bool was_pressed = dial.stable_push;
    int action = dial_push(&dial, !gpio_get(sw), to_ms_since_boot(get_absolute_time()));
    if (action == DIAL_MUTE) ++pushes;
    if (was_pressed && !dial.stable_push) ++releases;
}
static void status(void) {
    printf("MONA_BENCH edges=%u directionA=%u directionB=%u presses=%u releases=%u switch=%u phase=%u tones=%u\n",
           edges, left_turns, right_turns, pushes, releases, dial.stable_push, phase(), completed);
}
static void init_speaker(void) {
    uint start = pio_add_program(pio0, &speaker_program);
    pio_sm_config cfg = speaker_program_get_default_config(start);
    sm_config_set_out_pins(&cfg, din, 1);
    sm_config_set_sideset_pins(&cfg, bclk);
    sm_config_set_out_shift(&cfg, false, true, 32);
    sm_config_set_fifo_join(&cfg, PIO_FIFO_JOIN_TX);
    sm_config_set_clkdiv(&cfg, (float)clock_get_hz(clk_sys) / (rate * 64.0f));
    for (uint i = bclk; i <= din; ++i) pio_gpio_init(pio0, i);
    pio_sm_set_consecutive_pindirs(pio0, sm, bclk, 3, true);
    pio_sm_init(pio0, sm, start, &cfg);
    pio_sm_exec(pio0, sm, pio_encode_set(pio_x, 14));
    pio_sm_set_enabled(pio0, sm, true);
}
static void play_pair(void) {
    // Feed a short zero lead-in and fade each note in and out to avoid pops.
    const int note_length = rate / 3, gap = rate / 6, lead = rate / 8;
    for (int i=0; i < lead + note_length*2 + gap + lead; ++i) {
        int j=i-lead;
        int n=j;
        float hz=440.0f;
        if (j >= note_length) { n=j-note_length-gap; hz=660.0f; }
        int16_t sample=0;
        if (n>=0 && n<note_length) {
            float gain=fminf(1.0f,fminf(n,note_length-1-n)/480.0f);
            sample=(int16_t)(2400.0f*gain*sinf(6.283185307f*hz*n/rate));
        }
        uint32_t stereo=(uint16_t)sample;
        pio_sm_put_blocking(pio0,sm,(stereo<<16)|stereo);
        if ((i & 7) == 0) poll_dial();
    }
    while (!pio_sm_is_tx_fifo_empty(pio0,sm)) poll_dial();
    sleep_us(70);
    ++completed;
}
int main(void) {
    stdio_init_all();
    for (uint i=clk; i<=sw; ++i) { gpio_init(i); gpio_pull_up(i); }
    sleep_ms(3);
    dial.phase=phase(); last_phase=dial.phase;
    dial.stable_push=dial.sampled_push=!gpio_get(sw);
    init_speaker();
    for (;;) {
        poll_dial();
        int ch=getchar_timeout_us(0);
        if (ch=='?') status();
        if (ch=='t') { play_pair(); status(); }
        if (ch=='r') { watchdog_reboot(0,0,50); for (;;) tight_loop_contents(); }
        sleep_us(150);
    }
}
