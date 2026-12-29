/* Wave 291 experimental driver for the reusable persistent input-state module. */
#include "input_state.h"

#include <stdint.h>
#include <stdio.h>
#include <string.h>

typedef struct {
    uint32_t message;
    uint32_t wparam;
    uint32_t lparam;
    uint32_t negative;
} test_event;

typedef struct {
    uint32_t down_counter;
    uint32_t up_counter;
    uint8_t guard;
    uint8_t down_record_byte;
    uint8_t up_record_byte;
    uint8_t unrelated[INPUT_UNRELATED_BYTES];
    size_t event_count;
    const test_event *events;
} test_sequence;

#include "wave291_callback0_persistent_cases_generated.h"

static void print_state_hex(const uint8_t *state)
{
    size_t i;
    for (i = 0; i < INPUT_STATE_SIZE; i++) {
        printf("%02x", state[i]);
    }
}

int main(void)
{
    size_t sequence_index;
    for (sequence_index = 0;
         sequence_index < sizeof(wave291_sequences) / sizeof(wave291_sequences[0]);
         sequence_index++) {
        const test_sequence *sequence = &wave291_sequences[sequence_index];
        input_state state;
        uint8_t serialized[INPUT_STATE_SIZE];
        size_t event_index;

        memset(&state, 0, sizeof(state));
        state.down_counter = sequence->down_counter;
        state.up_counter = sequence->up_counter;
        state.guard = sequence->guard;
        memset(state.down_records, sequence->down_record_byte, INPUT_RECORD_BYTES);
        memset(state.up_records, sequence->up_record_byte, INPUT_RECORD_BYTES);
        memcpy(state.unrelated, sequence->unrelated, INPUT_UNRELATED_BYTES);

        for (event_index = 0; event_index < sequence->event_count; event_index++) {
            const test_event *event = &sequence->events[event_index];
            uint32_t api_calls;
            uint32_t helper_calls;
            uint32_t target = keyboard_process_message(
                &state, event->message, event->wparam, event->lparam,
                event->negative, &api_calls, &helper_calls);
            input_state_serialize(&state, serialized);
            printf("%08x %08x %08x %08x %08x %08x %08x %08x %08x ",
                   (uint32_t)sequence_index, (uint32_t)event_index,
                   event->message, event->wparam, event->lparam,
                   event->negative, target, api_calls, helper_calls);
            print_state_hex(serialized);
            printf("\n");
        }
    }
    return 0;
}
