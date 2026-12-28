#!/usr/bin/env python3
"""Bounded callback-1 numeric 0x201 QPC-disabled state differential proof.

Run on glifftop with its scratch Unicorn Python. The compiled model is a
Windows i386 executable run under Wine; no game binary is copied or committed.
"""
import argparse
import json
import os
from pathlib import Path
import struct
import subprocess
import sys

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE, UC_PROT_ALL
from unicorn.x86_const import UC_X86_REG_EIP, UC_X86_REG_ESP

# message, wParam, lParam, initial last, initial packed state
CASES = [
    (0x201, 0x00000000, 0x12345678, 0, 0x01000000),
    (0x201, 0x00000001, 0xFFFFFFFF, 100, 0x00000000),
    (0x201, 0x00000000, 0x12345678, 0xFFFFFE70, 0x00000000),
    (0x201, 0x00000001, 0x12345678, 0xFFFFFE6F, 0x02000200),
]

ENTRY = 0x00C1EFF0
TARGET = 0x00C1F01B
HELPER = 0x00C194D0
INTERNAL_HELPER = 0x00CB2720
SENTINEL = 0x30000000
LAST = 0x0234F46C
STATE = 0x0234F470
GLOBAL_NO_QPC = 0x0252A404
CRITICAL_SECTION = 0x0234F9E0
STACK = 0x10000000
STACK_TOP = 0x10018000
STUB_ENTER = 0x20000000
STUB_LEAVE = 0x20000004
STUB_QPC = 0x20000008
IAT_ENTER = 0x00DB80CC
IAT_LEAVE = 0x00DB80D0
IAT_QPC = 0x00DB8114
EXPECTED_ESP = STACK_TOP + 4


def align_page(value):
    return (value + 0xFFF) & ~0xFFF


def pe_layout(data):
    """Return the PE image base and every section's mapping metadata."""
    pe = struct.unpack_from("<I", data, 0x3C)[0]
    opt = pe + 24
    magic = struct.unpack_from("<H", data, opt)[0]
    if magic != 0x10B:
        raise ValueError(f"expected PE32, got optional-header magic {magic:#x}")
    image_base = struct.unpack_from("<I", data, opt + 28)[0]
    count = struct.unpack_from("<H", data, pe + 6)[0]
    table = opt + struct.unpack_from("<H", data, pe + 20)[0]
    sections = []
    for index in range(count):
        offset = table + 40 * index
        name = data[offset:offset + 8].rstrip(b"\0")
        virtual_size, rva, raw_size, raw_offset = struct.unpack_from(
            "<IIII", data, offset + 8
        )
        sections.append((name, rva, virtual_size, raw_offset, raw_size))
    return image_base, sections


def emulate_original(pe_path, case):
    message, wparam, lparam, initial_last, initial_state = case
    data = Path(pe_path).read_bytes()
    image_base, sections = pe_layout(data)
    uc = Uc(UC_ARCH_X86, UC_MODE_32)
    for name, rva, virtual_size, raw_offset, raw_size in sections:
        preferred = image_base + rva
        mapping_size = align_page(max(virtual_size, raw_size))
        uc.mem_map(preferred, mapping_size, UC_PROT_ALL)
        uc.mem_write(preferred, data[raw_offset:raw_offset + raw_size])

    uc.mem_map(0x20000000, 0x1000, UC_PROT_ALL)
    uc.mem_write(STUB_ENTER, b"\xc3")
    uc.mem_write(STUB_LEAVE, b"\xc3")
    uc.mem_write(STUB_QPC, b"\xc3")
    uc.mem_write(IAT_ENTER, struct.pack("<I", STUB_ENTER))
    uc.mem_write(IAT_LEAVE, struct.pack("<I", STUB_LEAVE))
    uc.mem_write(IAT_QPC, struct.pack("<I", STUB_QPC))

    uc.mem_map(STACK, 0x20000, UC_PROT_ALL)
    uc.reg_write(UC_X86_REG_ESP, STACK_TOP)
    uc.mem_write(
        STACK_TOP,
        struct.pack("<IIII", SENTINEL, message, wparam, lparam),
    )
    uc.mem_write(LAST, struct.pack("<I", initial_last))
    uc.mem_write(STATE, struct.pack("<I", initial_state))
    uc.mem_write(GLOBAL_NO_QPC, b"\x00")

    target_seen = False
    helper_seen = False
    internal_calls = 0
    stub_counts = {STUB_ENTER: 0, STUB_LEAVE: 0, STUB_QPC: 0}
    instruction_count = 0

    def hook(uc, address, size, user_data):
        nonlocal target_seen, helper_seen, internal_calls, instruction_count
        instruction_count += 1
        if address == TARGET:
            target_seen = True
        if address == HELPER:
            helper_seen = True
        if address == INTERNAL_HELPER:
            internal_calls += 1
            uc.emu_stop()
        if address in stub_counts:
            stub_counts[address] += 1
        if address == SENTINEL:
            uc.emu_stop()

    uc.hook_add(UC_HOOK_CODE, hook)
    uc.emu_start(ENTRY, SENTINEL, count=2000)
    last = struct.unpack("<I", uc.mem_read(LAST, 4))[0]
    state = struct.unpack("<I", uc.mem_read(STATE, 4))[0]
    return {
        "last": last,
        "state": state,
        "eip": uc.reg_read(UC_X86_REG_EIP),
        "esp": uc.reg_read(UC_X86_REG_ESP),
        "target_seen": target_seen,
        "helper_seen": helper_seen,
        "enter_stubs": stub_counts[STUB_ENTER],
        "leave_stubs": stub_counts[STUB_LEAVE],
        "qpc_stubs": stub_counts[STUB_QPC],
        "internal_calls": internal_calls,
        "instruction_count": instruction_count,
        "image_base": image_base,
        "mapped_sections": [name.decode("latin1") for name, *_ in sections],
    }


def run_compiled_model(executable):
    env = dict(os.environ)
    env["WINEDEBUG"] = "-all"
    completed = subprocess.run(
        ["wine", str(executable)],
        capture_output=True,
        text=True,
        env=env,
        timeout=120,
    )
    if completed.returncode != 0:
        raise RuntimeError(
            f"compiled model exited {completed.returncode}: {completed.stderr}"
        )
    rows = []
    for line in completed.stdout.splitlines():
        fields = line.split()
        if len(fields) == 13:
            try:
                rows.append([int(field, 16) for field in fields])
            except ValueError:
                pass
    if len(rows) != len(CASES):
        raise RuntimeError(
            f"compiled model returned {len(rows)} rows, expected {len(CASES)}; "
            f"stdout={completed.stdout!r} stderr={completed.stderr!r}"
        )
    return rows


def expected_state(case):
    message, _, _, initial_last, initial_state = case
    if message != 0x201:
        raise ValueError(f"case outside the bounded message: {message:#x}")
    guard = (initial_state >> 24) & 0xFF
    if guard == 1:
        return initial_last, initial_state
    flag_b = (initial_state >> 8) & 0xFF
    threshold = (initial_state >> 16) & 0xFF
    delta = (-initial_last) & 0xFFFFFFFF
    signed_delta = delta if delta < 0x80000000 else delta - 0x100000000
    if signed_delta < 400:
        threshold = 1
    final_state = 1 | (flag_b << 8) | (threshold << 16) | (1 << 24)
    return 0, final_state


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--pe", required=True)
    parser.add_argument("--model-exe", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    if not Path(args.model_exe).is_file():
        raise SystemExit(f"compiled model is missing: {args.model_exe}")

    original = [emulate_original(args.pe, case) for case in CASES]
    compiled = run_compiled_model(args.model_exe)
    comparisons = []
    for case, original_result, model_row in zip(CASES, original, compiled):
        message, wparam, lparam, initial_last, initial_state = case
        input_match = model_row[:5] == [
            message, wparam, lparam, initial_last, initial_state
        ]
        model_last, model_state = model_row[5:7]
        model_target, model_helper = model_row[7:9]
        model_enters, model_leaves, model_qpc, model_internal = model_row[9:13]
        expected_last, expected_state_value = expected_state(case)
        match = (
            input_match
            and original_result["last"] == expected_last
            and original_result["state"] == expected_state_value
            and original_result["last"] == model_last
            and original_result["state"] == model_state
            and original_result["target_seen"] == bool(model_target)
            and original_result["helper_seen"] == bool(model_helper)
            and original_result["target_seen"]
            and original_result["helper_seen"]
            and original_result["enter_stubs"] == 1
            and original_result["leave_stubs"] == 1
            and original_result["enter_stubs"] == model_enters
            and original_result["leave_stubs"] == model_leaves
            and original_result["qpc_stubs"] == 0
            and original_result["internal_calls"] == 0
            and original_result["qpc_stubs"] == model_qpc
            and original_result["internal_calls"] == model_internal
            and original_result["eip"] == SENTINEL
            and original_result["esp"] == EXPECTED_ESP
        )
        comparisons.append({
            "case": {
                "message": message,
                "wParam": wparam,
                "lParam": lparam,
                "initialLast": initial_last,
                "initialState": initial_state,
            },
            "original": original_result,
            "compiled": {
                "message": model_row[0],
                "wParam": model_row[1],
                "lParam": model_row[2],
                "initialLast": model_row[3],
                "initialState": model_row[4],
                "last": model_last,
                "state": model_state,
                "target_seen": bool(model_target),
                "helper_seen": bool(model_helper),
                "enter_stubs": model_enters,
                "leave_stubs": model_leaves,
                "qpc_stubs": model_qpc,
                "internal_calls": model_internal,
                "input_match": input_match,
            },
            "expected": {"last": expected_last, "state": expected_state_value},
            "match": match,
        })
    result = {
        "scope": "callback-1 numeric message 0x201 only, record index 0, helper mode 1, global QPC-disable byte=0; QPC-enabled paths and real API internals excluded",
        "cases": comparisons,
        "all_match": all(item["match"] for item in comparisons),
        "expected_esp": EXPECTED_ESP,
        "comparison": "exact input rows, expected and compiled state, target/helper/stub counts, sentinel EIP, and final ESP; final EAX excluded",
    }
    Path(args.output).write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps({"all_match": result["all_match"], "cases": len(comparisons), "output": args.output}))
    return 0 if result["all_match"] else 1


if __name__ == "__main__":
    sys.exit(main())
