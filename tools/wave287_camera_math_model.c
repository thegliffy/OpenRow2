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
    /* Volatile float stores force the same float32 rounding points as the
       original PE under Unicorn's observed x87 emulation. */
    volatile float quotient = (float)((long double)stub / 1000.0L);
    volatile float x = quotient + field18;
    volatile float diff = x - camera40;
    volatile float ratio;
    volatile float factor;

    if (camera3c < 0.0f) {
        factor = camera38;
    } else if (diff < 0.0f) {
        ratio = 0.0f / camera3c;
        factor = ratio * camera38;
    } else if (camera3c < diff) {
        factor = camera38;
    } else {
        ratio = diff / camera3c;
        factor = ratio * camera38;
    }
    *x_out = x;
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
        {INT32_C(999), -1.0f, 1.0f, 2.0f, 3.0f},
        {INT32_C(1001), -1.0f, 1.0f, 2.0f, 3.0f},
        {INT32_C(500), 0.0f, 1.0f, -2.0f, 3.0f},
        {INT32_C(1000), 0.0f, 1.0f, -2.0f, 3.0f},
        {INT32_C(1500), 2.0f, 1.0f, -2.0f, 3.0f},
        {INT32_C(500), 0.0f, 1.0f, 2.0f, -3.0f},
        {INT32_C(16777217), 0.0f, 1.0f, 2.0f, 3.0f},
        {INT32_C(2147483647), 0.0f, 1.0f, 2.0f, 3.0f},
        {INT32_C(-2147483648), 0.0f, 1.0f, 2.0f, 3.0f},
        {INT32_C(240489151), -3.728137731552124f, -7.622714996337891f, -4.229030132293701f, 1.2926687002182007f},
        {INT32_C(-1714568267), 0.8999351263046265f, 2.465247631072998f, 7.298195838928223f, -8.054340362548828f},
        {INT32_C(1000), 0.0f, 1.0f, 2.0f, -3.0f},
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
