import json
import unittest
from pathlib import Path

import wave301_generate_keyboard_consumer_cases as generator


class Wave301GeneratorTest(unittest.TestCase):
    def setUp(self):
        self.spec = json.loads(Path(__file__).with_name(
            "wave301_keyboard_consumer_cases.json").read_text())

    def test_valid_spec_generates_all_cases(self):
        header = generator.make_header(self.spec)
        self.assertEqual(len(self.spec["cases"]), 7)
        self.assertIn("WAVE301_CASE_COUNT 7u", header)
        self.assertIn("0x00000004u", header)
        self.assertIn("0x0000001fu", header)

    def test_rejects_up_loop_boundary_mismatch(self):
        spec = json.loads(json.dumps(self.spec))
        spec["cases"][0]["upRead"] = 1
        with self.assertRaises(ValueError):
            generator.validate_spec(spec)

    def test_rejects_duplicate_names(self):
        spec = json.loads(json.dumps(self.spec))
        spec["cases"][1]["name"] = spec["cases"][0]["name"]
        with self.assertRaises(ValueError):
            generator.validate_spec(spec)

    def test_rejects_empty_cases(self):
        with self.assertRaises(ValueError):
            generator.validate_spec({"cases": []})


if __name__ == "__main__":
    unittest.main()
