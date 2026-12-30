#!/usr/bin/env python3
"""Run native mutation checks against temporary copies of the input sources."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile


REPO = Path(__file__).resolve().parents[1]
SCRATCH = Path.home() / ".hermes/profiles/trevor/cache/scratch"
TEST_SOURCES = {
    "input_dispatch": [
        "test_input_dispatch.c", "input_dispatch.c", "keyboard.c",
        "callback1.c", "input_state.c",
    ],
    "callback1": ["test_callback1.c", "callback1.c", "input_state.c"],
    "window_consumer": [
        "test_window_consumer.c", "window_consumer.c", "helper20.c",
    ],
}

MUTATIONS = [
    {
        "name": "keyboard_wraparound_30",
        "file": "keyboard.c",
        "test": "input_dispatch",
        "old": "        state->down_counter = counter == 31u ? 0u : counter + 1u;",
        "new": "        state->down_counter = counter == 30u ? 0u : counter + 1u;",
    },
    {
        "name": "reverse_callback_order",
        "file": "input_dispatch.c",
        "test": "input_dispatch",
        "old": (
            "    for (index = 0; index < state->callback_count; index++) {\n"
            "        input_dispatch_callback callback = state->callbacks[index];\n"
            "        if (callback == INPUT_DISPATCH_KEYBOARD) {"
        ),
        "new": (
            "    for (index = 0; index < state->callback_count; index++) {\n"
            "        input_dispatch_callback callback = "
            "state->callbacks[state->callback_count - 1 - index];\n"
            "        if (callback == INPUT_DISPATCH_KEYBOARD) {"
        ),
    },
    {
        "name": "clear_suppressed_record",
        "file": "keyboard.c",
        "test": "input_dispatch",
        "old": "    if (state->guard == 0) {\n        return 0;\n    }",
        "new": (
            "    if (state->guard == 0) {\n"
            "        state->down_records[state->down_counter * INPUT_RECORD_STRIDE] = 0;\n"
            "        return 0;\n"
            "    }"
        ),
    },
    {
        "name": "remove_extended_key_adjustment",
        "file": "keyboard.c",
        "test": "input_dispatch",
        "old": "        key += 0x80u;",
        "new": "        key += 0u;",
    },
    {
        "name": "change_record_stride",
        "file": "callback1.c",
        "test": "callback1",
        "old": "    uint8_t *record = state->records + index * 8u;",
        "new": "    uint8_t *record = state->records + index * 4u;",
    },
    {
        "name": "ignore_focus_change",
        "file": "window_consumer.c",
        "test": "window_consumer",
        "old": (
            "        result->flag_focus = 1;\n"
            "        record_call(result, WINDOW_CONSUMER_CALL_EXTRA);\n"
            "        record_call(result, WINDOW_CONSUMER_CALL_FOCUS);"
        ),
        "new": (
            "        result->flag_focus = 0;\n"
            "        record_call(result, WINDOW_CONSUMER_CALL_EXTRA);\n"
            "        record_call(result, WINDOW_CONSUMER_CALL_FOCUS);"
        ),
    },
]


def apply_mutation(path, old, new):
    path = Path(path)
    text = path.read_text()
    count = text.count(old)
    if count != 1:
        raise ValueError(f"expected one mutation match in {path}, found {count}")
    path.write_text(text.replace(old, new, 1))


def run_mutation(mutation, repo=REPO):
    SCRATCH.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="openrow2-mutation-", dir=SCRATCH) as directory:
        work = Path(directory) / "input"
        shutil.copytree(Path(repo) / "src/input", work)
        apply_mutation(work / mutation["file"], mutation["old"], mutation["new"])
        executable = Path(directory) / "mutation_test"
        sources = [str(work / source) for source in TEST_SOURCES[mutation["test"]]]
        compile_command = [
            os.environ.get("CC", "cc"), "-std=c99", "-Wall", "-Wextra", "-Werror",
            f"-I{work}", *sources, "-o", str(executable),
        ]
        compiled = subprocess.run(compile_command, capture_output=True, text=True)
        if compiled.returncode != 0:
            return {
                "name": mutation["name"], "status": "build_failed",
                "exit": compiled.returncode, "stderr": compiled.stderr,
            }
        completed = subprocess.run([str(executable)], capture_output=True, text=True)
        return {
            "name": mutation["name"],
            "status": "killed" if completed.returncode != 0 else "survived",
            "exit": completed.returncode,
            "stderr": completed.stderr[-2000:],
        }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", default=str(REPO))
    parser.add_argument("--output")
    parser.add_argument("--only")
    args = parser.parse_args()
    selected = set(args.only.split(",")) if args.only else None
    mutations = [m for m in MUTATIONS if selected is None or m["name"] in selected]
    results = [run_mutation(mutation, args.repo) for mutation in mutations]
    for result in results:
        print(json.dumps(result, sort_keys=True))
    summary = {
        "mutations": len(results),
        "killed": sum(result["status"] == "killed" for result in results),
        "survived": sum(result["status"] == "survived" for result in results),
        "build_failed": sum(result["status"] == "build_failed" for result in results),
    }
    if args.output:
        artifact_results = [
            {"name": result["name"], "status": result["status"], "exit": result["exit"]}
            for result in results
        ]
        Path(args.output).write_text(json.dumps({
            "summary": summary, "results": artifact_results,
        }, indent=2, sort_keys=True) + "\n")
    print(json.dumps(summary, sort_keys=True))
    return 1 if summary["survived"] or summary["build_failed"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
