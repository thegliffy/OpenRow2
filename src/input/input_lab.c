#include "composed_input.h"

#include <stdio.h>
#include <string.h>

typedef struct {
    const char *name;
    uint32_t message;
    uint32_t wparam;
    uint32_t lparam;
    uint32_t negative;
    uint32_t qpc_enabled;
    uint64_t qpc;
    uint64_t baseline;
    uint64_t divisor;
    uint32_t hwnd;
    uint32_t imm_result;
    uint32_t def_result;
    uint32_t async_result;
    uint32_t post_message_result;
} lab_event;

static const lab_event lab_events[] = {
    {"key_down_w", 0x100u, 0u, 0x00110000u, 0u, 0u, 0u, 0u, 0u, 0u, 0u, 0u, 0u, 0u},
    {"key_down_a", 0x100u, 0u, 0x001E0000u, 0u, 0u, 0u, 0u, 0u, 0u, 0u, 0u, 0u, 0u},
    {"key_down_s", 0x100u, 0u, 0x001F0000u, 0u, 0u, 0u, 0u, 0u, 0u, 0u, 0u, 0u, 0u},
    {"key_down_d", 0x100u, 0u, 0x00200000u, 0u, 0u, 0u, 0u, 0u, 0u, 0u, 0u, 0u, 0u},
    {"mouse_delta_plus_14", 0x20Au, 0x000E0000u, 0u, 0u, 0u, 0u, 0u, 0u, 0u, 0u, 0u, 0u, 0u},
    {"mouse_delta_minus_3", 0x20Au, 0xFFFD0000u, 0u, 0u, 0u, 0u, 0u, 0u, 0u, 0u, 0u, 0u, 0u},
    {"window_focus", 0x6u, 0x00010001u, 0u, 0u, 0u, 0u, 0u, 0u, 0u, 0u, 0u, 0u, 0u},
    {"key_up_w", 0x101u, 0u, 0x00110000u, 0u, 0u, 0u, 0u, 0u, 0u, 0u, 0u, 0u, 0u},
};

static composed_input_event host_to_core_event(const lab_event *source)
{
    composed_input_event event;
    memset(&event, 0, sizeof(event));
    event.message = source->message;
    event.wparam = source->wparam;
    event.lparam = source->lparam;
    event.negative = source->negative;
    event.qpc_enabled = source->qpc_enabled;
    event.qpc = source->qpc;
    event.baseline = source->baseline;
    event.divisor = source->divisor;
    event.hwnd = source->hwnd;
    event.imm_result = source->imm_result;
    event.def_result = source->def_result;
    event.async_result = source->async_result;
    event.post_message_result = source->post_message_result;
    return event;
}

static uint32_t count_records(const uint8_t *records)
{
    uint32_t count = 0;
    uint32_t index;
    for (index = 0; index < INPUT_RECORD_COUNT; ++index) {
        if (records[index * INPUT_RECORD_STRIDE + 4] != 0) {
            ++count;
        }
    }
    return count;
}

int main(void)
{
    composed_input_state state;
    uint32_t index;

    memset(&state, 0, sizeof(state));
    state.dispatch.callback_count = 2;
    state.dispatch.callbacks[0] = INPUT_DISPATCH_KEYBOARD;
    state.dispatch.callbacks[1] = INPUT_DISPATCH_MOUSE;
    state.dispatch.keyboard.guard = 1;
    state.consumer.helper20_global = 0x12345678u;

    printf("OpenRow2 Input Lab\n");
    printf("event log\n");
    for (index = 0; index < (uint32_t)(sizeof(lab_events) / sizeof(lab_events[0])); ++index) {
        composed_input_event event = host_to_core_event(&lab_events[index]);
        composed_input_result result;
        composed_input_process_event(&state, &event, &result);
        printf("%02u %s message=%u target=%u consumer_calls=%u\n",
               index, lab_events[index].name, event.message,
               result.dispatch.keyboard_target, result.consumer.call_count);
    }
    printf("events_replayed=%u\n",
           (unsigned)(sizeof(lab_events) / sizeof(lab_events[0])));
    printf("down_records=%u\n", count_records(state.dispatch.keyboard.down_records));
    printf("up_records=%u\n", count_records(state.dispatch.keyboard.up_records));
    printf("mouse_scalar=%u\n", state.dispatch.mouse.scalar);
    printf("focus=%u\n", state.consumer.focus_flag);
    printf("callbacks=%u\n", state.dispatch.callback_count);
    printf("window-message diagnostic only; gameplay input consumption is not established\n");
    printf("status=ok\n");
    return 0;
}
