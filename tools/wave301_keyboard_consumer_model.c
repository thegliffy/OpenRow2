#include "keyboard_consumer.h"
#include "wave301_keyboard_consumer_cases_generated.h"

#include <stdint.h>
#include <stdio.h>
#include <string.h>

#define ROW_CASE 0
#define ROW_INITIAL_DOWN_READ 1
#define ROW_FINAL_DOWN_READ 2
#define ROW_DOWN_COUNTER 3
#define ROW_INITIAL_UP_READ 4
#define ROW_FINAL_UP_READ 5
#define ROW_UP_COUNTER 6
#define ROW_CLEAR_FLAG 7
#define ROW_INVALID 8
#define ROW_MAPPER_CALLS 9
#define ROW_KEYS 10
#define ROW_FLAGS (ROW_KEYS + 32)
#define ROW_NUMERIC_FIELDS (ROW_FLAGS + 32)
#define UNUSED_MAPPER_VALUE 0xFFFFFFFFu

typedef struct {
    uint32_t result;
} mapper_context;

static uint32_t mapper_stub(uint32_t key, uint32_t flags, void *context)
{
    mapper_context *mapper = (mapper_context *)context;
    (void)key;
    (void)flags;
    return mapper->result;
}

static void init_state(const wave301_case *test_case,
                       keyboard_consumer_state *state)
{
    uint32_t index;
    memset(state, 0, sizeof(*state));
    state->input.down_counter = test_case->down_counter;
    state->input.up_counter = test_case->up_counter;
    state->input.guard = 1;
    memset(state->input.down_records, (uint8_t)test_case->down_record_byte,
           sizeof(state->input.down_records));
    memset(state->input.up_records, (uint8_t)test_case->up_record_byte,
           sizeof(state->input.up_records));
    memset(state->input.unrelated, (uint8_t)test_case->unrelated_byte,
           sizeof(state->input.unrelated));
    for (index = 0; index < INPUT_RECORD_COUNT; ++index) {
        uint8_t *record = state->input.down_records + index * INPUT_RECORD_STRIDE;
        input_state_put32(record, test_case->keys[index]);
        record[4] = (uint8_t)test_case->flags[index];
        record[5] = 0x5Au;
    }
    state->down_read = test_case->down_read;
    state->up_read = test_case->up_read;
    state->clear_flag = (uint8_t)test_case->clear_flag;
    memset(state->held, (uint8_t)test_case->held_byte, sizeof(state->held));
}

int main(void)
{
    uint32_t index;
    for (index = 0; index < WAVE301_CASE_COUNT; ++index) {
        const wave301_case *test_case = &wave301_cases[index];
        keyboard_consumer_state state;
        keyboard_consumer_result result;
        mapper_context context;
        uint32_t row[ROW_NUMERIC_FIELDS];
        uint8_t state_bytes[KEYBOARD_CONSUMER_STATE_SIZE];
        uint32_t field;
        uint32_t call;

        init_state(test_case, &state);
        context.result = 0x12345678u;
        keyboard_consumer_process_down(&state, mapper_stub, &context, &result);
        if (result.invalid) {
            fprintf(stderr, "unexpected invalid bounded case\n");
            return 2;
        }
        memset(row, 0, sizeof(row));
        row[ROW_CASE] = index;
        row[ROW_INITIAL_DOWN_READ] = test_case->down_read;
        row[ROW_FINAL_DOWN_READ] = result.down_read;
        row[ROW_DOWN_COUNTER] = state.input.down_counter;
        row[ROW_INITIAL_UP_READ] = test_case->up_read;
        row[ROW_FINAL_UP_READ] = result.up_read;
        row[ROW_UP_COUNTER] = state.input.up_counter;
        row[ROW_CLEAR_FLAG] = result.clear_flag;
        row[ROW_INVALID] = result.invalid;
        row[ROW_MAPPER_CALLS] = result.mapper_calls;
        for (call = 0; call < KEYBOARD_CONSUMER_MAX_MAPPER_CALLS; ++call) {
            row[ROW_KEYS + call] = call < result.mapper_calls ?
                result.mapper_keys[call] : UNUSED_MAPPER_VALUE;
            row[ROW_FLAGS + call] = call < result.mapper_calls ?
                result.mapper_flags[call] : UNUSED_MAPPER_VALUE;
        }
        for (field = 0; field < ROW_NUMERIC_FIELDS; ++field) {
            printf("%08lx ", (unsigned long)row[field]);
        }
        keyboard_consumer_state_serialize(&state, state_bytes);
        for (field = 0; field < sizeof(state_bytes); ++field) {
            printf("%02x", (unsigned int)state_bytes[field]);
        }
        putchar('\n');
    }
    return 0;
}
