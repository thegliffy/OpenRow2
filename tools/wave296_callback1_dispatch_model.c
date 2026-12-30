#include "input_dispatch.h"

#include <stdint.h>
#include <stdio.h>
#include <string.h>

typedef struct {
    uint32_t message;
    uint32_t wparam;
    uint32_t lparam;
    uint32_t negative;
    uint32_t qpc_enabled;
    uint64_t qpc;
    uint64_t baseline;
    uint64_t divisor;
} test_dispatch_event;

typedef struct {
    uint32_t keyboard_offset;
    uint32_t mouse_offset;
    uint32_t callbacks_offset;
    uint32_t event_offset;
    uint32_t callback_count;
    uint32_t event_count;
} test_dispatch_sequence;

#include "wave296_callback1_dispatch_cases_generated.h"

static void print_combined_state(const input_dispatch_state *state) {
    uint8_t combined[INPUT_STATE_SIZE + CALLBACK1_STATE_SIZE];
    size_t index;
    input_state_serialize(&state->keyboard, combined);
    callback1_state_serialize(&state->mouse, combined + INPUT_STATE_SIZE);
    for (index = 0; index < sizeof(combined); index++) {
        printf("%02x", combined[index]);
    }
}

int main(void) {
    const uint32_t sequence_count =
        sizeof(wave296_dispatch_sequences) / sizeof(wave296_dispatch_sequences[0]);
    uint32_t sequence_index;

    for (sequence_index = 0; sequence_index < sequence_count; sequence_index++) {
        const test_dispatch_sequence *sequence = &wave296_dispatch_sequences[sequence_index];
        const test_dispatch_event *generated_events =
            wave296_dispatch_events + sequence->event_offset;
        input_dispatch_state state;
        uint32_t event_index;
        uint32_t callback_index;

        memset(&state, 0, sizeof(state));
        memcpy(&state.keyboard,
               wave296_dispatch_initial_bytes + sequence->keyboard_offset,
               INPUT_STATE_SIZE);
        memcpy(&state.mouse,
               wave296_dispatch_initial_bytes + sequence->mouse_offset,
               CALLBACK1_STATE_SIZE);
        if (sequence->callback_count > INPUT_DISPATCH_MAX_CALLBACKS) {
            fprintf(stderr, "invalid generated callback count in sequence %u\n", sequence_index);
            return 2;
        }
        state.callback_count = sequence->callback_count;
        for (callback_index = 0; callback_index < sequence->callback_count; callback_index++) {
            uint32_t callback_value =
                wave296_dispatch_callbacks[sequence->callbacks_offset + callback_index];
            if (callback_value > (uint32_t)INPUT_DISPATCH_MOUSE) {
                fprintf(stderr, "invalid generated callback value in sequence %u\n", sequence_index);
                return 2;
            }
            state.callbacks[callback_index] = (input_dispatch_callback)callback_value;
        }

        for (event_index = 0; event_index < sequence->event_count; event_index++) {
            const test_dispatch_event *generated = &generated_events[event_index];
            input_dispatch_event event;
            input_dispatch_result result;

            event.message = generated->message;
            event.wparam = generated->wparam;
            event.lparam = generated->lparam;
            event.negative = generated->negative;
            event.qpc_enabled = generated->qpc_enabled;
            event.qpc = generated->qpc;
            event.baseline = generated->baseline;
            event.divisor = generated->divisor;
            input_dispatch_process_event(&state, &event, &result);

            printf("%08x %08x %08x %08x %08x %08x %08x %016llx %016llx %016llx "
                   "%08x %08x %08x %08x %08x %08x %08x %08x %08x %08x %08x %08x %08x %08x %08x %08x ",
                   sequence_index, event_index, event.message, event.wparam, event.lparam,
                   event.negative, event.qpc_enabled, (unsigned long long)event.qpc,
                   (unsigned long long)event.baseline, (unsigned long long)event.divisor,
                   result.called_count, (uint32_t)result.order[0], (uint32_t)result.order[1],
                   result.keyboard_target, result.keyboard_api_calls, result.keyboard_helper_calls,
                   result.mouse_result.target, result.mouse_result.common,
                   result.mouse_result.helper_seen, result.mouse_result.helper_index,
                   result.mouse_result.enter_stubs, result.mouse_result.leave_stubs,
                   result.mouse_result.qpc_stubs, result.mouse_result.internal_calls,
                   result.invalid, result.mouse_result.invalid);
            print_combined_state(&state);
            putchar('\n');
        }
    }
    return 0;
}
