#!/usr/bin/env python3
"""Focused callback-1 fixture and state-transition tests."""
import struct
import unittest

from wave296_callback1_persistent_diff import (
    CALLBACK1_STATE_SIZE,
    RECORD_BYTES,
    UNRELATED_BYTES,
    initial_state_bytes,
    reference_event,
)


class Callback1PersistentTest(unittest.TestCase):
    def initial(self):
        return {
            "records": [
                {"last": 0, "state": 0x01000000},
                {"last": 100, "state": 0x02000200},
                {"last": 0xFFFFFE70, "state": 0},
            ],
            "scalar": 0x12345678,
            "unrelated_byte": 0x5A,
        }

    def event(self, message, **overrides):
        event = {
            "message": message,
            "wParam": 0x12345678,
            "lParam": 0x9ABCDEF0,
            "qpcEnabled": 0,
            "qpc": 0,
            "baseline": 0,
            "divisor": 10,
        }
        event.update(overrides)
        return event

    def test_initial_state_layout(self):
        state = initial_state_bytes(self.initial())
        self.assertEqual(len(state), CALLBACK1_STATE_SIZE)
        self.assertEqual(RECORD_BYTES, 24)
        self.assertEqual(UNRELATED_BYTES, 16)
        self.assertEqual(
            state[:8],
            struct.pack("<II", 0, 0x01000000),
        )
        self.assertEqual(state[24:28], struct.pack("<I", 0x12345678))
        self.assertEqual(state[28:], b"\x5a" * UNRELATED_BYTES)

    def test_direct_202_updates_record_zero(self):
        state = bytearray(initial_state_bytes(self.initial()))
        result, state = reference_event(state, self.event(0x202))
        self.assertEqual(result["target"], 0x00C1F037)
        self.assertEqual(result["common"], 0)
        self.assertEqual(result["helper_seen"], 0)
        self.assertEqual(result["enter_stubs"], 1)
        self.assertEqual(result["leave_stubs"], 1)
        self.assertEqual(state[5], 1)
        self.assertEqual(state[7], 0)
        self.assertEqual(state[24:28], struct.pack("<I", 0x12345678))

    def test_helper_201_qpc_disabled_updates_record_zero(self):
        initial = self.initial()
        initial["records"][0] = {"last": 100, "state": 0}
        state = bytearray(initial_state_bytes(initial))
        result, state = reference_event(state, self.event(0x201, qpcEnabled=0))
        self.assertEqual(result["target"], 0x00C1F01B)
        self.assertEqual(result["common"], 0)
        self.assertEqual(result["helper_seen"], 1)
        self.assertEqual(result["helper_index"], 0)
        self.assertEqual(result["enter_stubs"], 1)
        self.assertEqual(result["leave_stubs"], 1)
        self.assertEqual(result["qpc_stubs"], 0)
        self.assertEqual(result["internal_calls"], 0)
        self.assertEqual(state[0:4], struct.pack("<I", 0))
        self.assertEqual(state[4], 1)
        self.assertEqual(state[6], 1)
        self.assertEqual(state[7], 1)

    def test_helper_201_qpc_enabled_uses_two_controlled_calls(self):
        initial = self.initial()
        initial["records"][0] = {"last": 100, "state": 0}
        state = bytearray(initial_state_bytes(initial))
        result, state = reference_event(
            state,
            self.event(0x201, qpcEnabled=1, qpc=1000, baseline=0, divisor=10),
        )
        self.assertEqual(result["target"], 0x00C1F01B)
        self.assertEqual(result["helper_seen"], 1)
        self.assertEqual(result["helper_index"], 0)
        self.assertEqual(result["qpc_stubs"], 2)
        self.assertEqual(result["internal_calls"], 2)
        self.assertEqual(state[0:4], struct.pack("<I", 100))
        self.assertEqual(state[4], 1)
        self.assertEqual(state[6], 1)
        self.assertEqual(state[7], 1)

    def test_helper_204_guard_one_is_a_noop(self):
        initial = self.initial()
        initial["records"][2] = {"last": 0, "state": 0x01000000}
        state = bytearray(initial_state_bytes(initial))
        before = bytes(state)
        result, state = reference_event(state, self.event(0x204, qpcEnabled=0))
        self.assertEqual(result["target"], 0x00C1F062)
        self.assertEqual(result["helper_seen"], 1)
        self.assertEqual(result["helper_index"], 2)
        self.assertEqual(result["qpc_stubs"], 0)
        self.assertEqual(result["internal_calls"], 0)
        self.assertEqual(state, before)

    def test_helper_207_uses_record_one_and_preserves_threshold(self):
        initial = self.initial()
        initial["records"][1] = {"last": 0xFFFFFE6F, "state": 0x02000200}
        state = bytearray(initial_state_bytes(initial))
        result, state = reference_event(state, self.event(0x207, qpcEnabled=0))
        self.assertEqual(result["target"], 0x00C1F0A8)
        self.assertEqual(result["helper_seen"], 1)
        self.assertEqual(result["helper_index"], 1)
        self.assertEqual(result["qpc_stubs"], 0)
        self.assertEqual(result["internal_calls"], 0)
        self.assertEqual(state[8:12], struct.pack("<I", 0))
        self.assertEqual(state[12], 1)
        self.assertEqual(state[14], 0)
        self.assertEqual(state[15], 1)

    def test_direct_205_guard_zero_takes_common_leave(self):
        state = bytearray(initial_state_bytes(self.initial()))
        before = bytes(state)
        result, state = reference_event(state, self.event(0x205))
        self.assertEqual(result["target"], 0x00C1F081)
        self.assertEqual(result["common"], 1)
        self.assertEqual(result["enter_stubs"], 1)
        self.assertEqual(result["leave_stubs"], 1)
        self.assertEqual(state, before)

    def test_direct_208_updates_record_one(self):
        initial = self.initial()
        initial["records"][1] = {"last": 100, "state": 0x02000200}
        state = bytearray(initial_state_bytes(initial))
        result, state = reference_event(state, self.event(0x208))
        self.assertEqual(result["target"], 0x00C1F0C7)
        self.assertEqual(result["common"], 0)
        self.assertEqual(result["enter_stubs"], 1)
        self.assertEqual(result["leave_stubs"], 1)
        self.assertEqual(state[8:12], struct.pack("<I", 100))
        self.assertEqual(state[13], 1)
        self.assertEqual(state[15], 0)

    def test_noop_entries_take_common_leave_without_state_changes(self):
        for message in (0x203, 0x206, 0x209):
            with self.subTest(message=message):
                state = bytearray(initial_state_bytes(self.initial()))
                before = bytes(state)
                result, state = reference_event(state, self.event(message))
                self.assertEqual(result["target"], 0x00C1F0FD)
                self.assertEqual(result["common"], 1)
                self.assertEqual(result["enter_stubs"], 1)
                self.assertEqual(result["leave_stubs"], 1)
                self.assertEqual(state, before)

    def test_zero_divisor_is_invalid_without_state_writes(self):
        initial = self.initial()
        initial["records"][0] = {"last": 100, "state": 0}
        state = bytearray(initial_state_bytes(initial))
        before = bytes(state)
        event = self.event(0x201, qpcEnabled=1, qpc=1000, baseline=0, divisor=0)
        result, state = reference_event(state, event)
        self.assertEqual(result.get("invalid", 0), 1)
        self.assertEqual(result["qpc_stubs"], 0)
        self.assertEqual(result["internal_calls"], 0)
        self.assertEqual(result["enter_stubs"], 0)
        self.assertEqual(result["leave_stubs"], 0)
        self.assertEqual(bytes(state), before)

    def test_guarded_zero_divisor_remains_guarded_noop(self):
        state = bytearray(initial_state_bytes(self.initial()))
        before = bytes(state)
        event = self.event(0x201, qpcEnabled=1, qpc=1000, baseline=0, divisor=0)
        result, state = reference_event(state, event)
        self.assertEqual(result.get("invalid", 0), 0)
        self.assertEqual(result["enter_stubs"], 1)
        self.assertEqual(result["leave_stubs"], 1)
        self.assertEqual(result["qpc_stubs"], 0)
        self.assertEqual(result["internal_calls"], 0)
        self.assertEqual(bytes(state), before)

    def test_20a_adds_signed_high_word_delta(self):
        for wparam, expected in ((0x00010000, 0x12345679), (0xFFFF0000, 0x12345677)):
            with self.subTest(wparam=wparam):
                state = bytearray(initial_state_bytes(self.initial()))
                result, state = reference_event(state, self.event(0x20A, wParam=wparam))
                self.assertEqual(result["target"], 0x00C1F0EE)
                self.assertEqual(result["common"], 1)
                self.assertEqual(result["enter_stubs"], 1)
                self.assertEqual(result["leave_stubs"], 1)
                self.assertEqual(state[24:28], struct.pack("<I", expected))
                self.assertEqual(state[28:], b"\x5a" * UNRELATED_BYTES)

    def test_out_of_range_messages_take_default_common_leave(self):
        for message in (0x200, 0x20B):
            with self.subTest(message=message):
                state = bytearray(initial_state_bytes(self.initial()))
                before = bytes(state)
                result, state = reference_event(state, self.event(message))
                self.assertEqual(result["target"], 0x00C1F0FD)
                self.assertEqual(result["common"], 1)
                self.assertEqual(result["enter_stubs"], 1)
                self.assertEqual(result["leave_stubs"], 1)
                self.assertEqual(state, before)


if __name__ == "__main__":
    unittest.main()
