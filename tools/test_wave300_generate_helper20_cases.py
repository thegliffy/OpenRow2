import json
import unittest
from pathlib import Path

import wave300_generate_helper20_cases as generator


class Wave300GeneratorTest(unittest.TestCase):
    def setUp(self):
        self.spec = json.loads(Path(__file__).with_name(
            "wave300_helper20_cases.json").read_text())

    def test_valid_spec_generates_all_cases(self):
        header = generator.make_header(self.spec)
        self.assertEqual(len(self.spec["cases"]), 3)
        self.assertIn("HELPER20_CASE_COUNT 3u", header)
        self.assertIn("/* post_message_standard */", header)
        self.assertIn("0x12345678u", header)
        self.assertIn("0x89abcdefu", header)

    def test_rejects_boolean_fields(self):
        spec = json.loads(json.dumps(self.spec))
        spec["cases"][0]["globalValue"] = True
        with self.assertRaises(ValueError):
            generator.validate_spec(spec)

    def test_rejects_duplicate_names(self):
        spec = json.loads(json.dumps(self.spec))
        spec["cases"][1]["name"] = spec["cases"][0]["name"]
        with self.assertRaises(ValueError):
            generator.validate_spec(spec)

    def test_rejects_c_comment_terminator(self):
        spec = json.loads(json.dumps(self.spec))
        spec["cases"][0]["name"] = "bad*/injected"
        with self.assertRaises(ValueError):
            generator.validate_spec(spec)

    def test_rejects_multiline_name(self):
        spec = json.loads(json.dumps(self.spec))
        spec["cases"][0]["name"] = "bad\nname"
        with self.assertRaises(ValueError):
            generator.validate_spec(spec)

    def test_rejects_empty_cases(self):
        with self.assertRaises(ValueError):
            generator.validate_spec({"cases": []})


if __name__ == "__main__":
    unittest.main()
