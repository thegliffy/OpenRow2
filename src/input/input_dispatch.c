#include "input_dispatch.h"

#include <string.h>

void input_dispatch_process_event(input_dispatch_state *state,
                                  const input_dispatch_event *event,
                                  input_dispatch_result *result)
{
    callback1_event mouse_event = {
        event->message, event->wparam, event->lparam, event->qpc_enabled,
        event->qpc, event->baseline, event->divisor,
    };
    uint32_t index;

    memset(result, 0, sizeof(*result));
    if (state->callback_count > INPUT_DISPATCH_MAX_CALLBACKS) {
        result->invalid = INPUT_DISPATCH_INVALID_COUNT;
        return;
    }
    if (state->callback_count == 2 &&
        state->callbacks[0] == state->callbacks[1]) {
        result->invalid = INPUT_DISPATCH_DUPLICATE_CALLBACK;
        return;
    }
    for (index = 0; index < state->callback_count; index++) {
        input_dispatch_callback callback = state->callbacks[index];
        if (callback != INPUT_DISPATCH_KEYBOARD && callback != INPUT_DISPATCH_MOUSE) {
            result->invalid = INPUT_DISPATCH_INVALID_CALLBACK;
            return;
        }
    }
    for (index = 0; index < state->callback_count; index++) {
        input_dispatch_callback callback = state->callbacks[index];
        if (callback == INPUT_DISPATCH_KEYBOARD) {
            uint32_t api_calls;
            uint32_t helper_calls;
            result->order[result->called_count++] = callback;
            result->keyboard_target = keyboard_process_message(
                &state->keyboard, event->message, event->wparam, event->lparam,
                event->negative, &api_calls, &helper_calls);
            result->keyboard_api_calls = api_calls;
            result->keyboard_helper_calls = helper_calls;
        } else if (callback == INPUT_DISPATCH_MOUSE) {
            result->order[result->called_count++] = callback;
            callback1_process_event(&state->mouse, &mouse_event, &result->mouse_result);
        } else {
            return;
        }
    }
}
