import unittest
from pathlib import Path

import wave300_helper20_diff as helper


class Wave300Helper20Test(unittest.TestCase):
    def test_helper_wrapper_contract_is_declared(self):
        self.assertEqual(helper.HELPER_20, 0x00BF9F20)
        self.assertEqual(helper.POST_MESSAGE_IAT, 0x00DB828C)
        self.assertEqual(helper.HELPER_GLOBAL, 0x0252A410)
        self.assertEqual(helper.PARAM_COUNT, 4)

    def test_case_validation_rejects_noninteger_stub_result(self):
        spec = {"cases": [{
            "name": "bad", "globalValue": 0x12345678,
            "postMessageResult": True,
        }]}
        with self.assertRaises(ValueError):
            helper.validate_spec(spec)

    def test_model_uses_generated_cases_and_recorded_stub_call(self):
        source = Path(__file__).with_name("wave300_helper20_model.c").read_text()
        self.assertIn('#include "wave300_helper20_cases_generated.h"', source)
        self.assertIn("helper20_post_message", source)
        self.assertIn("post_message_w", source)
        self.assertIn("stub_arguments", source)
        self.assertNotIn("static const helper20_case cases[]", source)

    def test_compare_row_rejects_short_original_row(self):
        original = {"numbers": [0] * (helper.NUMERIC_FIELDS - 1)}
        numbers = [0] * helper.NUMERIC_FIELDS
        self.assertTrue(helper.compare_row(original, numbers))

    def test_compare_row_rejects_short_model_row(self):
        original = {"numbers": [0] * helper.NUMERIC_FIELDS}
        numbers = [0] * (helper.NUMERIC_FIELDS - 1)
        self.assertTrue(helper.compare_row(original, numbers))

    def test_parse_hex_rows_rejects_malformed_row(self):
        with self.assertRaises(RuntimeError):
            helper.parse_hex_rows("not-a-row\n", helper.ROW_COLUMNS)

    def test_compare_row_detects_call_count_change(self):
        original = {"numbers": [0] * helper.NUMERIC_FIELDS}
        numbers = [0] * helper.NUMERIC_FIELDS
        numbers[-1] = 1
        self.assertIn("field 7 (callCount): original=0x0, model=0x1",
                      helper.compare_row(original, numbers))

    def test_compare_row_detects_result_and_argument_changes(self):
        original = {"numbers": [0] * helper.NUMERIC_FIELDS}
        numbers = [0] * helper.NUMERIC_FIELDS
        numbers[2] = 1
        numbers[3] = 0x10
        self.assertEqual(
            helper.compare_row(original, numbers),
            [
                "field 2 (postMessageResult): original=0x0, model=0x1",
                "field 3 (argument0): original=0x0, model=0x10",
            ],
        )


if __name__ == "__main__":
    unittest.main()
