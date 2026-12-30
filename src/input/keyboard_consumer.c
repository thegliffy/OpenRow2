#include "keyboard_consumer.h"

#include <string.h>

static uint32_t record_u32(const uint8_t *record)
{
    return (uint32_t)record[0] |
           ((uint32_t)record[1] << 8) |
           ((uint32_t)record[2] << 16) |
           ((uint32_t)record[3] << 24);
}

void keyboard_consumer_process_down(keyboard_consumer_state *state,
                                    keyboard_consumer_mapper_fn mapper,
                                    void *context,
                                    keyboard_consumer_result *result)
{
    uint32_t read;
    uint32_t write;
    size_t offset;

    memset(result, 0, sizeof(*result));
    result->down_read = state->down_read;
    result->up_read = state->up_read;
    result->clear_flag = state->clear_flag;

    /* This is a host-side guard for the bounded domain, not a claim about
     * invalid original-PE states. */
    if (mapper == NULL || state->down_read > 31u ||
        state->input.down_counter > 31u || state->up_read > 31u ||
        state->input.up_counter > 31u ||
        state->up_read != state->input.up_counter) {
        result->invalid = 1;
        return;
    }

    state->clear_flag = 0;
    result->clear_flag = 0;
    for (offset = 2u; offset < KEYBOARD_CONSUMER_HELD_BYTES;
         offset += 12u) {
        state->held[offset - 1u] = 0;
        state->held[offset] = 0;
    }

    read = state->down_read;
    write = state->input.down_counter;
    while (read != write) {
        const uint8_t *record =
            state->input.down_records + read * INPUT_RECORD_STRIDE;
        uint32_t key = record_u32(record);
        uint32_t flags = record[4];

        if (result->mapper_calls >= KEYBOARD_CONSUMER_MAX_MAPPER_CALLS) {
            result->invalid = 1;
            return;
        }
        result->mapper_keys[result->mapper_calls] = key;
        result->mapper_flags[result->mapper_calls] = flags;
        result->mapper_calls++;
        (void)mapper(key, flags, context);
        read = read == 31u ? 0u : read + 1u;
    }

    state->down_read = read;
    result->down_read = read;
}

void keyboard_consumer_state_serialize(
    const keyboard_consumer_state *state,
    uint8_t output[KEYBOARD_CONSUMER_STATE_SIZE])
{
    size_t offset = 0;

    input_state_serialize(&state->input, output);
    offset = INPUT_STATE_SIZE;
    input_state_put32(output + offset, state->down_read);
    offset += 4u;
    input_state_put32(output + offset, state->up_read);
    offset += 4u;
    output[offset++] = state->clear_flag;
    memcpy(output + offset, state->held, KEYBOARD_CONSUMER_HELD_BYTES);
}
