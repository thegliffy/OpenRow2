#!/usr/bin/env python3
"""Structural tests for the one-command regression runner."""
import importlib
import importlib.util
import unittest
from unittest import mock


class RegressionRunnerTest(unittest.TestCase):
    def load_runner(self):
        spec = importlib.util.find_spec("run_regression")
        self.assertIsNotNone(spec, "run_regression module is missing")
        return importlib.import_module("run_regression")

    def test_manifest_covers_all_sixteen_differential_suites(self):
        runner = self.load_runner()
        suites = runner.suite_manifest()
        self.assertEqual(len(suites), 16)
        self.assertEqual({suite["wave"] for suite in suites}, set(range(282, 290)) | {291, 296, 297, 298, 299, 300, 301, 302})

    def test_every_suite_copies_the_shared_pe_helper(self):
        runner = self.load_runner()
        for suite in runner.suite_manifest():
            with self.subTest(wave=suite["wave"]), mock.patch.object(
                runner, "run_process", return_value={"exit": 0, "stderr": ""}
            ) as run_process:
                runner.copy_suite_sources(suite, "glifftop")
                command = run_process.call_args.args[0]
                self.assertIn(str(runner.TOOLS / "pe_differential_common.py"), command)

    def test_wave291_command_generates_fixtures_before_strict_compilation(self):
        runner = self.load_runner()
        suite = next(item for item in runner.suite_manifest() if item["wave"] == 291)
        command = runner.remote_command(suite)
        self.assertIn("wave291_generate_model_cases.py", command)
        self.assertIn("-Wall -Wextra -Werror", command)
        self.assertIn("keyboard.c", command)
        self.assertIn("input_state.c", command)
        self.assertLess(command.index("wave291_generate_model_cases.py"), command.index("i686-w64-mingw32-gcc"))

    def test_wave296_command_generates_fixtures_and_compiles_callback1(self):
        runner = self.load_runner()
        suite = next(item for item in runner.suite_manifest() if item["wave"] == 296)
        command = runner.remote_command(suite)
        self.assertIn("wave296_generate_model_cases.py", command)
        self.assertIn("callback1.c", command)
        self.assertIn("input_state.c", command)
        self.assertIn("-Wall -Wextra -Werror", command)
        self.assertLess(command.index("wave296_generate_model_cases.py"), command.index("i686-w64-mingw32-gcc"))

    def test_wave297_command_generates_composed_header_and_runs_spec(self):
        runner = self.load_runner()
        suite = next(item for item in runner.suite_manifest() if item["wave"] == 297)
        command = runner.remote_command(suite)
        self.assertIn("wave296_generate_dispatch_cases.py", command)
        self.assertIn("--output-header", command)
        self.assertIn("--spec wave296_callback1_dispatch_cases.json", command)
        self.assertIn("test_wave296_callback1_dispatch_diff.py", command)
        self.assertIn("input_dispatch.c", command)
        self.assertIn("keyboard.c", command)
        self.assertIn("callback1.c", command)
        self.assertIn("-Wall -Wextra -Werror", command)
        self.assertLess(command.index("wave296_generate_dispatch_cases.py"), command.index("i686-w64-mingw32-gcc"))

    def test_wave298_command_generates_consumer_header_and_runs_spec(self):
        runner = self.load_runner()
        suite = next(item for item in runner.suite_manifest() if item["wave"] == 298)
        command = runner.remote_command(suite)
        self.assertIn("wave298_generate_window_consumer_cases.py", command)
        self.assertIn("--output-header", command)
        self.assertIn("--spec wave298_window_consumer_cases.json", command)
        self.assertIn("test_wave298_window_consumer_diff.py", command)
        self.assertIn("window_consumer.c", command)
        self.assertIn("-Wall -Wextra -Werror", command)
        self.assertLess(command.index("wave298_generate_window_consumer_cases.py"),
                        command.index("i686-w64-mingw32-gcc"))

    def test_wave299_command_generates_composed_header_and_runs_spec(self):
        runner = self.load_runner()
        suite = next(item for item in runner.suite_manifest() if item["wave"] == 299)
        command = runner.remote_command(suite)
        self.assertIn("wave299_generate_composed_input_cases.py", command)
        self.assertIn("--output-header", command)
        self.assertIn("--spec wave299_composed_input_cases.json", command)
        self.assertIn("test_wave299_composed_input_diff.py", command)
        self.assertIn("composed_input.c", command)
        self.assertIn("input_dispatch.c", command)
        self.assertIn("window_consumer.c", command)
        self.assertIn("-Wall -Wextra -Werror", command)
        self.assertLess(command.index("wave299_generate_composed_input_cases.py"),
                        command.index("i686-w64-mingw32-gcc"))

    def test_wave300_command_compiles_model_and_runs_spec(self):
        runner = self.load_runner()
        suite = next(item for item in runner.suite_manifest() if item["wave"] == 300)
        command = runner.remote_command(suite)
        self.assertIn("wave300_helper20_model.c", command)
        self.assertIn("wave300_generate_helper20_cases.py", command)
        self.assertIn("--output-header", command)
        self.assertIn("--model-source", command)
        self.assertIn("--generated-header", command)
        self.assertIn("test_wave300_helper20_diff.py", command)
        self.assertIn("--spec wave300_helper20_cases.json", command)
        self.assertIn("-Wall -Wextra -Werror", command)
        self.assertLess(command.index("i686-w64-mingw32-gcc"),
                        command.index("wave300_helper20_diff.py --pe"))

    def test_wave300_command_publishes_the_fresh_proof(self):
        runner = self.load_runner()
        suite = next(item for item in runner.suite_manifest() if item["wave"] == 300)
        command = runner.remote_command(suite)
        self.assertIn(
            "--output /home/gliffy/.cache/zword-wave300-helper/wave300_helper20_proof.json",
            command,
        )
        self.assertNotIn("wave300_helper20_diff_fresh.json", command)

    def test_wave300_copies_spec_and_focused_test(self):
        runner = self.load_runner()
        suite = next(item for item in runner.suite_manifest() if item["wave"] == 300)
        with mock.patch.object(
            runner, "run_process", return_value={"exit": 0, "stderr": ""}
        ) as run_process:
            runner.copy_suite_sources(suite, "glifftop")
        command = run_process.call_args.args[0]
        self.assertTrue(any(str(source).endswith("wave300_helper20_cases.json") for source in command))
        self.assertTrue(any(str(source).endswith("test_wave300_helper20_diff.py") for source in command))
        self.assertTrue(any(str(source).endswith("wave300_generate_helper20_cases.py") for source in command))

    def test_wave291_proof_has_stable_local_name(self):
        runner = self.load_runner()
        suite = next(item for item in runner.suite_manifest() if item["wave"] == 291)
        self.assertEqual(suite.get("local_proof"), "wave291_callback0_persistent_proof.json")

    def test_wave301_command_generates_compiles_and_runs_consumer(self):
        runner = self.load_runner()
        suite = next(item for item in runner.suite_manifest() if item["wave"] == 301)
        command = runner.remote_command(suite)
        self.assertIn("wave301_generate_keyboard_consumer_cases.py", command)
        self.assertIn("--output-header", command)
        self.assertIn("--spec wave301_keyboard_consumer_cases.json", command)
        self.assertIn("test_wave301_keyboard_consumer_diff.py", command)
        self.assertIn("keyboard_consumer.c", command)
        self.assertIn("input_state.c", command)
        self.assertIn("--model-source", command)
        self.assertIn("--generated-header", command)
        self.assertIn("-Wall -Wextra -Werror", command)
        self.assertLess(command.index("wave301_generate_keyboard_consumer_cases.py"),
                        command.index("i686-w64-mingw32-gcc"))

    def test_wave302_command_uses_long_composed_fixture(self):
        runner = self.load_runner()
        suite = next(item for item in runner.suite_manifest() if item["wave"] == 302)
        command = runner.remote_command(suite)
        self.assertIn("wave302_long_sequence_cases.json", command)
        self.assertIn("wave302_generate_long_sequence_cases.py", command)
        self.assertIn("wave299_composed_input_diff.py", command)
        self.assertIn("wave299_composed_input_model.c", command)
        self.assertIn("wave299_composed_input_cases_generated.h", command)
        self.assertIn("helper20.c", command)
        self.assertIn("wave302_long_sequence_proof.json", command)

    def test_local_checks_include_hardening(self):
        runner = self.load_runner()
        with mock.patch.object(
            runner, "run_process", return_value={"exit": 0, "stdout": "", "stderr": ""}
        ):
            results = runner.run_local_checks()
        commands = {result["command"] for result in results}
        self.assertTrue(any(command.endswith("tools/test_input_lab.py") for command in commands))
        self.assertTrue(any(command.endswith("tools/run_mutation_tests.py") for command in commands))

    def test_queue_output_must_be_empty(self):
        runner = self.load_runner()
        with mock.patch.object(
            runner, "run_process",
            return_value={"exit": 0, "stdout": "1 functions\nentry\tname", "stderr": ""}
        ):
            results = runner.run_local_checks()
        queue = next(result for result in results if result["command"].endswith(" queue"))
        self.assertNotEqual(queue["exit"], 0)

    def test_ctest_rejects_zero_tests(self):
        runner = self.load_runner()
        def fake_run(command, **kwargs):
            if command[-1] == "queue":
                return {"exit": 0, "stdout": "0 functions", "stderr": ""}
            if command[0] == "ctest":
                return {"exit": 0, "stdout": "No tests were found", "stderr": ""}
            return {"exit": 0, "stdout": "", "stderr": ""}
        with mock.patch.object(runner, "run_process", side_effect=fake_run):
            results = runner.run_local_checks()
        ctest = next(result for result in results if result["command"].startswith("ctest"))
        self.assertNotEqual(ctest["exit"], 0)

    def test_ctest_rejects_thirty_tests(self):
        runner = self.load_runner()
        with mock.patch.object(
            runner, "run_process",
            return_value={"exit": 0, "stdout": "100% tests passed, 0 tests failed out of 30", "stderr": ""}
        ):
            results = runner.run_local_checks()
        ctest = next(result for result in results if result["command"].startswith("ctest"))
        self.assertNotEqual(ctest["exit"], 0)

    def test_ctest_rejects_malformed_summary(self):
        runner = self.load_runner()
        with mock.patch.object(
            runner, "run_process",
            return_value={"exit": 0, "stdout": "not a CTest summary", "stderr": ""}
        ):
            results = runner.run_local_checks()
        ctest = next(result for result in results if result["command"].startswith("ctest"))
        self.assertNotEqual(ctest["exit"], 0)

    def test_ctest_rejects_exact_four(self):
        runner = self.load_runner()
        with mock.patch.object(
            runner, "run_process",
            return_value={"exit": 0, "stdout": "100% tests passed, 0 tests failed out of 4", "stderr": ""},
        ):
            results = runner.run_local_checks()
        ctest = next(result for result in results if result["command"].startswith("ctest"))
        self.assertNotEqual(ctest["exit"], 0)

    def test_ctest_accepts_exact_five(self):
        runner = self.load_runner()
        with mock.patch.object(
            runner, "run_process",
            return_value={"exit": 0, "stdout": "100% tests passed, 0 tests failed out of 5", "stderr": ""},
        ):
            results = runner.run_local_checks()
        ctest = next(result for result in results if result["command"].startswith("ctest"))
        self.assertEqual(ctest["exit"], 0)

    def test_ctest_rejects_exact_three(self):
        runner = self.load_runner()
        with mock.patch.object(
            runner, "run_process",
            return_value={"exit": 0, "stdout": "100% tests passed, 0 tests failed out of 3", "stderr": ""}
        ):
            results = runner.run_local_checks()
        ctest = next(result for result in results if result["command"].startswith("ctest"))
        self.assertNotEqual(ctest["exit"], 0)

    def test_ctest_rejects_conflicting_summaries(self):
        runner = self.load_runner()
        output = ("100% tests passed, 0 tests failed out of 3\n"
                  "100% tests passed, 0 tests failed out of 30")
        with mock.patch.object(
            runner, "run_process", return_value={"exit": 0, "stdout": output, "stderr": ""}
        ):
            results = runner.run_local_checks()
        ctest = next(result for result in results if result["command"].startswith("ctest"))
        self.assertNotEqual(ctest["exit"], 0)


if __name__ == "__main__":
    unittest.main()
