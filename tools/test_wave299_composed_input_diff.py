import copy
import json
import unittest
from pathlib import Path

import wave299_composed_input_diff as harness
from wave299_generate_composed_input_cases import validate_spec


class ComposedInputTest(unittest.TestCase):
    def test_composed_harness_is_available(self):
        self.assertTrue(callable(harness.run_original_spec))

    def test_fixed_row_and_state_layout(self):
        self.assertEqual(harness.NUMERIC_FIELDS, 50)
        self.assertEqual(harness.ROW_COLUMNS, 51)
        self.assertEqual(harness.STATE_BYTES, 583)
        self.assertEqual(
            harness.FIELD_NAMES[-7:],
            [
                "helper20_global", "post_message_result",
                "post_message_argument0", "post_message_argument1",
                "post_message_argument2", "post_message_argument3",
                "post_message_call_count",
            ],
        )

    def test_stub_region_covers_long_sequence(self):
        last_stub = harness.STUB_BASE + 2048 * 0x1000
        self.assertLess(last_stub, harness.STUB_BASE + harness.STUB_REGION_SIZE)

    def test_generated_spec_counts(self):
        spec_path = Path(__file__).with_name("wave299_composed_input_cases.json")
        spec = validate_spec(json.loads(spec_path.read_text()))
        self.assertEqual(len(spec["sequences"]), 33)
        self.assertEqual(sum(len(s["events"]) for s in spec["sequences"]), 144)

    def test_rejects_boolean_event(self):
        spec_path = Path(__file__).with_name("wave299_composed_input_cases.json")
        spec = json.loads(spec_path.read_text())
        spec["sequences"][0]["events"][0]["message"] = True
        with self.assertRaises(ValueError):
            validate_spec(spec)

    def test_rejects_async_state_disagreement(self):
        spec_path = Path(__file__).with_name("wave299_composed_input_cases.json")
        spec = json.loads(spec_path.read_text())
        event = spec["sequences"][0]["events"][0]
        event["negativeKeyState"] = 1
        event["asyncResult"] = 0
        with self.assertRaises(ValueError):
            validate_spec(spec)

    def test_compare_row_detects_numeric_and_state_changes(self):
        original = {
            "numbers": [0] * harness.NUMERIC_FIELDS,
            "state_hex": "00" * harness.STATE_BYTES,
        }
        numbers = [0] * harness.NUMERIC_FIELDS
        state = bytes(harness.STATE_BYTES)
        self.assertEqual(harness.compare_row(original, numbers, state), [])
        numbers[4] = 1
        state = bytes(harness.STATE_BYTES)
        state = state[:-1] + b"\x01"
        mismatches = harness.compare_row(original, numbers, state)
        self.assertEqual(len(mismatches), 2)


if __name__ == "__main__":
    unittest.main()
