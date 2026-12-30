#include "window_consumer.h"
#include "wave298_window_consumer_cases_generated.h"

#include <stdio.h>

int main(void) {
    uint32_t index;
    for (index = 0; index < WAVE298_CONSUMER_CASE_COUNT; ++index) {
        const wave298_consumer_case *test_case = &wave298_consumer_cases[index];
        window_consumer_state state;
        window_consumer_event event;
        window_consumer_result result;
        char state_hex[5];

        state.focus_flag = test_case->initial_focus_flag;
        state.flag_41c = test_case->initial_41c_flag;
        state.helper20_global = test_case->hwnd;
        event.message = test_case->message;
        event.wparam = test_case->wparam;
        event.lparam = test_case->lparam;
        event.hwnd = test_case->hwnd;
        event.imm_result = test_case->imm_result;
        event.def_result = test_case->def_result;
        event.async_result = test_case->async_result;
        event.post_message_result = test_case->def_result;
        window_consumer_process(&state, &event, &result);
        snprintf(state_hex, sizeof(state_hex), "%02x%02x",
                 (unsigned int)result.flag_focus,
                 (unsigned int)result.flag_41c);
        printf("%08lx %08lx %08lx %08lx %08lx "
               "%08lx %08lx %08lx %08lx %08lx "
               "%08lx %08lx %08lx %08lx %08lx "
               "%08lx %08lx %08lx %08lx %08lx "
               "%08lx %08lx %08lx %08lx %08lx %08lx %08lx %s\n",
               (unsigned long)index,
               (unsigned long)event.message, (unsigned long)event.wparam,
               (unsigned long)event.lparam, (unsigned long)event.hwnd,
               (unsigned long)event.imm_result, (unsigned long)event.def_result,
               (unsigned long)event.async_result, (unsigned long)result.result,
               (unsigned long)result.flag_focus, (unsigned long)result.flag_41c,
               (unsigned long)result.call_count,
               (unsigned long)result.calls[0], (unsigned long)result.calls[1],
               (unsigned long)result.calls[2], (unsigned long)result.calls[3],
               (unsigned long)result.calls[4], (unsigned long)result.calls[5],
               (unsigned long)result.calls[6], (unsigned long)result.calls[7],
               (unsigned long)result.helper20_global,
               (unsigned long)result.post_message_result,
               (unsigned long)result.post_message_arguments[0],
               (unsigned long)result.post_message_arguments[1],
               (unsigned long)result.post_message_arguments[2],
               (unsigned long)result.post_message_arguments[3],
               (unsigned long)result.post_message_call_count,
               state_hex);
    }
    return 0;
}
