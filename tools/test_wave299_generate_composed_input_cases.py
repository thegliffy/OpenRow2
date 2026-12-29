import copy
import json
import unittest
from pathlib import Path

import wave299_generate_composed_input_cases as generator


class Wave299GeneratorTest(unittest.TestCase):
    def test_build_composed_counts_and_validation(self):
        spec = generator.build_composed()
        generator.validate_spec(spec)
        self.assertEqual(len(spec["sequences"]), 33)
        self.assertEqual(sum(len(s["events"]) for s in spec["sequences"]), 144)

    def test_rejects_boolean_event(self):
        spec = generator.build_composed()
        spec["sequences"][0]["events"][0]["message"] = True
        with self.assertRaises(ValueError):
            generator.validate_spec(spec)

    def test_rejects_async_state_disagreement(self):
        spec = generator.build_composed()
        event = spec["sequences"][0]["events"][0]
        event["negativeKeyState"] = 1
        event["asyncResult"] = 0
        with self.assertRaises(ValueError):
            generator.validate_spec(spec)

    def test_header_has_generated_counts(self):
        spec = generator.build_composed()
        header = generator.make_header(spec)
        self.assertIn("WAVE299_COMPOSED_SEQUENCE_COUNT 33u", header)
        self.assertIn("WAVE299_COMPOSED_EVENT_COUNT 144u", header)


if __name__ == "__main__":
    unittest.main()
