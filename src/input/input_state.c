#include "input_state.h"

#include <string.h>

void input_state_put32(uint8_t *output, uint32_t value)
{
    output[0] = (uint8_t)(value & 0xffu);
    output[1] = (uint8_t)((value >> 8) & 0xffu);
    output[2] = (uint8_t)((value >> 16) & 0xffu);
    output[3] = (uint8_t)((value >> 24) & 0xffu);
}

void input_state_serialize(const input_state *state, uint8_t output[INPUT_STATE_SIZE])
{
    size_t offset = 0;
    input_state_put32(output + offset, state->down_counter);
    offset += 4u;
    input_state_put32(output + offset, state->up_counter);
    offset += 4u;
    output[offset++] = state->guard;
    memcpy(output + offset, state->down_records, INPUT_RECORD_BYTES);
    offset += INPUT_RECORD_BYTES;
    memcpy(output + offset, state->up_records, INPUT_RECORD_BYTES);
    offset += INPUT_RECORD_BYTES;
    memcpy(output + offset, state->unrelated, INPUT_UNRELATED_BYTES);
}
