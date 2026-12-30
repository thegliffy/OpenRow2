cmake_minimum_required(VERSION 3.16)
project(openrow2_input LANGUAGES C)

add_library(openrow2_input keyboard.c input_state.c callback1.c input_dispatch.c window_consumer.c helper20.c composed_input.c keyboard_consumer.c)
target_include_directories(openrow2_input PUBLIC ${CMAKE_CURRENT_SOURCE_DIR})
set_target_properties(openrow2_input PROPERTIES
    C_STANDARD 99
    C_STANDARD_REQUIRED YES
    C_EXTENSIONS NO
)
if(CMAKE_C_COMPILER_ID STREQUAL "GNU")
    target_compile_options(openrow2_input PRIVATE -Wall -Wextra -Werror)
endif()

include(CTest)
if(BUILD_TESTING)
    add_executable(test_callback1 test_callback1.c callback1.c input_state.c)
    target_include_directories(test_callback1 PRIVATE ${CMAKE_CURRENT_SOURCE_DIR})
    set_target_properties(test_callback1 PROPERTIES
        C_STANDARD 99
        C_STANDARD_REQUIRED YES
        C_EXTENSIONS NO
    )
    if(CMAKE_C_COMPILER_ID STREQUAL "GNU")
        target_compile_options(test_callback1 PRIVATE -Wall -Wextra -Werror)
    endif()
    add_test(NAME callback1_unit COMMAND test_callback1)

    add_executable(test_input_dispatch test_input_dispatch.c input_dispatch.c keyboard.c callback1.c input_state.c)
    target_include_directories(test_input_dispatch PRIVATE ${CMAKE_CURRENT_SOURCE_DIR})
    set_target_properties(test_input_dispatch PROPERTIES
        C_STANDARD 99
        C_STANDARD_REQUIRED YES
        C_EXTENSIONS NO
    )
    if(CMAKE_C_COMPILER_ID STREQUAL "GNU")
        target_compile_options(test_input_dispatch PRIVATE -Wall -Wextra -Werror)
    endif()
    add_test(NAME input_dispatch_unit COMMAND test_input_dispatch)

    add_executable(test_window_consumer test_window_consumer.c window_consumer.c helper20.c)
    target_include_directories(test_window_consumer PRIVATE ${CMAKE_CURRENT_SOURCE_DIR})
    set_target_properties(test_window_consumer PROPERTIES
        C_STANDARD 99
        C_STANDARD_REQUIRED YES
        C_EXTENSIONS NO
    )
    if(CMAKE_C_COMPILER_ID STREQUAL "GNU")
        target_compile_options(test_window_consumer PRIVATE -Wall -Wextra -Werror)
    endif()
    add_test(NAME window_consumer_unit COMMAND test_window_consumer)

    add_executable(test_composed_input test_composed_input.c composed_input.c input_dispatch.c keyboard.c callback1.c input_state.c window_consumer.c helper20.c)
    target_include_directories(test_composed_input PRIVATE ${CMAKE_CURRENT_SOURCE_DIR})
    set_target_properties(test_composed_input PROPERTIES
        C_STANDARD 99
        C_STANDARD_REQUIRED YES
        C_EXTENSIONS NO
    )
    if(CMAKE_C_COMPILER_ID STREQUAL "GNU")
        target_compile_options(test_composed_input PRIVATE -Wall -Wextra -Werror)
    endif()
    add_test(NAME composed_input_unit COMMAND test_composed_input)

    add_executable(test_keyboard_consumer test_keyboard_consumer.c keyboard_consumer.c input_state.c)
    target_include_directories(test_keyboard_consumer PRIVATE ${CMAKE_CURRENT_SOURCE_DIR})
    set_target_properties(test_keyboard_consumer PROPERTIES
        C_STANDARD 99
        C_STANDARD_REQUIRED YES
        C_EXTENSIONS NO
    )
    if(CMAKE_C_COMPILER_ID STREQUAL "GNU")
        target_compile_options(test_keyboard_consumer PRIVATE -Wall -Wextra -Werror)
    endif()
    add_test(NAME keyboard_consumer_unit COMMAND test_keyboard_consumer)
endif()

add_executable(openrow-input-lab input_lab.c composed_input.c input_dispatch.c keyboard.c callback1.c input_state.c window_consumer.c helper20.c)
target_include_directories(openrow-input-lab PRIVATE ${CMAKE_CURRENT_SOURCE_DIR})
set_target_properties(openrow-input-lab PROPERTIES
    C_STANDARD 99
    C_STANDARD_REQUIRED YES
    C_EXTENSIONS NO
)
if(CMAKE_C_COMPILER_ID STREQUAL "GNU")
    target_compile_options(openrow-input-lab PRIVATE -Wall -Wextra -Werror)
endif()
