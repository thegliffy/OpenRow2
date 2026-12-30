import unittest

import wave298_window_consumer_diff as consumer


class Wave298ConsumerTest(unittest.TestCase):
    def original(self):
        return {
            "numbers": [0] * consumer.NUMERIC_FIELDS,
            "state_hex": "a55a",
        }

    def test_helper20_fields_are_appended(self):
        self.assertEqual(consumer.NUMERIC_FIELDS, 27)
        self.assertEqual(consumer.ROW_COLUMNS, 28)
        self.assertEqual(
            consumer.FIELD_NAMES[-7:],
            [
                "helper20_global", "post_message_result",
                "post_message_argument0", "post_message_argument1",
                "post_message_argument2", "post_message_argument3",
                "post_message_call_count",
            ],
        )

    def test_matching_row(self):
        numbers = [0] * consumer.NUMERIC_FIELDS
        self.assertEqual(consumer.compare_row(self.original(), numbers, b"\xa5\x5a"), [])

    def test_result_mismatch_is_reported(self):
        numbers = [0] * consumer.NUMERIC_FIELDS
        numbers[8] = 1
        self.assertEqual(
            consumer.compare_row(self.original(), numbers, b"\xa5\x5a"),
            ["field 8 (result): original=0x0, model=0x1"],
        )

    def test_state_mismatch_is_reported(self):
        numbers = [0] * consumer.NUMERIC_FIELDS
        self.assertEqual(
            consumer.compare_row(self.original(), numbers, b"\x00\x5a"),
            ["state: original=a55a, model=005a"],
        )

    def test_spec_rejects_boolean(self):
        spec = {"cases": [{
            "name": "bad", "message": True, "wParam": 0, "lParam": 0,
            "hwnd": 0, "immResult": 0, "defResult": 0, "asyncResult": 0,
            "initialFocusFlag": 0, "initial41cFlag": 0,
        }]}
        with self.assertRaises(ValueError):
            consumer.validate_spec(spec)


if __name__ == "__main__":
    unittest.main()
