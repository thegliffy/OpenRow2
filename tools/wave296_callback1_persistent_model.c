/* Wave 296 experimental driver for the reusable callback-1 input-state module. */
#include "callback1.h"

#include <stdint.h>
#include <stdio.h>
#include <string.h>

typedef struct {
    uint32_t message;
    uint32_t wparam;
    uint32_t lparam;
    uint32_t qpc_enabled;
    uint64_t qpc;
    uint64_t baseline;
    uint64_t divisor;
} test_event;

typedef struct {
    uint8_t records[CALLBACK1_RECORD_BYTES];
    uint32_t scalar;
    uint8_t unrelated[CALLBACK1_UNRELATED_BYTES];
    size_t event_count;
    const test_event *events;
} test_sequence;

#include "wave296_callback1_persistent_cases_generated.h"

static void print_state_hex(const uint8_t *state)
{
    size_t i;
    for (i = 0; i < CALLBACK1_STATE_SIZE; i++) {
        printf("%02x", state[i]);
    }
}

int main(void)
{
    size_t sequence_index;
    for (sequence_index = 0;
         sequence_index < sizeof(wave296_sequences) / sizeof(wave296_sequences[0]);
         sequence_index++) {
        const test_sequence *sequence = &wave296_sequences[sequence_index];
        callback1_state state;
        uint8_t serialized[CALLBACK1_STATE_SIZE];
        size_t event_index;

        memset(&state, 0, sizeof(state));
        memcpy(state.records, sequence->records, CALLBACK1_RECORD_BYTES);
        state.scalar = sequence->scalar;
        memcpy(state.unrelated, sequence->unrelated, CALLBACK1_UNRELATED_BYTES);

        for (event_index = 0; event_index < sequence->event_count; event_index++) {
            const test_event *fixture = &sequence->events[event_index];
            callback1_event event = {
                fixture->message,
                fixture->wparam,
                fixture->lparam,
                fixture->qpc_enabled,
                fixture->qpc,
                fixture->baseline,
                fixture->divisor,
            };
            callback1_result result;
            callback1_process_event(&state, &event, &result);
            callback1_state_serialize(&state, serialized);
            printf("%08x %08x %08x %08x %08x %08x ",
                   (uint32_t)sequence_index, (uint32_t)event_index,
                   event.message, event.w_param, event.l_param, event.qpc_enabled);
            printf("%016llx %016llx %016llx ",
                   (unsigned long long)event.qpc,
                   (unsigned long long)event.baseline,
                   (unsigned long long)event.divisor);
            printf("%08x %08x %08x %08x %08x %08x %08x %08x ",
                   result.target, result.common, result.helper_seen,
                   result.helper_index, result.enter_stubs, result.leave_stubs,
                   result.qpc_stubs, result.internal_calls);
            print_state_hex(serialized);
            printf("\n");
        }
    }
    return 0;
}
