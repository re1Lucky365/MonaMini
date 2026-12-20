#ifndef MONA_ENCODER_H
#define MONA_ENCODER_H

#include <stdbool.h>
#include <stdint.h>

enum dial_action { DIAL_IDLE, DIAL_UP, DIAL_DOWN, DIAL_MUTE };
enum { DIAL_FRAME_TAG = 0x80 };

struct dial_state {
    uint8_t phase;
    int8_t quarters;
    bool sampled_push;
    bool stable_push;
    uint32_t push_changed_ms;
};

int dial_turn(struct dial_state *dial, uint8_t phase);
int dial_push(struct dial_state *dial, bool pressed, uint32_t now_ms);

#endif
