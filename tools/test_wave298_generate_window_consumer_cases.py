import json
import unittest
from pathlib import Path

import wave298_generate_window_consumer_cases as generator


class Wave298GeneratorTest(unittest.TestCase):
    def setUp(self):
        self.spec = json.loads(Path(__file__).with_name(
            "wave298_window_consumer_cases.json").read_text())

    def test_valid_spec_generates_all_cases(self):
        header = generator.make_header(self.spec)
        self.assertEqual(len(self.spec["cases"]), 21)
        self.assertIn("WAVE298_CONSUMER_CASE_COUNT 21u", header)
        self.assertIn("/* ime_nonzero */", header)
        self.assertIn("/* msg400 */", header)

    def test_rejects_boolean_fields(self):
        spec = json.loads(json.dumps(self.spec))
        spec["cases"][0]["message"] = True
        with self.assertRaises(ValueError):
            generator.validate_spec(spec)

    def test_rejects_duplicate_names(self):
        spec = json.loads(json.dumps(self.spec))
        spec["cases"][1]["name"] = spec["cases"][0]["name"]
        with self.assertRaises(ValueError):
            generator.validate_spec(spec)

    def test_rejects_out_of_range_flags(self):
        spec = json.loads(json.dumps(self.spec))
        spec["cases"][0]["initialFocusFlag"] = 256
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
