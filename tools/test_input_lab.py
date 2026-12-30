import subprocess
import unittest
from pathlib import Path


BUILD = Path.home() / ".hermes/profiles/trevor/cache/scratch/openrow2-input-build"
INPUT = Path(__file__).resolve().parents[1] / "src/input"
BINARY = BUILD / "openrow-input-lab"


class InputLabTest(unittest.TestCase):
    def test_deterministic_replay_uses_reconstructed_core(self):
        if not BINARY.exists():
            subprocess.run(
                ["cmake", "-S", str(INPUT), "-B", str(BUILD), "-DBUILD_TESTING=ON"],
                check=True, capture_output=True, text=True,
            )
            subprocess.run(
                ["cmake", "--build", str(BUILD), "--target", "openrow-input-lab"],
                check=True, capture_output=True, text=True,
            )
        completed = subprocess.run([str(BINARY)], capture_output=True, text=True)
        self.assertEqual(completed.returncode, 0, completed.stderr)
        for expected in (
            "OpenRow2 Input Lab", "events_replayed=8", "down_records=4",
            "up_records=1", "mouse_scalar=11", "focus=1", "callbacks=2",
            "event log", "status=ok",
        ):
            self.assertIn(expected, completed.stdout)
        self.assertNotIn("gameplay action", completed.stdout)


if __name__ == "__main__":
    unittest.main()
