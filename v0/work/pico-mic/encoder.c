#include "encoder.h"

int dial_turn(struct dial_state *dial, uint8_t phase) {
    // With this knob mounted in the case, clockwise motion accumulates negative quarters.
    static const int8_t delta[4][4] = {
        {0, -1, 1, 0}, {1, 0, 0, -1}, {-1, 0, 0, 1}, {0, 1, -1, 0}
    };
    uint8_t prev = dial->phase;
    dial->phase = phase;
    if ((prev ^ phase) == 3) {
        dial->quarters = 0;
        return DIAL_IDLE;
    }
    dial->quarters += delta[prev][phase];
    if (dial->quarters == 4 || dial->quarters == -4) {
        int action = dial->quarters < 0 ? DIAL_UP : DIAL_DOWN;
        dial->quarters = 0;
        return action;
    }
    return DIAL_IDLE;
}

int dial_push(struct dial_state *dial, bool pressed, uint32_t now_ms) {
    if (pressed != dial->sampled_push) {
        dial->sampled_push = pressed;
        dial->push_changed_ms = now_ms;
    }
    if (pressed != dial->stable_push && now_ms - dial->push_changed_ms >= 20) {
        dial->stable_push = pressed;
        if (pressed) return DIAL_MUTE;
    }
    return DIAL_IDLE;
}
