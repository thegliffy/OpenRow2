import json
import sys
import unittest
from pathlib import Path
from unittest import mock

import wave291_generate_model_cases as generator


class Wave291GeneratorTest(unittest.TestCase):
    def setUp(self):
        self.spec_path = Path(__file__).with_name("wave291_callback0_persistent_cases.json")
        self.spec = json.loads(self.spec_path.read_text())

    def assert_invalid_without_output(self, spec):
        with mock.patch.object(sys, "argv", [
            "generator", "--spec", str(self.spec_path), "--output", "unused.h"
        ]), mock.patch.object(Path, "write_text") as write_text:
            spec_path = Path(self.spec_path)
            with mock.patch.object(Path, "read_text", return_value=json.dumps(spec)):
                with self.assertRaises(ValueError):
                    generator.main()
                write_text.assert_not_called()

    def test_rejects_boolean_event_before_writing(self):
        spec = json.loads(json.dumps(self.spec))
        spec["sequences"][0]["events"][0]["message"] = True
        self.assert_invalid_without_output(spec)

    def test_rejects_boolean_counter_before_writing(self):
        spec = json.loads(json.dumps(self.spec))
        spec["sequences"][0]["initial"]["down_counter"] = True
        self.assert_invalid_without_output(spec)

    def test_rejects_empty_sequences_before_writing(self):
        spec = json.loads(json.dumps(self.spec))
        spec["sequences"] = []
        self.assert_invalid_without_output(spec)


if __name__ == "__main__":
    unittest.main()
