#ifndef OPENROW2_WINDOW_CONSUMER_H
#define OPENROW2_WINDOW_CONSUMER_H

#include <stdint.h>
#include "helper20.h"

#define WINDOW_CONSUMER_ENTRY 0x00bfa000u
#define WINDOW_CONSUMER_POST_LOOP 0x00bfa03cu
#define WINDOW_CONSUMER_IMM_IAT 0x00db8048u
#define WINDOW_CONSUMER_DEF_IAT 0x00db82ccu
#define WINDOW_CONSUMER_FOCUS_IAT 0x00db8280u
#define WINDOW_CONSUMER_ASYNC_IAT 0x00db82d0u
#define WINDOW_CONSUMER_EXTRA_IAT 0x00db83b4u
#define WINDOW_CONSUMER_HELPER_50 0x00bf9f50u
#define WINDOW_CONSUMER_HELPER_20 0x00bf9f20u
#define WINDOW_CONSUMER_FLAG_FOCUS 0x0252a406u
#define WINDOW_CONSUMER_HWND 0x0252a414u
#define WINDOW_CONSUMER_FLAG_41C 0x0252a41cu
#define WINDOW_CONSUMER_MAX_CALLS 8u

typedef enum {
    WINDOW_CONSUMER_CALL_IMM = 1,
    WINDOW_CONSUMER_CALL_DEF = 2,
    WINDOW_CONSUMER_CALL_FOCUS = 3,
    WINDOW_CONSUMER_CALL_ASYNC = 4,
    WINDOW_CONSUMER_CALL_EXTRA = 5,
    WINDOW_CONSUMER_CALL_HELPER_50 = 6,
    WINDOW_CONSUMER_CALL_HELPER_20 = 7
} window_consumer_call;

typedef struct {
    uint32_t focus_flag;
    uint32_t flag_41c;
    uint32_t helper20_global;
} window_consumer_state;

typedef struct {
    uint32_t message;
    uint32_t wparam;
    uint32_t lparam;
    uint32_t hwnd;
    uint32_t imm_result;
    uint32_t def_result;
    uint32_t async_result;
    uint32_t post_message_result;
} window_consumer_event;

typedef struct {
    uint32_t result;
    uint32_t flag_focus;
    uint32_t flag_41c;
    uint32_t call_count;
    uint32_t calls[WINDOW_CONSUMER_MAX_CALLS];
    uint32_t helper20_global;
    uint32_t post_message_result;
    uint32_t post_message_arguments[4];
    uint32_t post_message_call_count;
} window_consumer_result;

void window_consumer_process_with_post_message(const window_consumer_state *state,
                                               const window_consumer_event *event,
                                               helper20_post_message_fn post_message,
                                               void *context,
                                               window_consumer_result *result);

void window_consumer_process(const window_consumer_state *state,
                             const window_consumer_event *event,
                             window_consumer_result *result);

#endif
