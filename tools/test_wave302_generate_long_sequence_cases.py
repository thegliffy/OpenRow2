import unittest

import wave302_generate_long_sequence_cases as generator


class LongSequenceGeneratorTest(unittest.TestCase):
    def test_deterministic_shape_and_event_count(self):
        spec = generator.build_spec()
        self.assertEqual(len(spec["sequences"]), 2)
        self.assertEqual([len(s["events"]) for s in spec["sequences"]], [1024, 1024])
        self.assertEqual(sum(len(s["events"]) for s in spec["sequences"]), 2048)
        self.assertEqual(spec, generator.build_spec())

    def test_contains_periodic_window_messages(self):
        spec = generator.build_spec()
        messages = [
            event["message"]
            for sequence in spec["sequences"]
            for event in sequence["events"]
        ]
        self.assertIn(0x6, messages)
        self.assertIn(0x1C, messages)
        self.assertIn(0x104, messages)

    def test_header_generation_reads_input_spec(self):
        from pathlib import Path
        import tempfile
        spec = generator.build_spec()
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "cases.h"
            generator.write_header(spec, output)
            text = output.read_text()
            self.assertIn("WAVE299_COMPOSED_SEQUENCE_COUNT 2u", text)
            self.assertIn("WAVE299_COMPOSED_EVENT_COUNT 2048u", text)

    def test_cli_header_mode_reads_input_spec(self):
        import subprocess
        import sys
        from pathlib import Path
        import tempfile
        script = Path(generator.__file__)
        with tempfile.TemporaryDirectory() as directory:
            input_spec = Path(directory) / "input.json"
            header = Path(directory) / "cases.h"
            generator.write_spec(input_spec, events_per_sequence=2)
            result = subprocess.run(
                [sys.executable, str(script), "--spec", str(input_spec),
                 "--output-header", str(header)],
                capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            text = header.read_text()
            self.assertIn("WAVE299_COMPOSED_SEQUENCE_COUNT 2u", text)
            self.assertIn("WAVE299_COMPOSED_EVENT_COUNT 4u", text)

    def test_output_is_valid_json(self):
        import json
        from pathlib import Path
        import tempfile
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "spec.json"
            generator.write_spec(output)
            spec = json.loads(output.read_text())
            self.assertEqual(len(spec["sequences"]), 2)


if __name__ == "__main__":
    unittest.main()
