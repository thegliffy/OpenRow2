#!/usr/bin/env python3
"""Bounded callback-1 WM_MOUSEWHEEL differential proof.

Run on glifftop with the scratch Unicorn Python. The compiled model is a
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

# message, wParam, lParam, initial accumulator
CASES = [
    (0x20A, 0x00000000, 0x12345678, 100),
    (0x20A, 0x00000001, 0xFFFFFFFF, 100),
    (0x20A, 0x00010000, 0x00000000, 100),
    (0x20A, 0x00080000, 0x12345678, 100),
    (0x20A, 0x7FFF0000, 0x00000000, 100),
    (0x20A, 0x80000000, 0x12345678, 100),
    (0x20A, 0xFFFF0000, 0xFFFFFFFF, 100),
    (0x20A, 0x00200000, 0x00000000, 0xFFFFFFF0),
]

ENTRY = 0x00C1EFF0
WHEEL_TARGET = 0x00C1F0EE
SENTINEL = 0x30000000
ACCUMULATOR = 0x0234F460
STACK = 0x10000000
STACK_TOP = 0x10018000
STUB_ENTER = 0x20000000
STUB_LEAVE = 0x20000004
IAT_ENTER = 0x00DB80CC
IAT_LEAVE = 0x00DB80D0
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
    message, wparam, lparam, initial = case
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
    uc.mem_write(IAT_ENTER, struct.pack("<I", STUB_ENTER))
    uc.mem_write(IAT_LEAVE, struct.pack("<I", STUB_LEAVE))

    uc.mem_map(STACK, 0x20000, UC_PROT_ALL)
    uc.reg_write(UC_X86_REG_ESP, STACK_TOP)
    uc.mem_write(
        STACK_TOP,
        struct.pack("<IIII", SENTINEL, message, wparam, lparam),
    )
    uc.mem_write(ACCUMULATOR, struct.pack("<I", initial))

    target_seen = False
    stub_counts = {STUB_ENTER: 0, STUB_LEAVE: 0}
    instruction_count = 0

    def hook(uc, address, size, user_data):
        nonlocal target_seen, instruction_count
        instruction_count += 1
        if address == WHEEL_TARGET:
            target_seen = True
        if address in stub_counts:
            stub_counts[address] += 1
        if address == SENTINEL:
            uc.emu_stop()

    uc.hook_add(UC_HOOK_CODE, hook)
    uc.emu_start(ENTRY, SENTINEL, count=1000)
    accumulator = struct.unpack("<I", uc.mem_read(ACCUMULATOR, 4))[0]
    return {
        "accumulator": accumulator,
        "eip": uc.reg_read(UC_X86_REG_EIP),
        "esp": uc.reg_read(UC_X86_REG_ESP),
        "target_seen": target_seen,
        "enter_stubs": stub_counts[STUB_ENTER],
        "leave_stubs": stub_counts[STUB_LEAVE],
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
        if len(fields) == 7:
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
        message, wparam, lparam, initial = case
        input_match = model_row[:3] == [message, wparam, lparam]
        model_acc, model_handled, model_enters, model_leaves = model_row[3:7]
        match = (
            input_match
            and original_result["accumulator"] == model_acc
            and original_result["target_seen"] == bool(model_handled)
            and original_result["enter_stubs"] == model_enters
            and original_result["leave_stubs"] == model_leaves
            and original_result["eip"] == SENTINEL
            and original_result["esp"] == EXPECTED_ESP
        )
        comparisons.append({
            "case": {
                "message": message,
                "wParam": wparam,
                "lParam": lparam,
                "initial": initial,
            },
            "original": original_result,
            "compiled": {
                "message": model_row[0],
                "wParam": model_row[1],
                "lParam": model_row[2],
                "accumulator": model_acc,
                "handled": model_handled,
                "enter_stubs": model_enters,
                "leave_stubs": model_leaves,
                "input_match": input_match,
            },
            "match": match,
        })
    result = {
        "scope": "callback-1 WM_MOUSEWHEEL path only; other message paths excluded",
        "cases": comparisons,
        "all_match": all(item["match"] for item in comparisons),
        "expected_esp": EXPECTED_ESP,
        "comparison": "input rows, accumulator, target/stub counts, sentinel EIP, and final ESP",
    }
    Path(args.output).write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps({"all_match": result["all_match"], "cases": len(comparisons), "output": args.output}))
    return 0 if result["all_match"] else 1


if __name__ == "__main__":
    sys.exit(main())
