/* Bounded reconstruction of callback 1's numeric 0x201 QPC-disabled path. */
#include <stdint.h>
#include <stdio.h>

static uint32_t enter_stubs;
static uint32_t leave_stubs;

static void enter_critical_section_stub(void)
{
    enter_stubs++;
}

static void leave_critical_section_stub(void)
{
    leave_stubs++;
}

static void state_path(uint32_t message, uint32_t wparam, uint32_t lparam,
                       uint32_t *last, uint32_t *state)
{
    (void)wparam;
    (void)lparam;

    enter_stubs = 0;
    leave_stubs = 0;
    enter_critical_section_stub();

    if (message == 0x201u) {
        uint32_t guard = (*state >> 24) & 0xffu;
        if (guard != 1u) {
            uint32_t flag_b = (*state >> 8) & 0xffu;
            uint32_t threshold = (*state >> 16) & 0xffu;
            int32_t delta = (int32_t)(0u - *last);

            if (delta < 400) {
                threshold = 1u;
            }
            *last = 0u;
            *state = 1u | (flag_b << 8) | (threshold << 16) | (1u << 24);
        }
    }

    leave_critical_section_stub();
}

int main(void)
{
    static const struct {
        uint32_t message;
        uint32_t wparam;
        uint32_t lparam;
        uint32_t initial_last;
        uint32_t initial_state;
    } cases[] = {
        {0x201u, 0x00000000u, 0x12345678u, 0u, 0x01000000u},
        {0x201u, 0x00000001u, 0xffffffffu, 100u, 0x00000000u},
        {0x201u, 0x00000000u, 0x12345678u, 0xfffffe70u, 0x00000000u},
        {0x201u, 0x00000001u, 0x12345678u, 0xfffffe6fu, 0x02000200u},
    };
    size_t i;

    for (i = 0; i < sizeof(cases) / sizeof(cases[0]); i++) {
        uint32_t last = cases[i].initial_last;
        uint32_t state = cases[i].initial_state;
        uint32_t target_seen = 0;
        uint32_t helper_seen = 0;
        uint32_t qpc_stubs = 0;
        uint32_t internal_calls = 0;

        state_path(cases[i].message, cases[i].wparam, cases[i].lparam,
                   &last, &state);
        target_seen = cases[i].message == 0x201u;
        helper_seen = target_seen;

        printf("%08x %08x %08x %08x %08x %08x %08x %08x %08x %08x %08x %08x %08x\n",
               cases[i].message, cases[i].wparam, cases[i].lparam,
               cases[i].initial_last, cases[i].initial_state,
               last, state, target_seen, helper_seen,
               enter_stubs, leave_stubs, qpc_stubs, internal_calls);
    }
    return 0;
}
