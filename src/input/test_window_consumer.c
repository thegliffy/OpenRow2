#include "window_consumer.h"

#include <assert.h>
#include <string.h>

static void test_ime_nonzero_returns_without_fallback(void) {
    window_consumer_state state;
    window_consumer_event event;
    window_consumer_result result;

    memset(&state, 0, sizeof(state));
    memset(&event, 0, sizeof(event));
    memset(&result, 0, sizeof(result));
    state.focus_flag = 0xA5;
    state.flag_41c = 0x5A;
    event.message = 0x100;
    event.imm_result = 1;
    window_consumer_process(&state, &event, &result);
    assert(result.result == 1);
    assert(result.call_count == 1);
    assert(result.calls[0] == WINDOW_CONSUMER_CALL_IMM);
    assert(result.flag_focus == 0xA5);
    assert(result.flag_41c == 0x5A);
}

static void test_default_message_calls_def_window_proc(void) {
    window_consumer_state state;
    window_consumer_event event;
    window_consumer_result result;

    memset(&state, 0, sizeof(state));
    memset(&event, 0, sizeof(event));
    memset(&result, 0, sizeof(result));
    event.message = 0x7F;
    event.imm_result = 0;
    event.def_result = 0x12345678;
    window_consumer_process(&state, &event, &result);
    assert(result.result == 0x12345678);
    assert(result.call_count == 2);
    assert(result.calls[0] == WINDOW_CONSUMER_CALL_IMM);
    assert(result.calls[1] == WINDOW_CONSUMER_CALL_DEF);
}

static void test_special_message_sets_41c_flag(void) {
    window_consumer_state state;
    window_consumer_event event;
    window_consumer_result result;

    memset(&state, 0, sizeof(state));
    memset(&event, 0, sizeof(event));
    memset(&result, 0, sizeof(result));
    state.flag_41c = 0x5A;
    event.message = 0x2;
    event.imm_result = 0;
    event.def_result = 0x12345678;
    window_consumer_process(&state, &event, &result);
    assert(result.result == 0);
    assert(result.call_count == 1);
    assert(result.flag_41c == 1);
    assert(result.flag_focus == 0);
}

static void test_message_6_focus_order(void) {
    window_consumer_state state;
    window_consumer_event event;
    window_consumer_result result;

    memset(&state, 0, sizeof(state));
    memset(&event, 0, sizeof(event));
    memset(&result, 0, sizeof(result));
    state.focus_flag = 0xA5;
    event.message = 0x6;
    event.wparam = 0x10001;
    event.imm_result = 0;
    event.def_result = 0x12345678;
    window_consumer_process(&state, &event, &result);
    assert(result.result == 0x12345678);
    assert(result.call_count == 4);
    assert(result.calls[0] == WINDOW_CONSUMER_CALL_IMM);
    assert(result.calls[1] == WINDOW_CONSUMER_CALL_EXTRA);
    assert(result.calls[2] == WINDOW_CONSUMER_CALL_FOCUS);
    assert(result.calls[3] == WINDOW_CONSUMER_CALL_DEF);
    assert(result.flag_focus == 1);
}

static void test_message_6_helper_path(void) {
    window_consumer_state state;
    window_consumer_event event;
    window_consumer_result result;

    memset(&state, 0, sizeof(state));
    memset(&event, 0, sizeof(event));
    memset(&result, 0, sizeof(result));
    state.focus_flag = 0xA5;
    event.message = 0x6;
    event.wparam = 0x10003;
    event.imm_result = 0;
    event.def_result = 0x12345678;
    window_consumer_process(&state, &event, &result);
    assert(result.result == 0x12345678);
    assert(result.call_count == 3);
    assert(result.calls[0] == WINDOW_CONSUMER_CALL_IMM);
    assert(result.calls[1] == WINDOW_CONSUMER_CALL_HELPER_50);
    assert(result.calls[2] == WINDOW_CONSUMER_CALL_DEF);
    assert(result.flag_focus == 0);
}

static void test_message_6_low_word_two_focus_order(void) {
    window_consumer_state state;
    window_consumer_event event;
    window_consumer_result result;

    memset(&state, 0, sizeof(state));
    memset(&event, 0, sizeof(event));
    memset(&result, 0, sizeof(result));
    state.focus_flag = 0xA5;
    event.message = 0x6;
    event.wparam = 0x10002;
    event.imm_result = 0;
    event.def_result = 0x12345678;
    window_consumer_process(&state, &event, &result);
    assert(result.result == 0x12345678);
    assert(result.call_count == 4);
    assert(result.calls[0] == WINDOW_CONSUMER_CALL_IMM);
    assert(result.calls[1] == WINDOW_CONSUMER_CALL_EXTRA);
    assert(result.calls[2] == WINDOW_CONSUMER_CALL_FOCUS);
    assert(result.calls[3] == WINDOW_CONSUMER_CALL_DEF);
    assert(result.flag_focus == 1);
}

static void test_message_1c_focus_order(void) {
    window_consumer_state state;
    window_consumer_event event;
    window_consumer_result result;

    memset(&state, 0, sizeof(state));
    memset(&event, 0, sizeof(event));
    memset(&result, 0, sizeof(result));
    state.focus_flag = 0xA5;
    event.message = 0x1C;
    event.wparam = 0x10000;
    event.imm_result = 0;
    event.def_result = 0x12345678;
    window_consumer_process(&state, &event, &result);
    assert(result.result == 0x12345678);
    assert(result.call_count == 4);
    assert(result.calls[0] == WINDOW_CONSUMER_CALL_IMM);
    assert(result.calls[1] == WINDOW_CONSUMER_CALL_FOCUS);
    assert(result.calls[2] == WINDOW_CONSUMER_CALL_EXTRA);
    assert(result.calls[3] == WINDOW_CONSUMER_CALL_DEF);
    assert(result.flag_focus == 1);
}

static void test_message_1c_zero_uses_helper(void) {
    window_consumer_state state;
    window_consumer_event event;
    window_consumer_result result;

    memset(&state, 0, sizeof(state));
    memset(&event, 0, sizeof(event));
    memset(&result, 0, sizeof(result));
    state.focus_flag = 0xA5;
    event.message = 0x1C;
    event.wparam = 0;
    event.imm_result = 0;
    event.def_result = 0x12345678;
    window_consumer_process(&state, &event, &result);
    assert(result.result == 0x12345678);
    assert(result.call_count == 3);
    assert(result.calls[0] == WINDOW_CONSUMER_CALL_IMM);
    assert(result.calls[1] == WINDOW_CONSUMER_CALL_HELPER_50);
    assert(result.calls[2] == WINDOW_CONSUMER_CALL_DEF);
    assert(result.flag_focus == 0);
}

static void test_message_104_async_nonnegative(void) {
    window_consumer_state state;
    window_consumer_event event;
    window_consumer_result result;

    memset(&state, 0, sizeof(state));
    memset(&event, 0, sizeof(event));
    memset(&result, 0, sizeof(result));
    event.message = 0x104;
    event.wparam = 0x73;
    event.imm_result = 0;
    event.async_result = 0;
    window_consumer_process(&state, &event, &result);
    assert(result.result == 0);
    assert(result.call_count == 2);
    assert(result.calls[0] == WINDOW_CONSUMER_CALL_IMM);
    assert(result.calls[1] == WINDOW_CONSUMER_CALL_ASYNC);
}

static void test_message_104_async_negative_uses_helper(void) {
    window_consumer_state state;
    window_consumer_event event;
    window_consumer_result result;

    memset(&state, 0, sizeof(state));
    memset(&event, 0, sizeof(event));
    memset(&result, 0, sizeof(result));
    event.message = 0x104;
    event.wparam = 0x73;
    event.imm_result = 0;
    event.async_result = 0x8000;
    window_consumer_process(&state, &event, &result);
    assert(result.result == 0);
    assert(result.call_count == 3);
    assert(result.calls[0] == WINDOW_CONSUMER_CALL_IMM);
    assert(result.calls[1] == WINDOW_CONSUMER_CALL_ASYNC);
    assert(result.calls[2] == WINDOW_CONSUMER_CALL_HELPER_20);
}

typedef struct {
    uint32_t calls;
    uint32_t arguments[4];
} post_message_log;

static uint32_t post_message_stub(uint32_t hwnd, uint32_t message,
                                  uint32_t wparam, uint32_t lparam,
                                  void *context)
{
    post_message_log *log = (post_message_log *)context;
    log->calls++;
    log->arguments[0] = hwnd;
    log->arguments[1] = message;
    log->arguments[2] = wparam;
    log->arguments[3] = lparam;
    return 0x89abcdefu;
}

static void test_message_104_helper20_post_message_arguments(void) {
    window_consumer_state state;
    window_consumer_event event;
    window_consumer_result result;
    post_message_log log;

    memset(&state, 0, sizeof(state));
    memset(&event, 0, sizeof(event));
    memset(&result, 0, sizeof(result));
    memset(&log, 0, sizeof(log));
    state.helper20_global = 0x12345678u;
    event.message = 0x104;
    event.wparam = 0x73;
    event.imm_result = 0;
    event.async_result = 0x8000;
    window_consumer_process_with_post_message(&state, &event, post_message_stub,
                                               &log, &result);
    assert(result.result == 0);
    assert(result.call_count == 3);
    assert(result.calls[0] == WINDOW_CONSUMER_CALL_IMM);
    assert(result.calls[1] == WINDOW_CONSUMER_CALL_ASYNC);
    assert(result.calls[2] == WINDOW_CONSUMER_CALL_HELPER_20);
    assert(log.calls == 1);
    assert(log.arguments[0] == 0x12345678u);
    assert(log.arguments[1] == 0x10u);
    assert(log.arguments[2] == 0);
    assert(log.arguments[3] == 0);
    assert(result.post_message_call_count == 1);
    assert(result.post_message_arguments[0] == 0x12345678u);
    assert(result.post_message_arguments[1] == 0x10u);
    assert(result.post_message_arguments[2] == 0);
    assert(result.post_message_arguments[3] == 0);
    assert(result.post_message_result == 0x89abcdefu);
}

static void test_message_104_wrong_wparam_returns_zero(void) {
    window_consumer_state state;
    window_consumer_event event;
    window_consumer_result result;

    memset(&state, 0, sizeof(state));
    memset(&event, 0, sizeof(event));
    memset(&result, 0, sizeof(result));
    event.message = 0x104;
    event.wparam = 0x74;
    event.imm_result = 0;
    event.async_result = 0x8000;
    window_consumer_process(&state, &event, &result);
    assert(result.result == 0);
    assert(result.call_count == 1);
    assert(result.calls[0] == WINDOW_CONSUMER_CALL_IMM);
}

static void test_message_112_returns_zero(void) {
    window_consumer_state state;
    window_consumer_event event;
    window_consumer_result result;

    memset(&state, 0, sizeof(state));
    memset(&event, 0, sizeof(event));
    memset(&result, 0, sizeof(result));
    event.message = 0x112;
    event.wparam = 0xF140;
    event.imm_result = 0;
    window_consumer_process(&state, &event, &result);
    assert(result.result == 0);
    assert(result.call_count == 1);
    assert(result.calls[0] == WINDOW_CONSUMER_CALL_IMM);
}

static void test_message_30f_returns_one(void) {
    window_consumer_state state;
    window_consumer_event event;
    window_consumer_result result;

    memset(&state, 0, sizeof(state));
    memset(&event, 0, sizeof(event));
    memset(&result, 0, sizeof(result));
    event.message = 0x30F;
    event.imm_result = 0;
    window_consumer_process(&state, &event, &result);
    assert(result.result == 1);
    assert(result.call_count == 1);
    assert(result.calls[0] == WINDOW_CONSUMER_CALL_IMM);
}

static void test_message_112_wrong_wparam_falls_back(void) {
    window_consumer_state state;
    window_consumer_event event;
    window_consumer_result result;

    memset(&state, 0, sizeof(state));
    memset(&event, 0, sizeof(event));
    memset(&result, 0, sizeof(result));
    event.message = 0x112;
    event.wparam = 0;
    event.imm_result = 0;
    event.def_result = 0x12345678;
    window_consumer_process(&state, &event, &result);
    assert(result.result == 0x12345678);
    assert(result.call_count == 2);
    assert(result.calls[0] == WINDOW_CONSUMER_CALL_IMM);
    assert(result.calls[1] == WINDOW_CONSUMER_CALL_DEF);
}

int main(void) {
    test_ime_nonzero_returns_without_fallback();
    test_default_message_calls_def_window_proc();
    test_special_message_sets_41c_flag();
    test_message_6_focus_order();
    test_message_6_helper_path();
    test_message_6_low_word_two_focus_order();
    test_message_1c_focus_order();
    test_message_1c_zero_uses_helper();
    test_message_104_async_nonnegative();
    test_message_104_async_negative_uses_helper();
    test_message_104_helper20_post_message_arguments();
    test_message_104_wrong_wparam_returns_zero();
    test_message_112_returns_zero();
    test_message_112_wrong_wparam_falls_back();
    test_message_30f_returns_one();
    return 0;
}
