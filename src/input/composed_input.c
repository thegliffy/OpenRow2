#include "composed_input.h"

#include <string.h>

void composed_input_process_event(composed_input_state *state,
                                  const composed_input_event *event,
                                  composed_input_result *result)
{
    input_dispatch_event dispatch_event = {
        event->message, event->wparam, event->lparam, event->negative,
        event->qpc_enabled, event->qpc, event->baseline, event->divisor,
    };
    window_consumer_event consumer_event = {
        event->message, event->wparam, event->lparam, event->hwnd,
        event->imm_result, event->def_result, event->async_result,
        event->post_message_result,
    };

    memset(result, 0, sizeof(*result));
    input_dispatch_process_event(&state->dispatch, &dispatch_event, &result->dispatch);
    window_consumer_process(&state->consumer, &consumer_event, &result->consumer);
    state->consumer.focus_flag = result->consumer.flag_focus;
    state->consumer.flag_41c = result->consumer.flag_41c;
}
