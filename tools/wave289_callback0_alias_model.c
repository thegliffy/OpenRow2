/* Bounded reconstruction of callback 0 numeric 0x104/0x105 aliases. */
#include <stdint.h>
#include <stdio.h>

static uint32_t api_calls;
static uint32_t helper_calls;

static int16_t get_async_key_state_stub(uint32_t negative)
{
    api_calls++;
    return negative ? (int16_t)0x8000 : (int16_t)0;
}

static uint32_t record_key(uint32_t key, uint32_t *counter)
{
    uint32_t record = key & 0xffu;
    helper_calls++;
    if (*counter == 31u) {
        *counter = 0;
    } else {
        (*counter)++;
    }
    return record;
}

static uint32_t state_path(uint32_t message, uint32_t wparam, uint32_t lparam,
                           uint32_t initial, uint32_t negative,
                           uint32_t *counter, uint32_t *record,
                           uint32_t *record_byte)
{
    uint32_t key = (lparam >> 16) & 0xffu;
    uint32_t target = 0;
    (void)wparam;

    api_calls = 0;
    helper_calls = 0;
    *counter = initial;
    *record = 0;
    *record_byte = 0;

    if ((lparam >> 16) & 0x100u) {
        key += 0x80u;
    }

    if (message == 0x100u || message == 0x104u) {
        target = 0x00c10d0du;
        if (key == 0x1du) {
            int16_t ax = get_async_key_state_stub(negative);
            if (ax < 0) {
                return target;
            }
        }
        *record = record_key(key, counter);
        *record_byte = 1;
    } else if (message == 0x101u || message == 0x105u) {
        target = 0x00c10d2fu;
        if (*counter == 31u) {
            *counter = 0;
        } else {
            (*counter)++;
        }
        *record = key & 0xffu;
        *record_byte = 1;
    }
    return target;
}

int main(void)
{
    static const struct {
        uint32_t message;
        uint32_t wparam;
        uint32_t lparam;
        uint32_t initial;
        uint32_t negative;
    } cases[] = {
        {0x104u, 0x12345678u, 0x001d0000u, 0u, 0u},
        {0x105u, 0x00000000u, 0x001d0000u, 0u, 0u},
        {0x104u, 0x12345678u, 0x001d0000u, 0u, 1u},
        {0x104u, 0x00000000u, 0x00010000u, 0u, 0u},
        {0x104u, 0x00000000u, 0x011d0000u, 0u, 0u},
        {0x104u, 0x00000000u, 0x001d1234u, 31u, 0u},
        {0x104u, 0x00000000u, 0x00010000u, 31u, 0u},
        {0x104u, 0x00000000u, 0x01ff0000u, 0u, 0u},
        {0x104u, 0x00000000u, 0x00000000u, 0u, 0u},
        {0x105u, 0x00000000u, 0x001d0000u, 31u, 1u},
        {0x105u, 0x00000000u, 0x011d0000u, 31u, 1u},
        {0x105u, 0x00000000u, 0x001d0000u, 0u, 1u},
    };
    size_t i;

    for (i = 0; i < sizeof(cases) / sizeof(cases[0]); i++) {
        uint32_t counter;
        uint32_t record;
        uint32_t record_byte;
        uint32_t target = state_path(
            cases[i].message, cases[i].wparam, cases[i].lparam,
            cases[i].initial, cases[i].negative, &counter, &record,
            &record_byte);
        printf("%08x %08x %08x %08x %08x %08x %08x %08x %08x %08x %08x %08x\n",
               cases[i].message, cases[i].wparam, cases[i].lparam,
               cases[i].initial, cases[i].negative,
               ((cases[i].lparam >> 16) & 0xffu) +
                   (((cases[i].lparam >> 16) & 0x100u) ? 0x80u : 0u),
               api_calls, helper_calls, counter, record, record_byte, target);
    }
    return 0;
}
