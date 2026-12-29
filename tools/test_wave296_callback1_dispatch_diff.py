import json
import sys
import unittest
from pathlib import Path
from unittest import mock

import wave296_callback1_dispatch_diff as dispatch
from wave296_callback1_dispatch_diff import compare_row


class ComposedDispatchTest(unittest.TestCase):
    def test_matching_composed_row(self):
        original = {
            "order": ["keyboard", "mouse"],
            "keyboard_target": 0x00C10D0D,
            "keyboard_helper_calls": 1,
            "keyboard_api_calls": 1,
            "mouse_target": 0x00C1F0FD,
            "mouse_common": 1,
            "mouse_helper_seen": 0,
            "mouse_helper_index": 0,
            "mouse_enter_stubs": 1,
            "mouse_leave_stubs": 1,
            "mouse_qpc_stubs": 0,
            "mouse_internal_calls": 0,
            "keyboard_state_hex": "01",
            "mouse_state_hex": "02",
        }
        numbers = [
            0, 0, 0x100, 0, 0x001D0000, 0, 0, 0, 0, 10,
            2, 0, 1, 0x00C10D0D, 1, 1, 0x00C1F0FD, 1, 0, 0,
            1, 1, 0, 0, 0, 0,
        ]
        self.assertEqual(compare_row(original, numbers, b"\x01\x02"), [])

    def base_original(self, order):
        return {
            "order": order,
            "keyboard_target": 0,
            "keyboard_helper_calls": 0,
            "keyboard_api_calls": 0,
            "mouse_target": 0,
            "mouse_common": 0,
            "mouse_helper_seen": 0,
            "mouse_helper_index": 0,
            "mouse_enter_stubs": 0,
            "mouse_leave_stubs": 0,
            "mouse_qpc_stubs": 0,
            "mouse_internal_calls": 0,
            "keyboard_state_hex": "01",
            "mouse_state_hex": "02",
        }

    def base_numbers(self):
        return [0] * 26

    def test_zero_callback_order_slots_must_be_zero(self):
        original = self.base_original([])
        numbers = self.base_numbers()
        numbers[10] = 0
        numbers[11] = 0
        numbers[12] = 1
        self.assertEqual(compare_row(original, numbers, b"\x01\x02"),
                         ["field 12: original=0x0, model=0x1"])

    def test_one_callback_unused_order_slot_must_be_zero(self):
        original = self.base_original(["keyboard"])
        numbers = self.base_numbers()
        numbers[10] = 1
        numbers[11] = 0
        numbers[12] = 1
        self.assertEqual(compare_row(original, numbers, b"\x01\x02"),
                         ["field 12: original=0x0, model=0x1"])

    def test_non_spec_model_comparison_checks_input_fields(self):
        original = {
            "order": ["keyboard", "mouse"],
            "keyboard_target": 0x00C10D0D,
            "keyboard_helper_calls": 1,
            "keyboard_api_calls": 1,
            "mouse_target": 0x00C1F0FD,
            "mouse_common": 1,
            "mouse_helper_seen": 0,
            "mouse_helper_index": 0,
            "mouse_enter_stubs": 1,
            "mouse_leave_stubs": 1,
            "mouse_qpc_stubs": 0,
            "mouse_internal_calls": 0,
            "keyboard_state_hex": "01",
            "mouse_state_hex": "02",
        }
        numbers = [
            0, 0, 0xDEAD, 0, 0x001D0000, 0, 0, 0, 0, 10,
            2, 0, 1, 0x00C10D0D, 1, 1, 0x00C1F0FD, 1, 0, 0,
            1, 1, 0, 0, 0, 0,
        ]
        with mock.patch.object(sys, "argv", [
            "dispatch", "--pe", "unused", "--model-exe", "unused", "--output", "unused"
        ]), mock.patch.object(dispatch, "run_original_event", return_value=original), \
             mock.patch.object(dispatch, "run_wine", return_value=mock.Mock(returncode=0, stderr="")), \
             mock.patch.object(dispatch, "parse_hex_rows", return_value=[(numbers, b"\x01\x02")]), \
             mock.patch.object(Path, "write_text"):
            with self.assertRaises(RuntimeError):
                dispatch.main()

    def test_invalid_spec_is_rejected_before_original_execution(self):
        spec = json.loads(Path(__file__).with_name(
            "wave296_callback1_dispatch_cases.json").read_text())
        spec["sequences"][0]["callbacks"] = [2]
        with mock.patch.object(dispatch, "run_original_sequence") as run_original:
            with self.assertRaises(ValueError):
                dispatch.run_composed_spec("unused", spec)
            run_original.assert_not_called()


if __name__ == "__main__":
    unittest.main()
