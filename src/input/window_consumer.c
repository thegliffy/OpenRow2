#include "window_consumer.h"

#include <string.h>

static void record_call(window_consumer_result *result, window_consumer_call call)
{
    if (result->call_count < WINDOW_CONSUMER_MAX_CALLS) {
        result->calls[result->call_count++] = (uint32_t)call;
    }
}

void window_consumer_process(const window_consumer_state *state,
                             const window_consumer_event *event,
                             window_consumer_result *result)
{
    memset(result, 0, sizeof(*result));
    result->flag_focus = state->focus_flag;
    result->flag_41c = state->flag_41c;
    record_call(result, WINDOW_CONSUMER_CALL_IMM);
    result->result = event->imm_result;
    if (event->imm_result != 0) {
        return;
    }
    if (event->message == 0x6u &&
        ((event->wparam & 0xFFFFu) == 1u ||
         (event->wparam & 0xFFFFu) == 2u)) {
        result->flag_focus = 1;
        record_call(result, WINDOW_CONSUMER_CALL_EXTRA);
        record_call(result, WINDOW_CONSUMER_CALL_FOCUS);
        record_call(result, WINDOW_CONSUMER_CALL_DEF);
        result->result = event->def_result;
        return;
    }
    if (event->message == 0x104u && event->wparam != 0x73u) {
        result->result = 0;
        return;
    }
    if (event->message == 0x104u && event->wparam == 0x73u) {
        record_call(result, WINDOW_CONSUMER_CALL_ASYNC);
        if ((event->async_result & 0x8000u) == 0) {
            result->result = 0;
            return;
        }
        record_call(result, WINDOW_CONSUMER_CALL_HELPER_20);
        result->result = 0;
        return;
    }
    if (event->message == 0x1Cu && event->wparam != 0) {
        result->flag_focus = 1;
        record_call(result, WINDOW_CONSUMER_CALL_FOCUS);
        record_call(result, WINDOW_CONSUMER_CALL_EXTRA);
        record_call(result, WINDOW_CONSUMER_CALL_DEF);
        result->result = event->def_result;
        return;
    }
    if (event->message == 0x1Cu) {
        result->flag_focus = 0;
        record_call(result, WINDOW_CONSUMER_CALL_HELPER_50);
        record_call(result, WINDOW_CONSUMER_CALL_DEF);
        result->result = event->def_result;
        return;
    }
    if (event->message == 0x6u) {
        result->flag_focus = 0;
        record_call(result, WINDOW_CONSUMER_CALL_HELPER_50);
        record_call(result, WINDOW_CONSUMER_CALL_DEF);
        result->result = event->def_result;
        return;
    }
    if (event->message == 0x30Fu) {
        result->result = 1;
        return;
    }
    if (event->message == 0x112u && event->wparam == 0xF140u) {
        result->result = 0;
        return;
    }
    if (event->message == 0x2u || event->message == 0x10u ||
        event->message == 0x12u) {
        result->flag_41c = 1;
        result->result = 0;
        return;
    }
    record_call(result, WINDOW_CONSUMER_CALL_DEF);
    result->result = event->def_result;
}
