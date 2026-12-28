#!/usr/bin/env python3
"""Bounded callback-1 numeric 0x201 QPC-enabled differential proof.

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
from unicorn.x86_const import (
    UC_X86_REG_EAX,
    UC_X86_REG_EIP,
    UC_X86_REG_ESP,
    UC_X86_REG_ESI,
)

# message, wParam, lParam, initial last, initial packed state,
# controlled QPC, controlled baseline, controlled signed divisor
CASES = [
    (0x201, 0x00000000, 0x12345678, 0, 0x01000000, 1000, 0, 10),
    (0x201, 0x00000001, 0x12345678, 100, 0x00000000, 1000, 0, 10),
    (0x201, 0x00000000, 0x12345678, 100, 0x00000000, 5000, 0, 10),
    (0x201, 0x00000000, 0x12345678, 101, 0x00000000, 5000, 0, 10),
    (0x201, 0x00000000, 0x12345678, 0, 0x00000000, 500, 1000, 10),
    (0x201, 0x00000000, 0x12345678, 100, 0x00000000, 1000, 0, -10),
    (0x201, 0x00000000, 0x12345678, 0, 0x00000000, 4294967296, 0, 16),
    (0x201, 0x00000000, 0x12345678, 0, 0x00000000, 4294967296, 0, 4294967296),
    (0x201, 0x00000000, 0x12345678, -400, 0x02000200, 1000, 0, 10),
    (0x201, 0x00000000, 0x12345678, 100, 0x02030200, 5000, 0, 10),
    (0x201, 0x00000000, 0x12345678, -1, 0x01000000, 1000, 0, 10),
    (0x201, 0x00000000, 0x12345678, 0, 0x00000000,
     (1 << 63) - 1, -2, (1 << 63) - 1),
]

ENTRY = 0x00C1EFF0
TARGET = 0x00C1F01B
HELPER = 0x00C194D0
INTERNAL_HELPER = 0x00CB2720
SENTINEL = 0x30000000
LAST = 0x0234F46C
STATE = 0x0234F470
GLOBAL_NO_QPC = 0x0252A404
QPC_BASELINE_LO = 0x02346508
QPC_BASELINE_HI = 0x0234650C
QPC_DIVISOR_LO = 0x023464F8
QPC_DIVISOR_HI = 0x023464FC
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
MASK64 = (1 << 64) - 1
SIGN64 = 1 << 63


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


def signed64(value):
    value &= MASK64
    return value if value < SIGN64 else value - (1 << 64)


def packed_case(case):
    message, wparam, lparam, initial_last, initial_state, qpc, baseline, divisor = case
    return [
        message,
        wparam,
        lparam,
        initial_last & 0xFFFFFFFF,
        initial_state,
        qpc & 0xFFFFFFFF,
        (qpc >> 32) & 0xFFFFFFFF,
        baseline & 0xFFFFFFFF,
        (baseline >> 32) & 0xFFFFFFFF,
        divisor & 0xFFFFFFFF,
        (divisor >> 32) & 0xFFFFFFFF,
    ]


def emulate_original(pe_path, case):
    message, wparam, lparam, initial_last, initial_state, qpc, baseline, divisor = case
    if divisor == 0:
        raise ValueError("zero divisor is outside the bounded proof")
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
    uc.mem_write(STUB_QPC, b"\xc2\x04\x00")
    uc.mem_write(IAT_ENTER, struct.pack("<I", STUB_ENTER))
    uc.mem_write(IAT_LEAVE, struct.pack("<I", STUB_LEAVE))
    uc.mem_write(IAT_QPC, struct.pack("<I", STUB_QPC))

    uc.mem_map(STACK, 0x20000, UC_PROT_ALL)
    uc.reg_write(UC_X86_REG_ESP, STACK_TOP)
    uc.mem_write(
        STACK_TOP,
        struct.pack("<IIII", SENTINEL, message, wparam, lparam),
    )
    uc.mem_write(LAST, struct.pack("<I", initial_last & 0xFFFFFFFF))
    uc.mem_write(STATE, struct.pack("<I", initial_state))
    uc.mem_write(GLOBAL_NO_QPC, b"\x01")
    baseline_u = baseline & MASK64
    divisor_u = divisor & MASK64
    uc.mem_write(QPC_BASELINE_LO, struct.pack("<I", baseline_u & 0xFFFFFFFF))
    uc.mem_write(QPC_BASELINE_HI, struct.pack("<I", (baseline_u >> 32) & 0xFFFFFFFF))
    uc.mem_write(QPC_DIVISOR_LO, struct.pack("<I", divisor_u & 0xFFFFFFFF))
    uc.mem_write(QPC_DIVISOR_HI, struct.pack("<I", (divisor_u >> 32) & 0xFFFFFFFF))

    target_seen = False
    helper_seen = False
    helper_esi = []
    internal_calls = 0
    stub_counts = {STUB_ENTER: 0, STUB_LEAVE: 0, STUB_QPC: 0}
    instruction_count = 0
    qpc_u = qpc & MASK64

    def hook(uc, address, size, user_data):
        nonlocal target_seen, helper_seen, internal_calls, instruction_count
        instruction_count += 1
        if address == TARGET:
            target_seen = True
        if address == HELPER:
            helper_seen = True
            helper_esi.append(uc.reg_read(UC_X86_REG_ESI))
        if address == INTERNAL_HELPER:
            internal_calls += 1
        if address in stub_counts:
            stub_counts[address] += 1
        if address == STUB_QPC:
            argument = uc.reg_read(UC_X86_REG_ESP) + 4
            pointer = struct.unpack("<I", uc.mem_read(argument, 4))[0]
            uc.mem_write(pointer, struct.pack("<Q", qpc_u))
            uc.reg_write(UC_X86_REG_EAX, 1)
        if address == SENTINEL:
            uc.emu_stop()

    uc.hook_add(UC_HOOK_CODE, hook)
    uc.emu_start(ENTRY, SENTINEL, count=5000)
    last = struct.unpack("<I", uc.mem_read(LAST, 4))[0]
    state = struct.unpack("<I", uc.mem_read(STATE, 4))[0]
    eip = uc.reg_read(UC_X86_REG_EIP)
    esp = uc.reg_read(UC_X86_REG_ESP)
    if eip != SENTINEL:
        raise RuntimeError(f"original callback did not return to sentinel: eip={eip:#x}")
    if esp != EXPECTED_ESP:
        raise RuntimeError(f"original callback left an unbalanced stack: esp={esp:#x}")
    return {
        "last": last,
        "state": state,
        "eip": eip,
        "esp": esp,
        "target_seen": target_seen,
        "helper_seen": helper_seen,
        "helper_esi": helper_esi,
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
        if not line:
            continue
        fields = line.split()
        if len(fields) != 19:
            raise RuntimeError(f"compiled model returned malformed output row: {line!r}")
        try:
            row = [int(field, 16) for field in fields]
        except ValueError:
            raise RuntimeError(
                f"compiled model returned malformed output row: {line!r}"
            ) from None
        rows.append(row)
    if len(rows) != len(CASES):
        raise RuntimeError(
            f"compiled model returned {len(rows)} rows, expected {len(CASES)}; "
            f"stdout={completed.stdout!r} stderr={completed.stderr!r}"
        )
    return rows


def expected_state(case):
    message, _, _, initial_last, initial_state, qpc, baseline, divisor = case
    if message != 0x201:
        raise ValueError(f"case outside the bounded message: {message:#x}")
    if divisor == 0:
        raise ValueError("zero divisor is outside the bounded proof")
    guard = (initial_state >> 24) & 0xFF
    if guard == 1:
        return initial_last & 0xFFFFFFFF, initial_state, 0, 0
    numerator = signed64(qpc - baseline)
    signed_divisor = signed64(divisor)
    quotient = abs(numerator) // abs(signed_divisor)
    if (numerator < 0) != (signed_divisor < 0):
        quotient = -quotient
    if not -(1 << 31) <= quotient < (1 << 31):
        raise ValueError("quotient outside the bounded signed-32-bit result")
    quotient_low = quotient & 0xFFFFFFFF
    delta = (quotient_low - initial_last) & 0xFFFFFFFF
    signed_delta = delta if delta < 0x80000000 else delta - 0x100000000
    flag_b = (initial_state >> 8) & 0xFF
    threshold = (initial_state >> 16) & 0xFF
    if signed_delta < 400:
        threshold = 1
    final_state = 1 | (flag_b << 8) | (threshold << 16) | (1 << 24)
    return quotient_low, final_state, 2, 2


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
        message, wparam, lparam, initial_last, initial_state, qpc, baseline, divisor = case
        input_match = model_row[:11] == packed_case(case)
        model_last, model_state = model_row[11:13]
        model_target, model_helper = model_row[13:15]
        model_enters, model_leaves, model_qpc, model_internal = model_row[15:19]
        expected_last, expected_state_value, expected_qpc, expected_internal = expected_state(case)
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
            and all(esi == 0 for esi in original_result["helper_esi"])
            and original_result["enter_stubs"] == 1
            and original_result["leave_stubs"] == 1
            and original_result["enter_stubs"] == model_enters
            and original_result["leave_stubs"] == model_leaves
            and original_result["qpc_stubs"] == expected_qpc
            and original_result["internal_calls"] == expected_internal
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
                "qpc": qpc,
                "baseline": baseline,
                "divisor": divisor,
            },
            "original": original_result,
            "compiled": {
                "last": model_last,
                "state": model_state,
                "targetSeen": bool(model_target),
                "helperSeen": bool(model_helper),
                "enterStubs": model_enters,
                "leaveStubs": model_leaves,
                "qpcStubs": model_qpc,
                "internalCalls": model_internal,
                "input_match": input_match,
            },
            "expected": {
                "last": expected_last,
                "state": expected_state_value,
                "qpcStubs": expected_qpc,
                "internalCalls": expected_internal,
            },
            "match": match,
        })
    result = {
        "scope": "callback-1 numeric message 0x201 only, record index 0, helper mode 1, global QPC-disable byte=1; controlled QPC/baseline/divisor and original internal division helper; nonzero divisor and signed-32-bit quotient only",
        "cases": comparisons,
        "all_match": all(item["match"] for item in comparisons),
        "expected_esp": EXPECTED_ESP,
        "comparison": "exact input rows, final last/state, target/helper visitation, ESI=0, enter/leave/QPC/internal stub counts, sentinel EIP, and balanced final ESP",
    }
    Path(args.output).write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps({"all_match": result["all_match"], "cases": len(comparisons), "output": args.output}, sort_keys=True))
    return 0 if result["all_match"] else 1


if __name__ == "__main__":
    sys.exit(main())
