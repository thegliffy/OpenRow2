#include "composed_input.h"
#include "wave299_composed_input_cases_generated.h"

#include <stdint.h>
#include <stdio.h>
#include <string.h>

#define WAVE299_UNUSED_ORDER 0xFFFFFFFFu

enum {
    ROW_SEQUENCE = 0,
    ROW_EVENT,
    ROW_CALLBACK_COUNT,
    ROW_ORDER0,
    ROW_ORDER1,
    ROW_MESSAGE,
    ROW_WPARAM,
    ROW_LPARAM,
    ROW_NEGATIVE,
    ROW_QPC_ENABLED,
    ROW_QPC_LO,
    ROW_QPC_HI,
    ROW_BASELINE_LO,
    ROW_BASELINE_HI,
    ROW_DIVISOR_LO,
    ROW_DIVISOR_HI,
    ROW_HWND,
    ROW_IMM_RESULT,
    ROW_DEF_RESULT,
    ROW_ASYNC_RESULT,
    ROW_KEYBOARD_TARGET,
    ROW_KEYBOARD_API_CALLS,
    ROW_KEYBOARD_HELPER_CALLS,
    ROW_MOUSE_TARGET,
    ROW_MOUSE_COMMON,
    ROW_MOUSE_HELPER_SEEN,
    ROW_MOUSE_HELPER_INDEX,
    ROW_MOUSE_ENTER_STUBS,
    ROW_MOUSE_LEAVE_STUBS,
    ROW_MOUSE_QPC_STUBS,
    ROW_MOUSE_INTERNAL_CALLS,
    ROW_CONSUMER_RESULT,
    ROW_CONSUMER_FLAG_FOCUS,
    ROW_CONSUMER_FLAG_41C,
    ROW_CONSUMER_CALL_COUNT,
    ROW_CONSUMER_CALL0,
    ROW_CONSUMER_CALL1,
    ROW_CONSUMER_CALL2,
    ROW_CONSUMER_CALL3,
    ROW_CONSUMER_CALL4,
    ROW_CONSUMER_CALL5,
    ROW_CONSUMER_CALL6,
    ROW_CONSUMER_CALL7,
    ROW_HELPER20_GLOBAL,
    ROW_POST_MESSAGE_RESULT,
    ROW_POST_MESSAGE_ARG0,
    ROW_POST_MESSAGE_ARG1,
    ROW_POST_MESSAGE_ARG2,
    ROW_POST_MESSAGE_ARG3,
    ROW_POST_MESSAGE_CALL_COUNT,
    ROW_NUMERIC_FIELDS
};

static void print_combined_state(const composed_input_state *state)
{
    uint8_t combined[INPUT_STATE_SIZE + CALLBACK1_STATE_SIZE + 2u];
    size_t index;
    input_state_serialize(&state->dispatch.keyboard, combined);
    callback1_state_serialize(&state->dispatch.mouse,
                              combined + INPUT_STATE_SIZE);
    combined[INPUT_STATE_SIZE + CALLBACK1_STATE_SIZE] =
        (uint8_t)state->consumer.focus_flag;
    combined[INPUT_STATE_SIZE + CALLBACK1_STATE_SIZE + 1u] =
        (uint8_t)state->consumer.flag_41c;
    for (index = 0; index < sizeof(combined); ++index) {
        printf("%02x", (unsigned int)combined[index]);
    }
}

int main(void)
{
    uint32_t sequence_index;
    for (sequence_index = 0;
         sequence_index < WAVE299_COMPOSED_SEQUENCE_COUNT;
         ++sequence_index) {
        const test_composed_sequence *sequence =
            &wave299_composed_sequences[sequence_index];
        composed_input_state state;
        uint32_t event_index;
        uint32_t callback_index;

        memset(&state, 0, sizeof(state));
        memcpy(&state.dispatch.keyboard,
               wave299_composed_initial_bytes + sequence->keyboard_offset,
               INPUT_STATE_SIZE);
        memcpy(&state.dispatch.mouse,
               wave299_composed_initial_bytes + sequence->mouse_offset,
               CALLBACK1_STATE_SIZE);
        state.dispatch.callback_count = sequence->callback_count;
        for (callback_index = 0;
             callback_index < sequence->callback_count;
             ++callback_index) {
            uint32_t callback_value =
                wave299_composed_callbacks[sequence->callbacks_offset + callback_index];
            if (callback_value > (uint32_t)INPUT_DISPATCH_MOUSE) {
                fprintf(stderr, "invalid generated callback value\n");
                return 2;
            }
            state.dispatch.callbacks[callback_index] =
                (input_dispatch_callback)callback_value;
        }
        state.consumer.focus_flag = sequence->initial_focus_flag;
        state.consumer.flag_41c = sequence->initial_41c_flag;

        for (event_index = 0;
             event_index < sequence->event_count;
             ++event_index) {
            const test_composed_event *generated =
                wave299_composed_events + sequence->event_offset + event_index;
            composed_input_event event;
            composed_input_result result;
            uint32_t row[ROW_NUMERIC_FIELDS];
            uint32_t index;

            event.message = generated->message;
            event.wparam = generated->wparam;
            event.lparam = generated->lparam;
            event.negative = generated->negative;
            event.qpc_enabled = generated->qpc_enabled;
            event.qpc = generated->qpc;
            event.baseline = generated->baseline;
            event.divisor = generated->divisor;
            event.hwnd = generated->hwnd;
            event.imm_result = generated->imm_result;
            event.def_result = generated->def_result;
            event.async_result = generated->async_result;
            event.post_message_result = generated->def_result;
            state.consumer.helper20_global = generated->hwnd;
            composed_input_process_event(&state, &event, &result);

            memset(row, 0, sizeof(row));
            row[ROW_SEQUENCE] = sequence_index;
            row[ROW_EVENT] = event_index;
            row[ROW_CALLBACK_COUNT] = state.dispatch.callback_count;
            row[ROW_ORDER0] = result.dispatch.called_count > 0u ?
                (uint32_t)result.dispatch.order[0] : WAVE299_UNUSED_ORDER;
            row[ROW_ORDER1] = result.dispatch.called_count > 1u ?
                (uint32_t)result.dispatch.order[1] : WAVE299_UNUSED_ORDER;
            row[ROW_MESSAGE] = event.message;
            row[ROW_WPARAM] = event.wparam;
            row[ROW_LPARAM] = event.lparam;
            row[ROW_NEGATIVE] = event.negative;
            row[ROW_QPC_ENABLED] = event.qpc_enabled;
            row[ROW_QPC_LO] = (uint32_t)(event.qpc & 0xFFFFFFFFu);
            row[ROW_QPC_HI] = (uint32_t)(event.qpc >> 32);
            row[ROW_BASELINE_LO] = (uint32_t)(event.baseline & 0xFFFFFFFFu);
            row[ROW_BASELINE_HI] = (uint32_t)(event.baseline >> 32);
            row[ROW_DIVISOR_LO] = (uint32_t)(event.divisor & 0xFFFFFFFFu);
            row[ROW_DIVISOR_HI] = (uint32_t)(event.divisor >> 32);
            row[ROW_HWND] = event.hwnd;
            row[ROW_IMM_RESULT] = event.imm_result;
            row[ROW_DEF_RESULT] = event.def_result;
            row[ROW_ASYNC_RESULT] = event.async_result;
            row[ROW_KEYBOARD_TARGET] = result.dispatch.keyboard_target;
            row[ROW_KEYBOARD_API_CALLS] = result.dispatch.keyboard_api_calls;
            row[ROW_KEYBOARD_HELPER_CALLS] = result.dispatch.keyboard_helper_calls;
            row[ROW_MOUSE_TARGET] = result.dispatch.mouse_result.target;
            row[ROW_MOUSE_COMMON] = result.dispatch.mouse_result.common;
            row[ROW_MOUSE_HELPER_SEEN] = result.dispatch.mouse_result.helper_seen;
            row[ROW_MOUSE_HELPER_INDEX] = result.dispatch.mouse_result.helper_index;
            row[ROW_MOUSE_ENTER_STUBS] = result.dispatch.mouse_result.enter_stubs;
            row[ROW_MOUSE_LEAVE_STUBS] = result.dispatch.mouse_result.leave_stubs;
            row[ROW_MOUSE_QPC_STUBS] = result.dispatch.mouse_result.qpc_stubs;
            row[ROW_MOUSE_INTERNAL_CALLS] = result.dispatch.mouse_result.internal_calls;
            row[ROW_CONSUMER_RESULT] = result.consumer.result;
            row[ROW_CONSUMER_FLAG_FOCUS] = result.consumer.flag_focus;
            row[ROW_CONSUMER_FLAG_41C] = result.consumer.flag_41c;
            row[ROW_CONSUMER_CALL_COUNT] = result.consumer.call_count;
            for (index = 0; index < WINDOW_CONSUMER_MAX_CALLS; ++index) {
                row[ROW_CONSUMER_CALL0 + index] = result.consumer.calls[index];
            }
            row[ROW_HELPER20_GLOBAL] = result.consumer.helper20_global;
            row[ROW_POST_MESSAGE_RESULT] = result.consumer.post_message_result;
            for (index = 0; index < 4u; ++index) {
                row[ROW_POST_MESSAGE_ARG0 + index] =
                    result.consumer.post_message_arguments[index];
            }
            row[ROW_POST_MESSAGE_CALL_COUNT] = result.consumer.post_message_call_count;
            for (index = 0; index < (uint32_t)ROW_NUMERIC_FIELDS; ++index) {
                printf("%08lx ", (unsigned long)row[index]);
            }
            print_combined_state(&state);
            putchar('\n');
        }
    }
    return 0;
}
