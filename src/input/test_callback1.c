#include "callback1.h"

#include <assert.h>
#include <string.h>

static void test_helper_201_qpc_disabled(void) {
    callback1_state state = {0};
    callback1_event event = {0};
    callback1_result result;

    state.records[0] = 100;
    event.message = 0x201;
    event.qpc_enabled = 0;
    event.divisor = 10;
    callback1_process_event(&state, &event, &result);
    assert(result.target == 0x00C1F01Bu);
    assert(result.helper_seen == 1);
    assert(result.helper_index == 0);
    assert(result.qpc_stubs == 0);
    assert(result.internal_calls == 0);
    assert(state.records[0] == 0);
    assert(state.records[4] == 1);
    assert(state.records[6] == 1);
    assert(state.records[7] == 1);
}

static void test_helper_201_qpc_enabled(void) {
    callback1_state state = {0};
    callback1_event event = {0};
    callback1_result result;

    state.records[0] = 100;
    event.message = 0x201;
    event.qpc_enabled = 1;
    event.qpc = 1000;
    event.baseline = 0;
    event.divisor = 10;
    callback1_process_event(&state, &event, &result);
    assert(result.target == 0x00C1F01Bu);
    assert(result.helper_seen == 1);
    assert(result.helper_index == 0);
    assert(result.qpc_stubs == 2);
    assert(result.internal_calls == 2);
    assert(state.records[0] == 100);
    assert(state.records[4] == 1);
    assert(state.records[6] == 1);
    assert(state.records[7] == 1);
}

static void test_helper_record_indices(void) {
    callback1_state state = {0};
    callback1_event event = {0};
    callback1_result result;

    state.records[23] = 1;
    event.message = 0x204;
    event.qpc_enabled = 0;
    event.divisor = 10;
    callback1_process_event(&state, &event, &result);
    assert(result.target == 0x00C1F062u);
    assert(result.helper_seen == 1);
    assert(result.helper_index == 2);
    assert(result.qpc_stubs == 0);
    assert(result.internal_calls == 0);
    assert(state.records[23] == 1);

    memset(&state, 0, sizeof(state));
    state.records[8] = 0x6F;
    state.records[9] = 0xFE;
    state.records[10] = 0xFF;
    state.records[11] = 0xFF;
    state.records[15] = 2;
    event.message = 0x207;
    callback1_process_event(&state, &event, &result);
    assert(result.target == 0x00C1F0A8u);
    assert(result.helper_seen == 1);
    assert(result.helper_index == 1);
    assert(state.records[8] == 0);
    assert(state.records[12] == 1);
    assert(state.records[14] == 0);
    assert(state.records[15] == 1);
}

static void test_direct_record_indices(void) {
    callback1_state state = {0};
    callback1_event event = {0};
    callback1_result result;

    event.message = 0x205;
    callback1_process_event(&state, &event, &result);
    assert(result.target == 0x00C1F081u);
    assert(result.common == 1);
    assert(result.enter_stubs == 1);
    assert(result.leave_stubs == 1);

    memset(&state, 0, sizeof(state));
    state.records[15] = 1;
    event.message = 0x208;
    callback1_process_event(&state, &event, &result);
    assert(result.target == 0x00C1F0C7u);
    assert(result.common == 0);
    assert(state.records[13] == 1);
    assert(state.records[15] == 0);
}

static void test_direct_record_guard_complements(void) {
    callback1_state state = {0};
    callback1_event event = {0};
    callback1_result result;

    state.records[23] = 1;
    event.message = 0x205;
    callback1_process_event(&state, &event, &result);
    assert(result.target == 0x00C1F081u);
    assert(result.common == 0);
    assert(state.records[21] == 1);
    assert(state.records[23] == 0);

    memset(&state, 0, sizeof(state));
    event.message = 0x208;
    callback1_process_event(&state, &event, &result);
    assert(result.target == 0x00C1F0C7u);
    assert(result.common == 1);
}

static void test_common_messages(void) {
    callback1_state state = {0};
    callback1_event event = {0};
    callback1_result result;
    uint32_t messages[] = {0x203, 0x206, 0x209, 0x200, 0x20B};
    int i;

    state.unrelated[0] = 0xA5;
    for (i = 0; i < 5; ++i) {
        event.message = messages[i];
        callback1_process_event(&state, &event, &result);
        assert(result.target == CALLBACK1_COMMON_TARGET);
        assert(result.common == 1);
        assert(result.enter_stubs == 1);
        assert(result.leave_stubs == 1);
        assert(state.unrelated[0] == 0xA5);
    }
}

static void test_scalar_delta(void) {
    callback1_state state = {0};
    callback1_event event = {0};
    callback1_result result;

    state.scalar = 5;
    event.message = 0x20A;
    event.w_param = 0x00030000;
    callback1_process_event(&state, &event, &result);
    assert(result.target == 0x00C1F0EEu);
    assert(result.common == 1);
    assert(state.scalar == 8);

    state.scalar = 5;
    event.w_param = 0xFFFF0000;
    callback1_process_event(&state, &event, &result);
    assert(result.target == 0x00C1F0EEu);
    assert(result.common == 1);
    assert(state.scalar == 4);
}

static void test_zero_divisor_is_invalid_without_state_writes(void) {
    callback1_state state = {0};
    callback1_state before;
    callback1_event event = {0};
    callback1_result result;

    state.records[0] = 100;
    before = state;
    event.message = 0x201;
    event.qpc_enabled = 1;
    event.qpc = 1000;
    event.baseline = 0;
    event.divisor = 0;
    callback1_process_event(&state, &event, &result);
    assert(result.invalid == 1);
    assert(result.target == 0x00C1F01Bu);
    assert(result.qpc_stubs == 0);
    assert(result.internal_calls == 0);
    assert(result.enter_stubs == 0);
    assert(result.leave_stubs == 0);
    assert(memcmp(&state, &before, sizeof(state)) == 0);
}

static void test_guarded_zero_divisor_remains_guarded_noop(void) {
    callback1_state state = {0};
    callback1_state before;
    callback1_event event = {0};
    callback1_result result;

    state.records[7] = 1;
    before = state;
    event.message = 0x201;
    event.qpc_enabled = 1;
    event.qpc = 1000;
    event.baseline = 0;
    event.divisor = 0;
    callback1_process_event(&state, &event, &result);
    assert(result.invalid == 0);
    assert(result.enter_stubs == 1);
    assert(result.leave_stubs == 1);
    assert(result.qpc_stubs == 0);
    assert(result.internal_calls == 0);
    assert(memcmp(&state, &before, sizeof(state)) == 0);
}

static void test_direct_202_guard_zero(void) {
    callback1_state state = {0};
    callback1_event event = {0};
    callback1_result result;

    event.message = 0x202;
    callback1_process_event(&state, &event, &result);
    assert(result.target == 0x00C1F037u);
    assert(result.common == 1);
    assert(state.records[5] == 0);
    assert(state.records[7] == 0);
}

int main(void) {
    callback1_state state = {0};
    callback1_event event = {0};
    callback1_result result;
    uint8_t serialized[CALLBACK1_STATE_SIZE];

    state.records[7] = 1;
    event.message = 0x202;
    callback1_process_event(&state, &event, &result);
    assert(result.target == 0x00C1F037u);
    assert(result.enter_stubs == 1);
    assert(result.leave_stubs == 1);
    assert(state.records[5] == 1);
    assert(state.records[7] == 0);
    callback1_state_serialize(&state, serialized);
    assert(serialized[5] == 1);
    assert(serialized[7] == 0);
    test_helper_201_qpc_disabled();
    test_helper_201_qpc_enabled();
    test_helper_record_indices();
    test_direct_record_indices();
    test_direct_record_guard_complements();
    test_common_messages();
    test_scalar_delta();
    test_zero_divisor_is_invalid_without_state_writes();
    test_guarded_zero_divisor_remains_guarded_noop();
    test_direct_202_guard_zero();
    return 0;
}
