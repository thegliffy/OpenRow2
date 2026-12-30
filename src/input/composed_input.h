#ifndef OPENROW2_COMPOSED_INPUT_H
#define OPENROW2_COMPOSED_INPUT_H

#include "input_dispatch.h"
#include "window_consumer.h"

typedef struct {
    input_dispatch_state dispatch;
    window_consumer_state consumer;
} composed_input_state;

typedef struct {
    uint32_t message;
    uint32_t wparam;
    uint32_t lparam;
    uint32_t negative;
    uint32_t qpc_enabled;
    uint64_t qpc;
    uint64_t baseline;
    uint64_t divisor;
    uint32_t hwnd;
    uint32_t imm_result;
    uint32_t def_result;
    uint32_t async_result;
    uint32_t post_message_result;
} composed_input_event;

typedef struct {
    input_dispatch_result dispatch;
    window_consumer_result consumer;
} composed_input_result;

void composed_input_process_event(composed_input_state *state,
                                  const composed_input_event *event,
                                  composed_input_result *result);

#endif
