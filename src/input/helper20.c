#include "helper20.h"

uint32_t helper20_post_message(uint32_t global,
                               helper20_post_message_fn post_message,
                               void *context)
{
    return post_message(global, HELPER20_WM_CLOSE, 0, 0, context);
}
