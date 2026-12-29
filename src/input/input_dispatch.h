#ifndef OPENROW2_INPUT_DISPATCH_H
#define OPENROW2_INPUT_DISPATCH_H

#include "callback1.h"
#include "input_state.h"

#define INPUT_DISPATCH_ENTRY 0x00bfa000u
#define INPUT_DISPATCH_TABLE 0x02346d18u
#define INPUT_DISPATCH_COUNT 0x0252a420u
#define INPUT_DISPATCH_MAX_CALLBACKS 2u
#define INPUT_DISPATCH_INVALID_COUNT 1u
#define INPUT_DISPATCH_INVALID_CALLBACK 2u
#define INPUT_DISPATCH_DUPLICATE_CALLBACK 3u

typedef enum {
    INPUT_DISPATCH_KEYBOARD = 0,
    INPUT_DISPATCH_MOUSE = 1
} input_dispatch_callback;

typedef struct {
    input_state keyboard;
    callback1_state mouse;
    uint32_t callback_count;
    input_dispatch_callback callbacks[INPUT_DISPATCH_MAX_CALLBACKS];
} input_dispatch_state;

typedef struct {
    uint32_t message;
    uint32_t wparam;
    uint32_t lparam;
    uint32_t negative;
    uint32_t qpc_enabled;
    uint64_t qpc;
    uint64_t baseline;
    uint64_t divisor;
} input_dispatch_event;

typedef struct {
    uint32_t called_count;
    uint32_t keyboard_target;
    uint32_t keyboard_api_calls;
    uint32_t keyboard_helper_calls;
    callback1_result mouse_result;
    input_dispatch_callback order[INPUT_DISPATCH_MAX_CALLBACKS];
    uint32_t invalid;
} input_dispatch_result;

void input_dispatch_process_event(input_dispatch_state *state,
                                  const input_dispatch_event *event,
                                  input_dispatch_result *result);

#endif
