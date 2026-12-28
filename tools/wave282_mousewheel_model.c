/* Bounded reconstruction of callback 1's WM_MOUSEWHEEL path. */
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

/*
 * The original path is entered for message 0x20a.  The high word of wParam
 * is shifted logically, then its low 16 bits are sign-extended and added to
 * the 32-bit accumulator.  Other message paths are deliberately not modeled.
 */
static uint32_t wheel_path(uint32_t message, uint32_t wparam, uint32_t *accumulator)
{
    uint32_t handled = 0;

    enter_stubs = 0;
    leave_stubs = 0;
    enter_critical_section_stub();

    if (message == 0x20au) {
        int32_t delta = (int16_t)(wparam >> 16);
        *accumulator += (uint32_t)delta;
        handled = 1;
    }

    leave_critical_section_stub();
    return handled;
}

int main(void)
{
    static const struct {
        uint32_t message;
        uint32_t wparam;
        uint32_t lparam;
        uint32_t initial;
    } cases[] = {
        {0x20au, 0x00000000u, 0x12345678u, 100u},
        {0x20au, 0x00000001u, 0xffffffffu, 100u},
        {0x20au, 0x00010000u, 0x00000000u, 100u},
        {0x20au, 0x00080000u, 0x12345678u, 100u},
        {0x20au, 0x7fff0000u, 0x00000000u, 100u},
        {0x20au, 0x80000000u, 0x12345678u, 100u},
        {0x20au, 0xffff0000u, 0xffffffffu, 100u},
        {0x20au, 0x00200000u, 0x00000000u, 0xfffffff0u},
    };
    size_t i;

    for (i = 0; i < sizeof(cases) / sizeof(cases[0]); i++) {
        uint32_t accumulator = cases[i].initial;
        uint32_t handled = wheel_path(cases[i].message, cases[i].wparam, &accumulator);
        printf("%08x %08x %08x %08x %08x %08x %08x\n",
               cases[i].message, cases[i].wparam, cases[i].lparam,
               accumulator, handled, enter_stubs, leave_stubs);
    }
    return 0;
}
