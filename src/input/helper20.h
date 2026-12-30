#ifndef OPENROW2_HELPER20_H
#define OPENROW2_HELPER20_H

#include <stdint.h>

#define HELPER20_ENTRY 0x00bf9f20u
#define HELPER20_POST_MESSAGE_IAT 0x00db828cu
#define HELPER20_GLOBAL 0x0252a410u
#define HELPER20_WM_CLOSE 0x10u

typedef uint32_t (*helper20_post_message_fn)(uint32_t hwnd, uint32_t message,
                                              uint32_t wparam, uint32_t lparam,
                                              void *context);

/* Reconstructed 0x00bf9f20 wrapper with a host-supplied PostMessageW adapter. */
uint32_t helper20_post_message(uint32_t global,
                               helper20_post_message_fn post_message,
                               void *context);

#endif
