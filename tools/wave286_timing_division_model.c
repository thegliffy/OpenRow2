#include <stdint.h>
#include <stdio.h>

static uint64_t magnitude(int64_t value, int *negative) {
    if (value < 0) {
        *negative = 1;
        return (uint64_t)(-(value + 1)) + UINT64_C(1);
    }
    return (uint64_t)value;
}

static uint64_t timing_divide(int64_t numerator, int64_t divisor) {
    int numerator_negative = 0;
    int divisor_negative = 0;
    uint64_t numerator_magnitude = magnitude(numerator, &numerator_negative);
    uint64_t divisor_magnitude = magnitude(divisor, &divisor_negative);
    uint64_t quotient = numerator_magnitude / divisor_magnitude;

    if (numerator_negative != divisor_negative) {
        quotient = UINT64_C(0) - quotient;
    }
    return quotient;
}

int main(void) {
    static const int64_t cases[][2] = {
        {INT64_C(1000), INT64_C(10)},
        {-INT64_C(1000), INT64_C(10)},
        {INT64_C(1000), -INT64_C(10)},
        {-INT64_C(1000), -INT64_C(10)},
        {INT64_C(4294967296), INT64_C(16)},
        {INT64_C(4294967296), INT64_C(4294967296)},
    };
    const size_t count = sizeof(cases) / sizeof(cases[0]);
    size_t i;

    for (i = 0; i < count; ++i) {
        uint64_t numerator = (uint64_t)cases[i][0];
        uint64_t divisor = (uint64_t)cases[i][1];
        uint64_t quotient = timing_divide(cases[i][0], cases[i][1]);
        printf("%08x %08x %08x %08x %08x %08x\n",
               (unsigned int)(numerator & UINT64_C(0xffffffff)),
               (unsigned int)(numerator >> 32),
               (unsigned int)(divisor & UINT64_C(0xffffffff)),
               (unsigned int)(divisor >> 32),
               (unsigned int)(quotient & UINT64_C(0xffffffff)),
               (unsigned int)(quotient >> 32));
    }
    return 0;
}
