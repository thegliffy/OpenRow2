#!/usr/bin/env python3
"""Run OpenRow2 local checks and fresh glifftop differential suites."""
import argparse
import json
import os
import re
from pathlib import Path
import subprocess
import sys

REPO = Path(__file__).resolve().parents[1]
TOOLS = REPO / "tools"
PE = "/home/gliffy/.cache/zword-crosscheck-full/main-pe-full-disk.exe"
REMOTE_PYTHON = "/home/gliffy/.cache/zword-wave275/audit-venv/bin/python"
SCRATCH_BUILD = Path.home() / ".hermes/profiles/trevor/cache/scratch/openrow2-input-build"


def suite_manifest():
    return [
        {"wave": 282, "remote": "zword-wave275", "harness": "wave282_mousewheel_diff.py", "model": "wave282_mousewheel_model.c", "flags": []},
        {"wave": 283, "remote": "zword-wave275", "harness": "wave283_callback0_diff.py", "model": "wave283_callback0_model.c", "flags": []},
        {"wave": 284, "remote": "zword-wave275", "harness": "wave284_callback1_state_diff.py", "model": "wave284_callback1_state_model.c", "flags": []},
        {"wave": 285, "remote": "zword-wave275", "harness": "wave285_callback1_movemove_diff.py", "model": "wave285_callback1_movemove_model.c", "flags": []},
        {"wave": 286, "remote": "zword-wave286", "harness": "wave286_timing_division_diff.py", "model": "wave286_timing_division_model.c", "flags": []},
        {"wave": 287, "remote": "zword-wave287", "harness": "wave287_camera_math_diff.py", "model": "wave287_camera_math_model.c", "flags": ["-mfpmath=387", "-fno-fast-math"]},
        {"wave": 288, "remote": "zword-wave288", "harness": "wave288_callback1_qpc201_diff.py", "model": "wave288_callback1_qpc201_model.c", "flags": []},
        {"wave": 289, "remote": "zword-wave289", "harness": "wave289_callback0_alias_diff.py", "model": "wave289_callback0_alias_model.c", "flags": []},
        {
            "wave": 291,
            "remote": "zword-wave291",
            "harness": "wave291_callback0_persistent_diff.py",
            "model": "wave291_callback0_persistent_model.c",
            "flags": [],
            "persistent": True,
            "generator": "wave291_generate_model_cases.py",
            "spec": "wave291_callback0_persistent_cases.json",
            "generated": "wave291_callback0_persistent_cases_generated.h",
            "proof": "wave291_callback0_persistent_diff.json",
            "local_proof": "wave291_callback0_persistent_proof.json",
            "sources": ["keyboard.c", "input_state.c"],
            "copy_sources": [
                "tools/wave291_callback0_persistent_cases.json",
                "tools/wave291_generate_model_cases.py",
                "src/input/input_state.h",
                "src/input/keyboard.c",
                "src/input/input_state.c",
            ],
        },
        {
            "wave": 296,
            "remote": "zword-wave296-callback1",
            "harness": "wave296_callback1_persistent_diff.py",
            "model": "wave296_callback1_persistent_model.c",
            "flags": [],
            "persistent": True,
            "generator": "wave296_generate_model_cases.py",
            "spec": "wave296_callback1_persistent_cases.json",
            "generated": "wave296_callback1_persistent_cases_generated.h",
            "proof": "wave296_callback1_persistent_proof.json",
            "sources": ["callback1.c", "input_state.c"],
            "copy_sources": [
                "tools/wave296_callback1_persistent_cases.json",
                "tools/wave296_generate_model_cases.py",
                "src/input/callback1.h",
                "src/input/callback1.c",
                "src/input/input_state.h",
                "src/input/input_state.c",
            ],
        },
        {
            "wave": 297,
            "remote": "zword-wave296-callback1",
            "harness": "wave296_callback1_dispatch_diff.py",
            "model": "wave296_callback1_dispatch_model.c",
            "flags": [],
            "persistent": True,
            "generator": "wave296_generate_dispatch_cases.py",
            "spec": "wave296_callback1_dispatch_cases.json",
            "generated": "wave296_callback1_dispatch_cases_generated.h",
            "proof": "wave296_callback1_dispatch_proof.json",
            "header_flag": "--output-header",
            "run_spec": True,
            "focused_test": "test_wave296_callback1_dispatch_diff.py",
            "sources": ["input_dispatch.c", "keyboard.c", "callback1.c", "input_state.c"],
            "copy_sources": [
                "tools/wave291_callback0_persistent_diff.py",
                "tools/wave291_callback0_persistent_cases.json",
                "tools/wave296_callback1_persistent_diff.py",
                "tools/wave296_callback1_persistent_cases.json",
                "tools/test_wave296_callback1_dispatch_diff.py",
                "tools/wave296_callback1_dispatch_cases.json",
                "tools/wave296_generate_dispatch_cases.py",
                "src/input/input_dispatch.h",
                "src/input/input_dispatch.c",
                "src/input/keyboard.c",
                "src/input/callback1.h",
                "src/input/callback1.c",
                "src/input/input_state.h",
                "src/input/input_state.c",
            ],
        },
        {
            "wave": 298,
            "remote": "zword-wave298-consumer",
            "harness": "wave298_window_consumer_diff.py",
            "model": "wave298_window_consumer_model.c",
            "flags": [],
            "persistent": True,
            "generator": "wave298_generate_window_consumer_cases.py",
            "spec": "wave298_window_consumer_cases.json",
            "generated": "wave298_window_consumer_cases_generated.h",
            "proof": "wave298_window_consumer_proof.json",
            "header_flag": "--output-header",
            "run_spec": True,
            "focused_test": "test_wave298_window_consumer_diff.py",
            "sources": ["window_consumer.c", "helper20.c"],
            "copy_sources": [
                "tools/wave298_window_consumer_cases.json",
                "tools/wave298_generate_window_consumer_cases.py",
                "tools/test_wave298_window_consumer_diff.py",
                "src/input/window_consumer.h",
                "src/input/window_consumer.c",
                "src/input/helper20.h",
                "src/input/helper20.c",
            ],
        },
        {
            "wave": 300,
            "remote": "zword-wave300-helper",
            "harness": "wave300_helper20_diff.py",
            "model": "wave300_helper20_model.c",
            "flags": [],
            "persistent": False,
            "spec": "wave300_helper20_cases.json",
            "proof": "wave300_helper20_proof.json",
            "run_spec": True,
            "focused_test": "test_wave300_helper20_diff.py",
            "generator": "wave300_generate_helper20_cases.py",
            "generated": "wave300_helper20_cases_generated.h",
            "model_metadata": True,
            "header_flag": "--output-header",
            "copy_sources": [
                "tools/wave300_generate_helper20_cases.py",
                "tools/test_wave300_generate_helper20_cases.py",
            ],
        },
        {
            "wave": 299,
            "remote": "zword-wave299-composed",
            "harness": "wave299_composed_input_diff.py",
            "model": "wave299_composed_input_model.c",
            "flags": [],
            "persistent": True,
            "generator": "wave299_generate_composed_input_cases.py",
            "spec": "wave299_composed_input_cases.json",
            "generated": "wave299_composed_input_cases_generated.h",
            "proof": "wave299_composed_input_proof.json",
            "header_flag": "--output-header",
            "run_spec": True,
            "focused_test": "test_wave299_composed_input_diff.py",
            "sources": [
                "composed_input.c", "input_dispatch.c", "keyboard.c",
                "callback1.c", "input_state.c", "window_consumer.c", "helper20.c",
            ],
            "copy_sources": [
                "tools/wave299_composed_input_cases.json",
                "tools/wave299_generate_composed_input_cases.py",
                "tools/test_wave299_composed_input_diff.py",
                "tools/test_wave299_generate_composed_input_cases.py",
                "tools/wave296_callback1_dispatch_cases.json",
                "tools/wave298_window_consumer_cases.json",
                "tools/wave296_generate_dispatch_cases.py",
                "tools/wave291_callback0_persistent_diff.py",
                "tools/wave291_callback0_persistent_cases.json",
                "tools/wave296_callback1_persistent_diff.py",
                "tools/wave296_callback1_persistent_cases.json",
                "src/input/composed_input.h",
                "src/input/composed_input.c",
                "src/input/input_dispatch.h",
                "src/input/input_dispatch.c",
                "src/input/keyboard.c",
                "src/input/callback1.h",
                "src/input/callback1.c",
                "src/input/input_state.h",
                "src/input/input_state.c",
                "src/input/window_consumer.h",
                "src/input/window_consumer.c",
                "src/input/helper20.h",
                "src/input/helper20.c",
            ],
        },
        {
            "wave": 301,
            "remote": "zword-wave301-consumer",
            "harness": "wave301_keyboard_consumer_diff.py",
            "model": "wave301_keyboard_consumer_model.c",
            "flags": [],
            "persistent": False,
            "generator": "wave301_generate_keyboard_consumer_cases.py",
            "spec": "wave301_keyboard_consumer_cases.json",
            "generated": "wave301_keyboard_consumer_cases_generated.h",
            "proof": "wave301_keyboard_consumer_proof.json",
            "header_flag": "--output-header",
            "run_spec": True,
            "focused_test": "test_wave301_keyboard_consumer_diff.py",
            "model_metadata": True,
            "sources": ["keyboard_consumer.c", "input_state.c"],
            "copy_sources": [
                "tools/test_wave301_generate_keyboard_consumer_cases.py",
                "src/input/keyboard_consumer.h",
                "src/input/keyboard_consumer.c",
                "src/input/input_state.h",
                "src/input/input_state.c",
            ],
        },
        {
            "wave": 302,
            "remote": "zword-wave302-long",
            "harness": "wave299_composed_input_diff.py",
            "model": "wave299_composed_input_model.c",
            "flags": [],
            "persistent": True,
            "generator": "wave302_generate_long_sequence_cases.py",
            "spec": "wave302_long_sequence_cases.json",
            "generated": "wave299_composed_input_cases_generated.h",
            "proof": "wave302_long_sequence_proof.json",
            "header_flag": "--output-header",
            "run_spec": True,
            "sources": [
                "composed_input.c", "input_dispatch.c", "keyboard.c",
                "callback1.c", "input_state.c", "window_consumer.c", "helper20.c",
            ],
            "copy_sources": [
                "tools/wave299_composed_input_cases.json",
                "tools/wave299_generate_composed_input_cases.py",
                "tools/wave302_generate_long_sequence_cases.py",
                "tools/test_wave302_generate_long_sequence_cases.py",
                "tools/wave296_callback1_dispatch_cases.json",
                "tools/wave298_window_consumer_cases.json",
                "tools/wave296_generate_dispatch_cases.py",
                "tools/wave291_callback0_persistent_diff.py",
                "tools/wave291_callback0_persistent_cases.json",
                "tools/wave296_callback1_persistent_diff.py",
                "tools/wave296_callback1_persistent_cases.json",
                "src/input/composed_input.h",
                "src/input/composed_input.c",
                "src/input/input_dispatch.h",
                "src/input/input_dispatch.c",
                "src/input/keyboard.c",
                "src/input/callback1.h",
                "src/input/callback1.c",
                "src/input/input_state.h",
                "src/input/input_state.c",
                "src/input/window_consumer.h",
                "src/input/window_consumer.c",
                "src/input/helper20.h",
                "src/input/helper20.c",
            ],
        },
    ]


def remote_command(suite):
    remote = f"/home/gliffy/.cache/{suite['remote']}"
    harness = suite["harness"]
    model = suite["model"]
    executable = f"{remote}/{model[:-2]}.exe"
    flags = " ".join(suite["flags"])
    if suite.get("persistent") or suite.get("generator"):
        header_flag = suite.get("header_flag", "--output" if suite.get("persistent") else "--output-header")
        generate = (
            f"python3 {suite['generator']} --spec {suite['spec']} "
            f"{header_flag} {suite['generated']}"
        )
        output = f"{remote}/{suite['proof']}"
        sources = " ".join(f"{remote}/{source}" for source in suite.get("sources", []))
        compile_command = (
            f"i686-w64-mingw32-gcc -std=c99 -Wall -Wextra -Werror {flags} "
            f"{sources} {remote}/{model} -o {executable} -I{remote}"
        )
    else:
        generate = ""
        output = (f"{remote}/{suite['proof']}" if suite.get("run_spec") and suite.get("proof")
                  else f"{remote}/{harness[:-3]}_fresh.json")
        compile_command = (
            f"i686-w64-mingw32-gcc -std=c99 -Wall -Wextra -Werror {flags} "
            f"{remote}/{model} -o {executable}"
        )
    run_command = (
        f"{REMOTE_PYTHON} {remote}/{harness} --pe {PE} "
        f"--model-exe {executable} --output {output}"
    )
    if suite.get("run_spec"):
        run_command += f" --spec {suite['spec']}"
    if suite.get("model_metadata"):
        run_command += (f" --model-source {remote}/{model} "
                        f"--generated-header {remote}/{suite['generated']}")
    parts = [f"cd {remote}"]
    if suite.get("focused_test"):
        parts.append(f"{REMOTE_PYTHON} {remote}/{suite['focused_test']}")
    if generate:
        parts.append(generate)
    parts.extend([compile_command, run_command])
    return " && ".join(parts)


def run_process(command, cwd=None, env=None):
    completed = subprocess.run(command, cwd=cwd, env=env, capture_output=True, text=True)
    return {
        "command": " ".join(command) if isinstance(command, list) else command,
        "exit": completed.returncode,
        "stdout": completed.stdout.strip(),
        "stderr": completed.stderr.strip(),
    }


def validate_local_result(command, result):
    command_text = " ".join(command) if isinstance(command, list) else command
    if command[-1] == "queue" and result["stdout"] != "0 functions":
        return {**result, "command": command_text, "exit": 1, "stderr": "LLM queue is not empty"}
    if command[0] == "ctest":
        output = f"{result['stdout']}\n{result['stderr']}"
        matches = re.findall(
            r"(?m)^\s*(\d+)% tests passed, (\d+) tests failed out of (\d+)\s*$",
            output,
        )
        if result["exit"] != 0 or len(matches) != 1:
            return {**result, "command": command_text, "exit": 1,
                    "stderr": "CTest did not report exactly one unambiguous 5/5 summary"}
        passed, failed, total = (int(value) for value in matches[0])
        if passed != 100 or failed != 0 or total != 5:
            return {**result, "command": command_text, "exit": 1,
                    "stderr": "CTest did not report exactly 5/5 passing tests"}
    return {**result, "command": command_text}


def run_local_checks():
    env = dict(os.environ)
    env["PYTHONPATH"] = str(TOOLS)
    checks = [
        [sys.executable, "tools/test_llm_work.py"],
        [sys.executable, "tools/test_pe_differential_common.py"],
        [sys.executable, "tools/test_run_regression.py"],
        [sys.executable, "tools/test_wave296_generate_dispatch_cases.py"],
        [sys.executable, "tools/test_wave298_generate_window_consumer_cases.py"],
        [sys.executable, "tools/test_wave299_generate_composed_input_cases.py"],
        [sys.executable, "tools/test_wave300_helper20_diff.py"],
        [sys.executable, "tools/test_wave300_generate_helper20_cases.py"],
        [sys.executable, "tools/test_wave301_keyboard_consumer_diff.py"],
        [sys.executable, "tools/test_wave301_generate_keyboard_consumer_cases.py"],
        [sys.executable, "tools/test_wave302_generate_long_sequence_cases.py"],
        [sys.executable, "tools/test_run_mutation_tests.py"],
        [sys.executable, "tools/test_wave291_generate_model_cases.py"],
        [sys.executable, "tools/test_wave296_generate_model_cases.py"],
        [sys.executable, "tools/llm_work.py", "queue"],
        ["cmake", "-S", "src/input", "-B", str(SCRATCH_BUILD), "-DBUILD_TESTING=ON"],
        ["cmake", "--build", str(SCRATCH_BUILD)],
        [sys.executable, "tools/test_input_lab.py"],
        [sys.executable, "tools/run_mutation_tests.py"],
        ["ctest", "--test-dir", str(SCRATCH_BUILD), "--output-on-failure", "--no-tests=error"],
    ]
    results = []
    for command in checks:
        result = validate_local_result(command, run_process(command, cwd=REPO, env=env))
        results.append(result)
        print(json.dumps(result, sort_keys=True))
    return results


def copy_suite_sources(suite, remote_host):
    remote = f"/home/gliffy/.cache/{suite['remote']}"
    sources = [
        TOOLS / suite["harness"],
        TOOLS / suite["model"],
        TOOLS / "pe_differential_common.py",
    ]
    sources.extend(REPO / source for source in suite.get("copy_sources", []))
    for key in ("spec", "focused_test", "generator"):
        source = TOOLS / suite[key] if suite.get(key) else None
        if source is not None and source not in sources:
            sources.append(source)
    command = ["scp", "-q", *[str(source) for source in sources], f"{remote_host}:{remote}/"]
    result = run_process(command)
    if result["exit"] != 0:
        raise RuntimeError(f"source copy failed for Wave {suite['wave']}: {result['stderr']}")


def run_remote_suite(suite, remote_host):
    copy_suite_sources(suite, remote_host)
    result = run_process(["ssh", "-o", "BatchMode=yes", remote_host, remote_command(suite)])
    print(json.dumps({"wave": suite["wave"], **result}, sort_keys=True))
    if result["exit"] == 0 and suite.get("proof"):
        remote_proof = f"/home/gliffy/.cache/{suite['remote']}/{suite['proof']}"
        local_proof = REPO / "decomp" / suite.get("local_proof", suite["proof"])
        local_proof.parent.mkdir(parents=True, exist_ok=True)
        fetch = run_process(["scp", "-q", f"{remote_host}:{remote_proof}", str(local_proof)])
        if fetch["exit"] != 0:
            result = {**result, "exit": 1,
                      "stderr": f"proof copy failed for Wave {suite['wave']}: {fetch['stderr']}"}
            print(json.dumps({"wave": suite["wave"], **result}, sort_keys=True))
        else:
            print(json.dumps({"wave": suite["wave"], "proof": str(local_proof), "exit": 0},
                             sort_keys=True))
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--remote", default="glifftop")
    parser.add_argument("--only", help="comma-separated wave numbers")
    parser.add_argument("--skip-local", action="store_true")
    args = parser.parse_args()
    suites = suite_manifest()
    if args.only:
        selected = {int(value) for value in args.only.split(",")}
        suites = [suite for suite in suites if suite["wave"] in selected]
        if not suites:
            raise SystemExit(f"no matching suites: {args.only}")
    local_results = [] if args.skip_local else run_local_checks()
    remote_results = []
    for suite in suites:
        try:
            remote_results.append(run_remote_suite(suite, args.remote))
        except Exception as error:
            remote_results.append({"wave": suite["wave"], "exit": 1, "stderr": str(error)})
            print(json.dumps(remote_results[-1], sort_keys=True))
    failed = [result for result in local_results + remote_results if result["exit"] != 0]
    summary = {
        "suites": len(remote_results),
        "passed": len(remote_results) - len([r for r in remote_results if r["exit"] != 0]),
        "failed": len(failed),
        "local_checks": len(local_results),
    }
    print(json.dumps(summary, sort_keys=True))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
