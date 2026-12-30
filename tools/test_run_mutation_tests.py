import tempfile
import unittest
from pathlib import Path

import run_mutation_tests as mutations


class MutationRunnerTest(unittest.TestCase):
    def test_required_mutation_cases_are_declared(self):
        names = {mutation["name"] for mutation in mutations.MUTATIONS}
        self.assertEqual(names, {
            "keyboard_wraparound_30",
            "reverse_callback_order",
            "clear_suppressed_record",
            "remove_extended_key_adjustment",
            "change_record_stride",
            "ignore_focus_change",
        })

    def test_output_artifact_omits_temporary_paths(self):
        import json
        import subprocess
        import sys
        script = Path(mutations.__file__)
        with tempfile.TemporaryDirectory(dir=mutations.SCRATCH) as directory:
            output = Path(directory) / "coverage.json"
            completed = subprocess.run(
                [sys.executable, str(script), "--only", "keyboard_wraparound_30",
                 "--output", str(output)],
                capture_output=True, text=True,
            )
            self.assertEqual(completed.returncode, 0, completed.stderr)
            text = output.read_text()
            self.assertNotIn("stderr", text)
            self.assertNotIn(str(mutations.SCRATCH), text)
            result = json.loads(text)["results"][0]
            self.assertEqual(result["status"], "killed")

    def test_apply_mutation_requires_one_match(self):
        with tempfile.TemporaryDirectory(dir=mutations.SCRATCH) as directory:
            path = Path(directory) / "sample.c"
            path.write_text("alpha\nalpha\n")
            with self.assertRaises(ValueError):
                mutations.apply_mutation(path, "alpha", "beta")
            path.write_text("alpha\n")
            mutations.apply_mutation(path, "alpha", "beta")
            self.assertEqual(path.read_text(), "beta\n")


if __name__ == "__main__":
    unittest.main()
