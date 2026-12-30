import unittest

import wave301_keyboard_consumer_diff as consumer


class Wave301KeyboardConsumerTest(unittest.TestCase):
    def test_consumer_contract_is_declared(self):
        self.assertEqual(consumer.ENTRY, 0x00C11710)
        self.assertEqual(consumer.MAPPER, 0x00C10B80)
        self.assertEqual(consumer.DOWN_READ, 0x0252A570)
        self.assertEqual(consumer.UP_READ, 0x0252A578)
        self.assertEqual(consumer.CLEAR_FLAG, 0x0252A54F)
        self.assertEqual(consumer.HELD_BASE, 0x02348B80)
        self.assertEqual(consumer.HELD_BYTES, 0x0C00)
        self.assertEqual(consumer.NUMERIC_FIELDS, 74)
        self.assertEqual(consumer.STATE_BYTES, 3618)

    def test_compare_row_rejects_short_original_row(self):
        original = {"numbers": [0] * (consumer.NUMERIC_FIELDS - 1)}
        numbers = [0] * consumer.NUMERIC_FIELDS
        self.assertTrue(consumer.compare_row(original, numbers))

    def test_compare_row_rejects_short_model_row(self):
        original = {"numbers": [0] * consumer.NUMERIC_FIELDS}
        numbers = [0] * (consumer.NUMERIC_FIELDS - 1)
        self.assertTrue(consumer.compare_row(original, numbers))

    def test_mapper_stub_leaves_argument_cleanup_to_caller(self):
        self.assertEqual(
            consumer.mapper_stub(0x12345678),
            b"\xb8\x78\x56\x34\x12\xc3",
        )

    def test_parse_hex_rows_rejects_malformed_row(self):
        with self.assertRaises(RuntimeError):
            consumer.parse_hex_rows("not-a-row\n", consumer.ROW_COLUMNS)

    def test_compare_row_detects_state_and_call_changes(self):
        original = {"numbers": [0] * consumer.NUMERIC_FIELDS,
                    "state_hex": "00"}
        numbers = [0] * consumer.NUMERIC_FIELDS
        numbers[2] = 1
        numbers[9] = 1
        self.assertIn(
            "field 2 (finalDownRead): original=0x0, model=0x1",
            consumer.compare_row(original, numbers),
        )
        self.assertIn(
            "field 9 (mapperCalls): original=0x0, model=0x1",
            consumer.compare_row(original, numbers),
        )


if __name__ == "__main__":
    unittest.main()
