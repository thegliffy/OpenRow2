#ifndef OPENROW2_KEYBOARD_CONSUMER_H
#define OPENROW2_KEYBOARD_CONSUMER_H

#include "input_state.h"

#define KEYBOARD_CONSUMER_ENTRY 0x00c11710u
#define KEYBOARD_CONSUMER_MAPPER 0x00c10b80u
#define KEYBOARD_CONSUMER_DOWN_READ 0x0252a570u
#define KEYBOARD_CONSUMER_DOWN_WRITE 0x0252a574u
#define KEYBOARD_CONSUMER_UP_READ 0x0252a578u
#define KEYBOARD_CONSUMER_UP_WRITE 0x0252a57cu
#define KEYBOARD_CONSUMER_CLEAR_FLAG 0x0252a54fu
#define KEYBOARD_CONSUMER_HELD_BASE 0x02348b80u
#define KEYBOARD_CONSUMER_HELD_BYTES 0x0c00u
#define KEYBOARD_CONSUMER_MAX_MAPPER_CALLS 32u
#define KEYBOARD_CONSUMER_STATE_SIZE \
    (INPUT_STATE_SIZE + 4u + 4u + 1u + KEYBOARD_CONSUMER_HELD_BYTES)

typedef struct {
    input_state input;
    uint32_t down_read;
    uint32_t up_read;
    uint8_t clear_flag;
    uint8_t held[KEYBOARD_CONSUMER_HELD_BYTES];
} keyboard_consumer_state;

typedef uint32_t (*keyboard_consumer_mapper_fn)(uint32_t key, uint32_t flags,
                                                 void *context);

typedef struct {
    uint32_t invalid;
    uint32_t mapper_calls;
    uint32_t mapper_keys[KEYBOARD_CONSUMER_MAX_MAPPER_CALLS];
    uint32_t mapper_flags[KEYBOARD_CONSUMER_MAX_MAPPER_CALLS];
    uint32_t down_read;
    uint32_t up_read;
    uint8_t clear_flag;
} keyboard_consumer_result;

/* Bounded down-record consumer. The up read index must equal the up write
 * counter; the up-record loop is deliberately outside this implementation. */
void keyboard_consumer_process_down(keyboard_consumer_state *state,
                                    keyboard_consumer_mapper_fn mapper,
                                    void *context,
                                    keyboard_consumer_result *result);
void keyboard_consumer_state_serialize(
    const keyboard_consumer_state *state,
    uint8_t output[KEYBOARD_CONSUMER_STATE_SIZE]);

#endif
