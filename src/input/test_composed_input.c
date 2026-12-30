#include "composed_input.h"

#include <assert.h>
#include <string.h>

static void test_keyboard_dispatch_reaches_consumer(void) {
    composed_input_state state;
    composed_input_event event;
    composed_input_result result;

    memset(&state, 0, sizeof(state));
    memset(&event, 0, sizeof(event));
    state.dispatch.callback_count = 1;
    state.dispatch.callbacks[0] = INPUT_DISPATCH_KEYBOARD;
    state.dispatch.keyboard.guard = 1;
    event.message = 0x100u;
    event.lparam = 0x001D0000u;
    composed_input_process_event(&state, &event, &result);
    assert(result.dispatch.called_count == 1);
    assert(result.dispatch.keyboard_target == INPUT_DOWN_TARGET);
    assert(result.consumer.call_count == 2);
    assert(result.consumer.calls[0] == WINDOW_CONSUMER_CALL_IMM);
    assert(result.consumer.calls[1] == WINDOW_CONSUMER_CALL_DEF);
    assert(state.dispatch.keyboard.down_counter == 1);
}

static void test_consumer_state_persists(void) {
    composed_input_state state;
    composed_input_event event;
    composed_input_result result;

    memset(&state, 0, sizeof(state));
    memset(&event, 0, sizeof(event));
    event.message = 0x6u;
    event.wparam = 0x00010001u;
    event.def_result = 0x12345678u;
    composed_input_process_event(&state, &event, &result);
    assert(result.dispatch.called_count == 0);
    assert(result.consumer.flag_focus == 1);
    assert(result.consumer.result == event.def_result);
    assert(state.consumer.focus_flag == 1);
}

static void test_both_callbacks_reach_consumer(void) {
    composed_input_state state;
    composed_input_event event;
    composed_input_result result;

    memset(&state, 0, sizeof(state));
    memset(&event, 0, sizeof(event));
    state.dispatch.callback_count = 2;
    state.dispatch.callbacks[0] = INPUT_DISPATCH_KEYBOARD;
    state.dispatch.callbacks[1] = INPUT_DISPATCH_MOUSE;
    state.dispatch.keyboard.guard = 1;
    event.message = 0x100u;
    event.lparam = 0x001D0000u;
    composed_input_process_event(&state, &event, &result);
    assert(result.dispatch.called_count == 2);
    assert(result.consumer.call_count == 2);
}

static void test_composed_helper20_post_message(void) {
    composed_input_state state;
    composed_input_event event;
    composed_input_result result;

    memset(&state, 0, sizeof(state));
    memset(&event, 0, sizeof(event));
    state.consumer.helper20_global = 0x12345678u;
    event.message = 0x104u;
    event.wparam = 0x73u;
    event.async_result = 0x8000u;
    event.post_message_result = 0x89abcdefu;
    composed_input_process_event(&state, &event, &result);
    assert(result.consumer.result == 0);
    assert(result.consumer.call_count == 3);
    assert(result.consumer.calls[2] == WINDOW_CONSUMER_CALL_HELPER_20);
    assert(result.consumer.post_message_call_count == 1);
    assert(result.consumer.post_message_arguments[0] == 0x12345678u);
    assert(result.consumer.post_message_arguments[1] == 0x10u);
    assert(result.consumer.post_message_arguments[2] == 0);
    assert(result.consumer.post_message_arguments[3] == 0);
    assert(result.consumer.post_message_result == 0x89abcdefu);
}

int main(void) {
    test_keyboard_dispatch_reaches_consumer();
    test_consumer_state_persists();
    test_both_callbacks_reach_consumer();
    test_composed_helper20_post_message();
    return 0;
}
