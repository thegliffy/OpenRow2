#include <stdint.h>
#include <stdio.h>

typedef struct {
    int32_t stub;
    float field18;
    float camera40;
    float camera3c;
    float camera38;
} CameraCase;

typedef union {
    float f;
    uint32_t u;
} FloatBits;

static uint32_t float_bits(float value) {
    FloatBits bits;
    bits.f = value;
    return bits.u;
}

static float camera_factor(
    int32_t stub,
    float field18,
    float camera40,
    float camera3c,
    float camera38,
    float *x_out
) {
    long double x = (long double)stub / 1000.0L + (long double)field18;
    float rounded_x = (float)x;
    long double diff = (long double)rounded_x - (long double)camera40;
    long double ratio = diff / (long double)camera3c;
    float factor;

    if (ratio < 0.0L) {
        ratio = 0.0L;
    } else if (ratio > 1.0L) {
        ratio = 1.0L;
    }
    factor = (float)(ratio * (long double)camera38);
    *x_out = rounded_x;
    return factor;
}

int main(void) {
    static const CameraCase cases[] = {
        {INT32_C(1500), 2.0f, 1.0f, 2.0f, 3.0f},
        {INT32_C(1500), 2.0f, 1.0f, 4.0f, 5.0f},
        {INT32_C(1000), 0.0f, 1.0f, 2.0f, 3.0f},
        {INT32_C(500), 0.0f, 1.0f, 2.0f, 3.0f},
        {INT32_C(1001), 0.0f, 1.0f, 2.0f, 5.0f},
        {INT32_C(999), 0.0f, 1.0f, 2.0f, 5.0f},
        {INT32_C(1500), 2.0f, 1.0f, 1.0f, 3.0f},
        {INT32_C(1500), 2.0f, 1.0f, 2.0f, -3.0f},
        {INT32_C(-1500), 2.0f, 1.0f, 2.0f, 3.0f},
        {INT32_C(2000), 0.0f, 1.0f, 1.0f, 4.0f},
    };
    const size_t count = sizeof(cases) / sizeof(cases[0]);
    size_t i;

    for (i = 0; i < count; ++i) {
        float x = 0.0f;
        float factor = camera_factor(
            cases[i].stub,
            cases[i].field18,
            cases[i].camera40,
            cases[i].camera3c,
            cases[i].camera38,
            &x
        );
        printf("%08x %08x %08x %08x %08x %08x %08x %08x\n",
               (uint32_t)cases[i].stub,
               float_bits(cases[i].field18),
               float_bits(cases[i].camera40),
               float_bits(cases[i].camera3c),
               float_bits(cases[i].camera38),
               float_bits(x),
               float_bits(factor),
               float_bits(x));
    }
    return 0;
}
