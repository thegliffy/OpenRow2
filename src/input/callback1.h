#ifndef OPENROW2_INPUT_CALLBACK1_H
#define OPENROW2_INPUT_CALLBACK1_H

#include <stdint.h>

#define CALLBACK1_RECORD_BYTES 24u
#define CALLBACK1_SCALAR_BYTES 4u
#define CALLBACK1_UNRELATED_BYTES 16u
#define CALLBACK1_STATE_SIZE (CALLBACK1_RECORD_BYTES + CALLBACK1_SCALAR_BYTES + CALLBACK1_UNRELATED_BYTES)
#define CALLBACK1_COMMON_TARGET 0x00C1F0FDu

typedef struct {
    uint8_t records[CALLBACK1_RECORD_BYTES];
    uint32_t scalar;
    uint8_t unrelated[CALLBACK1_UNRELATED_BYTES];
} callback1_state;

typedef struct {
    uint32_t message;
    uint32_t w_param;
    uint32_t l_param;
    uint32_t qpc_enabled;
    uint64_t qpc;
    uint64_t baseline;
    uint64_t divisor;
} callback1_event;

typedef struct {
    uint32_t target;
    uint32_t common;
    uint32_t helper_seen;
    uint32_t helper_index;
    uint32_t enter_stubs;
    uint32_t leave_stubs;
    uint32_t qpc_stubs;
    uint32_t internal_calls;
    /* Nonzero: the event is outside the bounded nonzero-divisor domain. */
    uint32_t invalid;
} callback1_result;

void callback1_process_event(callback1_state *state, const callback1_event *event,
                             callback1_result *result);
void callback1_state_serialize(const callback1_state *state,
                               uint8_t output[CALLBACK1_STATE_SIZE]);

#endif
