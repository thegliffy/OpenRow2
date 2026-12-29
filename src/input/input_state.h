#ifndef OPENROW2_INPUT_STATE_H
#define OPENROW2_INPUT_STATE_H

#include <stddef.h>
#include <stdint.h>

#define INPUT_RECORD_COUNT 32u
#define INPUT_RECORD_STRIDE 8u
#define INPUT_RECORD_BYTES (INPUT_RECORD_COUNT * INPUT_RECORD_STRIDE)
#define INPUT_UNRELATED_BYTES 16u
#define INPUT_STATE_SIZE (4u + 4u + 1u + (2u * INPUT_RECORD_BYTES) + INPUT_UNRELATED_BYTES)

#define INPUT_DOWN_TARGET 0x00c10d0du
#define INPUT_UP_TARGET 0x00c10d2fu

typedef struct {
    uint32_t down_counter;
    uint32_t up_counter;
    uint8_t guard;
    uint8_t down_records[INPUT_RECORD_BYTES];
    uint8_t up_records[INPUT_RECORD_BYTES];
    uint8_t unrelated[INPUT_UNRELATED_BYTES];
} input_state;

uint32_t keyboard_process_message(input_state *state, uint32_t message,
                                  uint32_t wparam, uint32_t lparam,
                                  uint32_t negative, uint32_t *api_calls,
                                  uint32_t *helper_calls);
void input_state_put32(uint8_t *output, uint32_t value);
void input_state_serialize(const input_state *state, uint8_t output[INPUT_STATE_SIZE]);

#endif
