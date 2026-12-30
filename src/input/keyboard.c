#include "input_state.h"

uint32_t keyboard_process_message(input_state *state, uint32_t message,
                                  uint32_t wparam, uint32_t lparam,
                                  uint32_t negative, uint32_t *api_calls,
                                  uint32_t *helper_calls)
{
    uint32_t key = (lparam >> 16) & 0xffu;
    (void)wparam;
    *api_calls = 0;
    *helper_calls = 0;
    if (state->guard == 0) {
        return 0;
    }
    if ((lparam >> 16) & 0x100u) {
        key += 0x80u;
    }
    if (message == 0x100u || message == 0x104u) {
        uint32_t counter = state->down_counter;
        uint8_t *record;
        if (counter > 31u) {
            return 0;
        }
        if (key == 0x1du) {
            *api_calls = 1;
            if (negative) {
                return INPUT_DOWN_TARGET;
            }
        }
        *helper_calls = 1;
        record = state->down_records + counter * INPUT_RECORD_STRIDE;
        input_state_put32(record, key & 0xffu);
        record[4] = 1;
        state->down_counter = counter == 31u ? 0u : counter + 1u;
        return INPUT_DOWN_TARGET;
    }
    if (message == 0x101u || message == 0x105u) {
        uint32_t counter = state->up_counter;
        uint8_t *record;
        if (counter > 31u) {
            return 0;
        }
        record = state->up_records + counter * INPUT_RECORD_STRIDE;
        input_state_put32(record, key & 0xffu);
        record[4] = 1;
        state->up_counter = counter == 31u ? 0u : counter + 1u;
        return INPUT_UP_TARGET;
    }
    return 0;
}
