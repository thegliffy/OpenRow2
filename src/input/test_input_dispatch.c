#include "input_dispatch.h"

#include <assert.h>
#include <string.h>

static void test_zero_callbacks_do_nothing(void) {
    input_dispatch_state state;
    input_dispatch_event event;
    input_dispatch_result result;

    memset(&state, 0, sizeof(state));
    memset(&event, 0, sizeof(event));
    state.callback_count = 0;
    state.keyboard.guard = 1;
    event.message = 0x100;
    input_dispatch_process_event(&state, &event, &result);
    assert(result.called_count == 0);
    assert(result.keyboard_target == 0);
    assert(result.keyboard_api_calls == 0);
    assert(result.keyboard_helper_calls == 0);
    assert(result.mouse_result.target == 0);
}

static void test_one_callback_forwards_keyboard(void) {
    input_dispatch_state state;
    input_dispatch_event event;
    input_dispatch_result result;

    memset(&state, 0, sizeof(state));
    memset(&event, 0, sizeof(event));
    state.callback_count = 1;
    state.callbacks[0] = INPUT_DISPATCH_KEYBOARD;
    state.keyboard.guard = 1;
    event.message = 0x100;
    event.lparam = 0x001D0000;
    input_dispatch_process_event(&state, &event, &result);
    assert(result.called_count == 1);
    assert(result.order[0] == INPUT_DISPATCH_KEYBOARD);
    assert(result.keyboard_target == INPUT_DOWN_TARGET);
    assert(result.keyboard_api_calls == 1);
    assert(result.keyboard_helper_calls == 1);
    assert(result.mouse_result.target == 0);
    assert(state.keyboard.down_counter == 1);
    assert(state.keyboard.down_records[0] == 0x1D);
}

static void test_one_callback_forwards_mouse(void) {
    input_dispatch_state state;
    input_dispatch_event event;
    input_dispatch_result result;

    memset(&state, 0, sizeof(state));
    memset(&event, 0, sizeof(event));
    state.callback_count = 1;
    state.callbacks[0] = INPUT_DISPATCH_MOUSE;
    state.mouse.records[7] = 1;
    event.message = 0x202;
    input_dispatch_process_event(&state, &event, &result);
    assert(result.called_count == 1);
    assert(result.order[0] == INPUT_DISPATCH_MOUSE);
    assert(result.keyboard_target == 0);
    assert(result.mouse_result.target == 0x00C1F037u);
    assert(result.mouse_result.common == 0);
    assert(result.mouse_result.helper_seen == 0);
    assert(result.mouse_result.enter_stubs == 1);
    assert(result.mouse_result.leave_stubs == 1);
    assert(state.mouse.records[5] == 1);
    assert(state.mouse.records[7] == 0);
}

static void test_two_callbacks_forward_both(void) {
    input_dispatch_state state;
    input_dispatch_event event;
    input_dispatch_result result;

    memset(&state, 0, sizeof(state));
    memset(&event, 0, sizeof(event));
    state.callback_count = 2;
    state.callbacks[0] = INPUT_DISPATCH_KEYBOARD;
    state.callbacks[1] = INPUT_DISPATCH_MOUSE;
    state.keyboard.guard = 1;
    event.message = 0x100;
    event.lparam = 0x001D0000;
    input_dispatch_process_event(&state, &event, &result);
    assert(result.called_count == 2);
    assert(result.order[0] == INPUT_DISPATCH_KEYBOARD);
    assert(result.order[1] == INPUT_DISPATCH_MOUSE);
    assert(result.keyboard_target == INPUT_DOWN_TARGET);
    assert(result.keyboard_api_calls == 1);
    assert(result.keyboard_helper_calls == 1);
    assert(result.mouse_result.target == 0x00C1F0FDu);
    assert(result.mouse_result.common == 1);
    assert(state.keyboard.down_counter == 1);
}

static void test_keyboard_wraparound_resets_counter(void) {
    input_dispatch_state state;
    input_dispatch_event event;
    input_dispatch_result result;

    memset(&state, 0, sizeof(state));
    memset(&event, 0, sizeof(event));
    state.callback_count = 1;
    state.callbacks[0] = INPUT_DISPATCH_KEYBOARD;
    state.keyboard.guard = 1;
    state.keyboard.down_counter = 31;
    state.keyboard.down_records[31 * INPUT_RECORD_STRIDE] = 0x5A;
    event.message = 0x100;
    event.lparam = 0x00110000;
    input_dispatch_process_event(&state, &event, &result);
    assert(result.keyboard_target == INPUT_DOWN_TARGET);
    assert(state.keyboard.down_counter == 0);
    assert(state.keyboard.down_records[31 * INPUT_RECORD_STRIDE] == 0x11);
    assert(state.keyboard.down_records[31 * INPUT_RECORD_STRIDE + 4] == 1);
}

static void test_suppressed_keyboard_event_preserves_records(void) {
    input_dispatch_state state;
    input_dispatch_event event;
    input_dispatch_result result;
    uint8_t before[INPUT_RECORD_STRIDE];

    memset(&state, 0, sizeof(state));
    memset(&event, 0, sizeof(event));
    state.callback_count = 1;
    state.callbacks[0] = INPUT_DISPATCH_KEYBOARD;
    state.keyboard.guard = 0;
    state.keyboard.down_counter = 2;
    memcpy(before, state.keyboard.down_records + 2 * INPUT_RECORD_STRIDE,
           sizeof(before));
    before[0] = 0x5A;
    before[4] = 1;
    memcpy(state.keyboard.down_records + 2 * INPUT_RECORD_STRIDE,
           before, sizeof(before));
    event.message = 0x100;
    event.lparam = 0x00110000;
    input_dispatch_process_event(&state, &event, &result);
    assert(result.keyboard_target == 0);
    assert(result.keyboard_api_calls == 0);
    assert(result.keyboard_helper_calls == 0);
    assert(state.keyboard.down_counter == 2);
    assert(memcmp(state.keyboard.down_records + 2 * INPUT_RECORD_STRIDE,
                  before, sizeof(before)) == 0);
}

static void test_extended_key_adjustment_is_applied(void) {
    input_dispatch_state state;
    input_dispatch_event event;
    input_dispatch_result result;

    memset(&state, 0, sizeof(state));
    memset(&event, 0, sizeof(event));
    state.callback_count = 1;
    state.callbacks[0] = INPUT_DISPATCH_KEYBOARD;
    state.keyboard.guard = 1;
    event.message = 0x100;
    event.lparam = 0x01110000;
    input_dispatch_process_event(&state, &event, &result);
    assert(result.keyboard_target == INPUT_DOWN_TARGET);
    assert(state.keyboard.down_records[0] == 0x91);
    assert(state.keyboard.down_counter == 1);
}

static void test_reversed_table_order_is_preserved(void) {
    input_dispatch_state state;
    input_dispatch_event event;
    input_dispatch_result result;

    memset(&state, 0, sizeof(state));
    memset(&event, 0, sizeof(event));
    state.callback_count = 2;
    state.callbacks[0] = INPUT_DISPATCH_MOUSE;
    state.callbacks[1] = INPUT_DISPATCH_KEYBOARD;
    state.mouse.records[7] = 1;
    event.message = 0x202;
    input_dispatch_process_event(&state, &event, &result);
    assert(result.called_count == 2);
    assert(result.order[0] == INPUT_DISPATCH_MOUSE);
    assert(result.order[1] == INPUT_DISPATCH_KEYBOARD);
    assert(result.keyboard_target == 0);
    assert(result.mouse_result.target == 0x00C1F037u);
    assert(result.mouse_result.common == 0);
    assert(state.mouse.records[5] == 1);
    assert(state.mouse.records[7] == 0);
}

static void test_count_above_two_is_rejected(void) {
    input_dispatch_state state;
    input_dispatch_event event;
    input_dispatch_result result;

    memset(&state, 0, sizeof(state));
    memset(&event, 0, sizeof(event));
    state.callback_count = 3;
    input_dispatch_process_event(&state, &event, &result);
    assert(result.invalid == INPUT_DISPATCH_INVALID_COUNT);
    assert(result.called_count == 0);
}

static void test_invalid_callback_is_rejected(void) {
    input_dispatch_state state;
    input_dispatch_event event;
    input_dispatch_result result;

    memset(&state, 0, sizeof(state));
    memset(&event, 0, sizeof(event));
    state.callback_count = 1;
    state.callbacks[0] = (input_dispatch_callback)99;
    input_dispatch_process_event(&state, &event, &result);
    assert(result.invalid == INPUT_DISPATCH_INVALID_CALLBACK);
    assert(result.called_count == 0);
}

static void test_duplicate_callback_is_rejected(void) {
    input_dispatch_state state;
    input_dispatch_event event;
    input_dispatch_result result;

    memset(&state, 0, sizeof(state));
    memset(&event, 0, sizeof(event));
    state.callback_count = 2;
    state.callbacks[0] = INPUT_DISPATCH_KEYBOARD;
    state.callbacks[1] = INPUT_DISPATCH_KEYBOARD;
    input_dispatch_process_event(&state, &event, &result);
    assert(result.invalid == INPUT_DISPATCH_DUPLICATE_CALLBACK);
    assert(result.called_count == 0);
}

int main(void) {
    test_zero_callbacks_do_nothing();
    test_count_above_two_is_rejected();
    test_invalid_callback_is_rejected();
    test_duplicate_callback_is_rejected();
    test_one_callback_forwards_keyboard();
    test_one_callback_forwards_mouse();
    test_two_callbacks_forward_both();
    test_keyboard_wraparound_resets_counter();
    test_suppressed_keyboard_event_preserves_records();
    test_extended_key_adjustment_is_applied();
    test_reversed_table_order_is_preserved();
    return 0;
}
