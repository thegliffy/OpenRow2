#include "keyboard_consumer.h"

#include <assert.h>
#include <string.h>

typedef struct {
    uint32_t calls;
    uint32_t keys[KEYBOARD_CONSUMER_MAX_MAPPER_CALLS];
    uint32_t flags[KEYBOARD_CONSUMER_MAX_MAPPER_CALLS];
} mapper_log;

static uint32_t mapper_stub(uint32_t key, uint32_t flags, void *context)
{
    mapper_log *log = (mapper_log *)context;
    assert(log->calls < KEYBOARD_CONSUMER_MAX_MAPPER_CALLS);
    log->keys[log->calls] = key;
    log->flags[log->calls] = flags;
    log->calls++;
    return 0;
}

static void init_state(keyboard_consumer_state *state)
{
    memset(state, 0, sizeof(*state));
    state->input.guard = 1;
    state->down_read = 0;
    state->up_read = 0;
    state->input.down_counter = 0;
    state->input.up_counter = 0;
    state->clear_flag = 0xA5u;
    memset(state->held, 0xA5, sizeof(state->held));
    memset(state->input.down_records, 0x5Au, sizeof(state->input.down_records));
    memset(state->input.up_records, 0x5Au, sizeof(state->input.up_records));
    memset(state->input.unrelated, 0x3Cu, sizeof(state->input.unrelated));
}

static void put_record(keyboard_consumer_state *state, uint32_t index,
                       uint32_t key, uint32_t flags)
{
    uint8_t *record = state->input.down_records + index * INPUT_RECORD_STRIDE;
    input_state_put32(record, key);
    record[4] = (uint8_t)flags;
    record[5] = 0x5Au;
}

static void assert_held_cleared(const keyboard_consumer_state *state)
{
    size_t offset;
    for (offset = 2u; offset < KEYBOARD_CONSUMER_HELD_BYTES;
         offset += 12u) {
        assert(state->held[offset - 1u] == 0);
        assert(state->held[offset] == 0);
    }
}

static void test_three_down_records_call_mapper_and_advance(void) {
    keyboard_consumer_state state;
    keyboard_consumer_result result;
    mapper_log log;
    uint32_t index;

    init_state(&state);
    state.input.down_counter = 3;
    for (index = 0; index < 3; ++index) {
        put_record(&state, index, 0x11u + index * 0x11u, 1);
    }
    memset(&log, 0, sizeof(log));
    keyboard_consumer_process_down(&state, mapper_stub, &log, &result);
    assert(result.invalid == 0);
    assert(result.mapper_calls == 3);
    assert(log.calls == 3);
    assert(result.down_read == 3);
    assert(state.down_read == 3);
    assert(state.clear_flag == 0);
    assert_held_cleared(&state);
    for (index = 0; index < 3; ++index) {
        assert(result.mapper_keys[index] == 0x11u + index * 0x11u);
        assert(result.mapper_flags[index] == 1);
        assert(log.keys[index] == result.mapper_keys[index]);
        assert(log.flags[index] == result.mapper_flags[index]);
    }
}

static void test_wraparound_consumes_record_31(void) {
    keyboard_consumer_state state;
    keyboard_consumer_result result;
    mapper_log log;

    init_state(&state);
    state.down_read = 31;
    state.input.down_counter = 0;
    put_record(&state, 31, 0x44u, 1);
    memset(&log, 0, sizeof(log));
    keyboard_consumer_process_down(&state, mapper_stub, &log, &result);
    assert(result.invalid == 0);
    assert(result.mapper_calls == 1);
    assert(result.mapper_keys[0] == 0x44u);
    assert(result.down_read == 0);
    assert(state.down_read == 0);
}

static void test_equal_read_and_write_skips_down_loop(void) {
    keyboard_consumer_state state;
    keyboard_consumer_result result;
    mapper_log log;

    init_state(&state);
    state.down_read = 4;
    state.input.down_counter = 4;
    memset(&log, 0, sizeof(log));
    keyboard_consumer_process_down(&state, mapper_stub, &log, &result);
    assert(result.invalid == 0);
    assert(result.mapper_calls == 0);
    assert(result.down_read == 4);
    assert(state.down_read == 4);
    assert(state.clear_flag == 0);
    assert_held_cleared(&state);
}

static void test_up_loop_boundary_is_explicit(void) {
    keyboard_consumer_state state;
    keyboard_consumer_result result;
    mapper_log log;

    init_state(&state);
    state.down_read = 0;
    state.input.down_counter = 1;
    state.up_read = 1;
    state.input.up_counter = 0;
    put_record(&state, 0, 0x11u, 1);
    memset(&log, 0, sizeof(log));
    keyboard_consumer_process_down(&state, mapper_stub, &log, &result);
    assert(result.invalid == 1);
    assert(result.mapper_calls == 0);
    assert(log.calls == 0);
}

static void test_long_sequence_replay_and_preservation(void) {
    keyboard_consumer_state first;
    keyboard_consumer_state second;
    keyboard_consumer_result first_result;
    keyboard_consumer_result second_result;
    mapper_log first_log;
    mapper_log second_log;
    uint8_t first_bytes[KEYBOARD_CONSUMER_STATE_SIZE];
    uint8_t second_bytes[KEYBOARD_CONSUMER_STATE_SIZE];
    uint8_t up_records[INPUT_RECORD_BYTES];
    uint8_t unrelated[INPUT_UNRELATED_BYTES];
    uint32_t step;

    init_state(&first);
    init_state(&second);
    for (step = 0; step < 4096u; ++step) {
        uint32_t batch = (step % 7u) + 1u;
        uint32_t read = first.down_read;
        uint32_t write = (read + batch) % INPUT_RECORD_COUNT;
        uint32_t offset;

        first.input.down_counter = write;
        second.input.down_counter = write;
        memcpy(up_records, first.input.up_records, sizeof(up_records));
        memcpy(unrelated, first.input.unrelated, sizeof(unrelated));
        for (offset = 0; offset < batch; ++offset) {
            uint32_t index = (read + offset) % INPUT_RECORD_COUNT;
            uint32_t key = 0x11u + ((step + offset) & 0xFFu);
            put_record(&first, index, key, offset & 1u);
            put_record(&second, index, key, offset & 1u);
        }
        memset(&first_log, 0, sizeof(first_log));
        memset(&second_log, 0, sizeof(second_log));
        keyboard_consumer_process_down(&first, mapper_stub, &first_log, &first_result);
        keyboard_consumer_process_down(&second, mapper_stub, &second_log, &second_result);
        assert(first_result.invalid == 0);
        assert(first_result.mapper_calls == batch);
        assert(first_log.calls == batch);
        assert(first_result.down_read == write);
        assert(first.down_read == write);
        assert(memcmp(&first, &second, sizeof(first)) == 0);
        assert(memcmp(&first_result, &second_result, sizeof(first_result)) == 0);
        assert(memcmp(first.input.up_records, up_records, sizeof(up_records)) == 0);
        assert(memcmp(first.input.unrelated, unrelated, sizeof(unrelated)) == 0);
        keyboard_consumer_state_serialize(&first, first_bytes);
        keyboard_consumer_state_serialize(&second, second_bytes);
        assert(memcmp(first_bytes, second_bytes, sizeof(first_bytes)) == 0);
    }
}

int main(void) {
    test_three_down_records_call_mapper_and_advance();
    test_wraparound_consumes_record_31();
    test_equal_read_and_write_skips_down_loop();
    test_up_loop_boundary_is_explicit();
    test_long_sequence_replay_and_preservation();
    return 0;
}
