/* Bounded reconstruction of callback 1's numeric 0x201 QPC-enabled path. */
#include <stdint.h>
#include <stdio.h>

static uint32_t enter_stubs;
static uint32_t leave_stubs;
static uint32_t qpc_stubs;
static uint32_t internal_calls;

static void enter_critical_section_stub(void)
{
    enter_stubs++;
}

static void leave_critical_section_stub(void)
{
    leave_stubs++;
}

static uint64_t magnitude(uint64_t value, int *negative)
{
    *negative = (value >> 63) != 0;
    if (*negative) {
        return UINT64_C(0) - value;
    }
    return value;
}

static int64_t controlled_division(int64_t qpc, int64_t baseline, int64_t divisor)
{
    uint64_t numerator = (uint64_t)qpc - (uint64_t)baseline;
    uint64_t divisor_u = (uint64_t)divisor;
    int numerator_negative = 0;
    int divisor_negative = 0;
    uint64_t numerator_magnitude = magnitude(numerator, &numerator_negative);
    uint64_t divisor_magnitude = magnitude(divisor_u, &divisor_negative);
    uint64_t quotient = numerator_magnitude / divisor_magnitude;

    qpc_stubs++;
    internal_calls++;
    if (numerator_negative != divisor_negative) {
        quotient = UINT64_C(0) - quotient;
    }
    return (int64_t)quotient;
}

static void state_path(uint32_t message, uint32_t wparam, uint32_t lparam,
                       uint32_t initial_last,
                       int64_t qpc, int64_t baseline, int64_t divisor,
                       uint32_t *last, uint32_t *state,
                       uint32_t *target_seen, uint32_t *helper_seen)
{
    (void)wparam;
    (void)lparam;

    enter_stubs = 0;
    leave_stubs = 0;
    qpc_stubs = 0;
    internal_calls = 0;
    enter_critical_section_stub();

    if (message == 0x201u) {
        *target_seen = 1u;
        *helper_seen = 1u;
        uint32_t guard = (*state >> 24) & 0xffu;
        if (guard != 1u) {
            uint32_t flag_b = (*state >> 8) & 0xffu;
            uint32_t threshold = (*state >> 16) & 0xffu;
            int64_t first = controlled_division(qpc, baseline, divisor);
            uint32_t first_low = (uint32_t)first;
            uint32_t delta_u = first_low - initial_last;
            int32_t delta = (int32_t)delta_u;
            int64_t second;

            if (delta < 400) {
                threshold = 1u;
            }
            second = controlled_division(qpc, baseline, divisor);
            *last = (uint32_t)second;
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
        int64_t qpc;
        int64_t baseline;
        int64_t divisor;
    } cases[] = {
        {0x201u, 0x00000000u, 0x12345678u, 0u, 0x01000000u,
         INT64_C(1000), INT64_C(0), INT64_C(10)},
        {0x201u, 0x00000001u, 0x12345678u, 100u, 0x00000000u,
         INT64_C(1000), INT64_C(0), INT64_C(10)},
        {0x201u, 0x00000000u, 0x12345678u, 100u, 0x00000000u,
         INT64_C(5000), INT64_C(0), INT64_C(10)},
        {0x201u, 0x00000000u, 0x12345678u, 101u, 0x00000000u,
         INT64_C(5000), INT64_C(0), INT64_C(10)},
        {0x201u, 0x00000000u, 0x12345678u, 0u, 0x00000000u,
         INT64_C(500), INT64_C(1000), INT64_C(10)},
        {0x201u, 0x00000000u, 0x12345678u, 100u, 0x00000000u,
         INT64_C(1000), INT64_C(0), -INT64_C(10)},
        {0x201u, 0x00000000u, 0x12345678u, 0u, 0x00000000u,
         INT64_C(4294967296), INT64_C(0), INT64_C(16)},
        {0x201u, 0x00000000u, 0x12345678u, 0u, 0x00000000u,
         INT64_C(4294967296), INT64_C(0), INT64_C(4294967296)},
        {0x201u, 0x00000000u, 0x12345678u, (uint32_t)-400, 0x02000200u,
         INT64_C(1000), INT64_C(0), INT64_C(10)},
        {0x201u, 0x00000000u, 0x12345678u, 100u, 0x02030200u,
         INT64_C(5000), INT64_C(0), INT64_C(10)},
        {0x201u, 0x00000000u, 0x12345678u, (uint32_t)-1, 0x01000000u,
         INT64_C(1000), INT64_C(0), INT64_C(10)},
        {0x201u, 0x00000000u, 0x12345678u, 0u, 0x00000000u,
         INT64_MAX, -INT64_C(2), INT64_MAX},
    };
    size_t i;

    for (i = 0; i < sizeof(cases) / sizeof(cases[0]); i++) {
        uint32_t last = cases[i].initial_last;
        uint32_t state = cases[i].initial_state;
        uint32_t target_seen = 0;
        uint32_t helper_seen = 0;
        uint64_t qpc_u = (uint64_t)cases[i].qpc;
        uint64_t baseline_u = (uint64_t)cases[i].baseline;
        uint64_t divisor_u = (uint64_t)cases[i].divisor;

        state_path(cases[i].message, cases[i].wparam, cases[i].lparam,
                   cases[i].initial_last,
                   cases[i].qpc, cases[i].baseline, cases[i].divisor,
                   &last, &state, &target_seen, &helper_seen);

        printf("%08x %08x %08x %08x %08x %08x %08x %08x %08x %08x %08x %08x %08x %08x %08x %08x %08x %08x %08x\n",
               cases[i].message, cases[i].wparam, cases[i].lparam,
               cases[i].initial_last, cases[i].initial_state,
               (unsigned int)(qpc_u & UINT64_C(0xffffffff)),
               (unsigned int)(qpc_u >> 32),
               (unsigned int)(baseline_u & UINT64_C(0xffffffff)),
               (unsigned int)(baseline_u >> 32),
               (unsigned int)(divisor_u & UINT64_C(0xffffffff)),
               (unsigned int)(divisor_u >> 32),
               last, state, target_seen, helper_seen,
               enter_stubs, leave_stubs, qpc_stubs, internal_calls);
    }
    return 0;
}
