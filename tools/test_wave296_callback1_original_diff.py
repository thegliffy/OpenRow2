#!/usr/bin/env python3
"""End-to-end original-PE callback-1 test; run on glifftop."""
import unittest

import wave296_callback1_persistent_diff as harness


class OriginalCallback1Test(unittest.TestCase):
    def test_original_202_matches_reference(self):
        if not hasattr(harness, "run_original_sequence"):
            self.fail("run_original_sequence is missing")
        initial = {
            "records": [
                {"last": 0, "state": 0x01000000},
                {"last": 100, "state": 0x02000200},
                {"last": 0xFFFFFE70, "state": 0},
            ],
            "scalar": 0x12345678,
            "unrelated_byte": 0x5A,
        }
        event = {
            "message": 0x202,
            "wParam": 0x12345678,
            "lParam": 0x9ABCDEF0,
            "qpcEnabled": 0,
            "qpc": 0,
            "baseline": 0,
            "divisor": 10,
        }
        expected_result, expected_state = harness.reference_event(
            harness.initial_state_bytes(initial), event
        )
        rows = harness.run_original_sequence(initial, [event])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["state"], expected_state)
        self.assertEqual(rows[0]["target"], expected_result["target"])
        self.assertEqual(rows[0]["common"], expected_result["common"])
        self.assertEqual(rows[0]["helper_seen"], expected_result["helper_seen"])
        self.assertEqual(rows[0]["enter_stubs"], 1)
        self.assertEqual(rows[0]["leave_stubs"], 1)


if __name__ == "__main__":
    unittest.main()
