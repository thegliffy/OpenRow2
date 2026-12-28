/* Bounded reconstruction of callback 1's numeric 0x202 state path. */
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

static uint32_t state_path(uint32_t message, uint32_t wparam, uint32_t lparam,
                           uint32_t *guard, uint32_t *flag)
{
    uint32_t handled = 0;
    (void)wparam;
    (void)lparam;

    enter_stubs = 0;
    leave_stubs = 0;
    enter_critical_section_stub();

    if (message == 0x202u) {
        handled = 1;
        if (*guard != 0u) {
            *flag = 1u;
            *guard = 0u;
        }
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
        uint32_t initial_guard;
        uint32_t initial_flag;
    } cases[] = {
        {0x202u, 0x12345678u, 0x9abcdef0u, 0u, 0u},
        {0x202u, 0x00000001u, 0xffffffffu, 0u, 1u},
        {0x202u, 0x80000000u, 0x00000000u, 1u, 0u},
        {0x202u, 0xffffffffu, 0x12345678u, 1u, 1u},
    };
    size_t i;

    for (i = 0; i < sizeof(cases) / sizeof(cases[0]); i++) {
        uint32_t guard = cases[i].initial_guard;
        uint32_t flag = cases[i].initial_flag;
        uint32_t handled = state_path(cases[i].message, cases[i].wparam,
                                      cases[i].lparam, &guard, &flag);
        printf("%08x %08x %08x %08x %08x %08x %08x %08x %08x %08x\n",
               cases[i].message, cases[i].wparam, cases[i].lparam,
               cases[i].initial_guard, cases[i].initial_flag,
               guard, flag, handled, enter_stubs, leave_stubs);
    }
    return 0;
}
