#include "callback1.h"
#include "input_state.h"

#include <string.h>

static uint32_t callback1_get32(const uint8_t *input) {
    return (uint32_t)input[0]
           | ((uint32_t)input[1] << 8)
           | ((uint32_t)input[2] << 16)
           | ((uint32_t)input[3] << 24);
}

static int callback1_quotient(uint64_t qpc, uint64_t baseline, uint64_t divisor,
                              uint32_t *output) {
    uint64_t numerator = qpc - baseline;
    uint64_t numerator_negative = numerator >> 63;
    uint64_t divisor_negative = divisor >> 63;
    uint64_t numerator_magnitude = numerator_negative ? 0 - numerator : numerator;
    uint64_t divisor_magnitude = divisor_negative ? 0 - divisor : divisor;
    uint64_t quotient;

    if (divisor_magnitude == 0) {
        return 0;
    }
    quotient = numerator_magnitude / divisor_magnitude;
    if (numerator_negative != divisor_negative) {
        quotient = 0 - quotient;
    }
    *output = (uint32_t)quotient;
    return 1;
}

static void callback1_helper(callback1_state *state, const callback1_event *event,
                             callback1_result *result, uint32_t index, uint32_t target) {
    uint8_t *record = state->records + index * 8u;
    uint32_t last;
    uint32_t new_last;
    int32_t delta;

    memset(result, 0, sizeof(*result));
    result->target = target;
    result->helper_seen = 1;
    result->helper_index = index;
    result->enter_stubs = 1;
    result->leave_stubs = 1;
    if (record[7] == 1) {
        return;
    }
    last = callback1_get32(record);
    if (event->qpc_enabled) {
        uint32_t quotient;
        if (!callback1_quotient(event->qpc, event->baseline, event->divisor,
                                &quotient)) {
            result->invalid = 1;
            result->enter_stubs = 0;
            result->leave_stubs = 0;
            return;
        }
        new_last = quotient;
        result->qpc_stubs = 2;
        result->internal_calls = 2;
    } else {
        new_last = 0;
    }
    record[4] = 1;
    input_state_put32(record, new_last);
    delta = (int32_t)(new_last - last);
    if (delta < 400) {
        record[6] = 1;
    }
    record[7] = 1;
}

void callback1_process_event(callback1_state *state, const callback1_event *event,
                             callback1_result *result) {
    memset(result, 0, sizeof(*result));
    if (event->message == 0x201u) {
        callback1_helper(state, event, result, 0, 0x00C1F01Bu);
    }
    if (event->message == 0x204u) {
        callback1_helper(state, event, result, 2, 0x00C1F062u);
    }
    if (event->message == 0x207u) {
        callback1_helper(state, event, result, 1, 0x00C1F0A8u);
    }
    if (event->message == 0x205u) {
        result->target = 0x00C1F081u;
        result->enter_stubs = 1;
        result->leave_stubs = 1;
        if (state->records[23] == 0) {
            result->common = 1;
        } else {
            state->records[21] = 1;
            state->records[23] = 0;
        }
    }
    if (event->message == 0x208u) {
        result->target = 0x00C1F0C7u;
        result->enter_stubs = 1;
        result->leave_stubs = 1;
        if (state->records[15] != 0) {
            state->records[13] = 1;
            state->records[15] = 0;
        } else {
            result->common = 1;
        }
    }
    if (event->message == 0x202u) {
        result->target = 0x00C1F037u;
        result->enter_stubs = 1;
        result->leave_stubs = 1;
        if (state->records[7] == 0) {
            result->common = 1;
        } else {
            state->records[5] = 1;
            state->records[7] = 0;
        }
    }
    if (event->message == 0x20Au) {
        uint32_t delta = (event->w_param >> 16) & 0xFFFFu;
        if ((delta & 0x8000u) != 0) {
            delta |= 0xFFFF0000u;
        }
        state->scalar += delta;
        result->target = 0x00C1F0EEu;
        result->common = 1;
        result->enter_stubs = 1;
        result->leave_stubs = 1;
    }
    if (result->target == 0) {
        result->target = CALLBACK1_COMMON_TARGET;
        result->common = 1;
        result->enter_stubs = 1;
        result->leave_stubs = 1;
    }
}

void callback1_state_serialize(const callback1_state *state,
                               uint8_t output[CALLBACK1_STATE_SIZE]) {
    memcpy(output, state->records, CALLBACK1_RECORD_BYTES);
    input_state_put32(output + CALLBACK1_RECORD_BYTES, state->scalar);
    memcpy(output + CALLBACK1_RECORD_BYTES + CALLBACK1_SCALAR_BYTES,
           state->unrelated, CALLBACK1_UNRELATED_BYTES);
}
