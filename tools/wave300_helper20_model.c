#include <stdint.h>
#include <stdio.h>

#include "wave300_helper20_cases_generated.h"

static uint32_t helper_global;
static uint32_t stub_result;
static uint32_t stub_arguments[4];
static uint32_t stub_call_count;

/* Controlled PostMessageW stub: record the actual call and return its result. */
static uint32_t post_message_w(uint32_t hWnd, uint32_t msg,
                               uint32_t wParam, uint32_t lParam)
{
    stub_arguments[0] = hWnd;
    stub_arguments[1] = msg;
    stub_arguments[2] = wParam;
    stub_arguments[3] = lParam;
    stub_call_count++;
    return stub_result;
}

/* Reconstructed 0x00bf9f20 wrapper: load the global and call PostMessageW. */
static uint32_t helper20_post_message(void)
{
    uint32_t hWnd = helper_global;
    return post_message_w(hWnd, 0x10, 0, 0);
}

int main(void)
{
    size_t index;
    for (index = 0; index < HELPER20_CASE_COUNT; ++index) {
        const helper20_case *test_case = &helper20_cases[index];
        uint32_t result;

        helper_global = test_case->global_value;
        stub_result = test_case->post_message_result;
        stub_call_count = 0;
        result = helper20_post_message();
        printf("%08lx %08lx %08lx %08lx %08lx %08lx %08lx %08lx\n",
               (unsigned long)index,
               (unsigned long)helper_global,
               (unsigned long)result,
               (unsigned long)stub_arguments[0], (unsigned long)stub_arguments[1],
               (unsigned long)stub_arguments[2], (unsigned long)stub_arguments[3],
               (unsigned long)stub_call_count);
    }
    return 0;
}
