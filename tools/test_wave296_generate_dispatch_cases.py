import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import wave296_generate_dispatch_cases as generator
from wave296_generate_dispatch_cases import make_header


class DispatchGeneratorTest(unittest.TestCase):
    def sequence(self, callbacks):
        return {
            "name": "invalid_callbacks",
            "callbacks": callbacks,
            "initial": {
                "keyboard": {
                    "down_counter": 0,
                    "up_counter": 0,
                    "guard": 1,
                    "record_byte": 0xA5,
                    "unrelated_byte": 0x5A,
                },
                "mouse": {
                    "records": [
                        {"last": 100, "state": 0x01000000},
                        {"last": 401, "state": 0},
                        {"last": 0, "state": 0x01000000},
                    ],
                    "scalar": 5,
                    "unrelated_bytes": [0x5A] * 16,
                },
            },
            "events": [{
                "message": 0x100,
                "wParam": 0,
                "lParam": 0x001D0000,
                "negativeKeyState": 0,
                "qpcEnabled": 0,
                "qpc": 0,
                "baseline": 0,
                "divisor": 10,
            }],
        }

    def test_rejects_more_than_two_callbacks(self):
        with self.assertRaises(ValueError):
            make_header({"sequences": [self.sequence([0, 1, 0])]})

    def test_rejects_invalid_callback_value(self):
        with self.assertRaises(ValueError):
            make_header({"sequences": [self.sequence([2])]})

    def test_rejects_duplicate_callbacks(self):
        with self.assertRaises(ValueError):
            make_header({"sequences": [self.sequence([0, 0])]})

    def test_rejects_boolean_callbacks(self):
        for callback in (True, False):
            with self.subTest(callback=callback), self.assertRaises(ValueError):
                make_header({"sequences": [self.sequence([callback])]})

    def test_output_spec_validates_before_writing(self):
        with tempfile.TemporaryDirectory() as directory:
            spec_path = Path(directory) / "invalid.json"
            spec_path.write_text(json.dumps({"sequences": [self.sequence([2])]}))
            with mock.patch.object(sys, "argv", [
                "generator", "--spec", str(spec_path), "--output-spec", str(Path(directory) / "out.json")
            ]), mock.patch.object(Path, "write_text") as write_text:
                with self.assertRaises(ValueError):
                    generator.main()
                write_text.assert_not_called()

    def test_combined_outputs_do_not_partially_write_invalid_spec(self):
        with tempfile.TemporaryDirectory() as directory:
            spec_path = Path(directory) / "invalid.json"
            spec_path.write_text(json.dumps({"sequences": [self.sequence([True])]}))
            with mock.patch.object(sys, "argv", [
                "generator", "--spec", str(spec_path),
                "--output-spec", str(Path(directory) / "out.json"),
                "--output-header", str(Path(directory) / "out.h"),
            ]), mock.patch.object(Path, "write_text") as write_text:
                with self.assertRaises(ValueError):
                    generator.main()
                write_text.assert_not_called()

    def test_output_spec_rejects_invalid_initial_state(self):
        sequence = self.sequence([0])
        sequence["initial"]["mouse"]["scalar"] = -1
        with tempfile.TemporaryDirectory() as directory:
            spec_path = Path(directory) / "invalid-initial.json"
            spec_path.write_text(json.dumps({"sequences": [sequence]}))
            with mock.patch.object(sys, "argv", [
                "generator", "--spec", str(spec_path), "--output-spec", str(Path(directory) / "out.json")
            ]), mock.patch.object(Path, "write_text") as write_text:
                with self.assertRaises(ValueError):
                    generator.main()
                write_text.assert_not_called()

    def test_output_spec_rejects_boolean_event(self):
        sequence = self.sequence([0])
        sequence["events"][0]["message"] = True
        with tempfile.TemporaryDirectory() as directory:
            spec_path = Path(directory) / "invalid-event.json"
            spec_path.write_text(json.dumps({"sequences": [sequence]}))
            with mock.patch.object(sys, "argv", [
                "generator", "--spec", str(spec_path), "--output-spec", str(Path(directory) / "out.json")
            ]), mock.patch.object(Path, "write_text") as write_text:
                with self.assertRaises(ValueError):
                    generator.main()
                write_text.assert_not_called()

    def test_rejects_empty_sequences_and_events(self):
        with self.assertRaises(ValueError):
            generator.validate_spec({"sequences": []})
        sequence = self.sequence([0])
        sequence["events"] = []
        with self.assertRaises(ValueError):
            generator.validate_spec({"sequences": [sequence]})


if __name__ == "__main__":
    unittest.main()
