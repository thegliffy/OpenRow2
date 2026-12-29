#!/usr/bin/env python3
"""Focused fixture-layout tests; run with glifftop's Unicorn-enabled Python."""
import unittest

from wave291_callback0_persistent_diff import (
    RECORD_BYTES,
    UNRELATED_BYTES,
    initial_state_bytes,
)


class PersistentFixtureLayoutTest(unittest.TestCase):
    def test_initial_state_honors_guard_record_patterns_and_unrelated_bytes(self):
        initial = {
            "down_counter": 0,
            "up_counter": 0,
            "record_byte": 0xA5,
            "guard": 0,
            "down_record_byte": 0x11,
            "up_record_byte": 0x22,
            "unrelated_byte": 0x5A,
            "unrelated_bytes": list(range(UNRELATED_BYTES)),
        }
        state = initial_state_bytes(initial)
        self.assertEqual(state[8], 0)
        self.assertEqual(state[9:9 + RECORD_BYTES], b"\x11" * RECORD_BYTES)
        self.assertEqual(
            state[9 + RECORD_BYTES:9 + 2 * RECORD_BYTES],
            b"\x22" * RECORD_BYTES,
        )
        self.assertEqual(state[9 + 2 * RECORD_BYTES:], bytes(range(UNRELATED_BYTES)))


if __name__ == "__main__":
    unittest.main()
