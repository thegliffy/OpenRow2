#!/usr/bin/env python3
"""Bounded internal signed 64-bit timing division differential proof.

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
    UC_X86_REG_EDX,
    UC_X86_REG_EIP,
    UC_X86_REG_ESP,
)

# signed numerator, signed divisor
CASES = [
    (1000, 10),
    (-1000, 10),
    (1000, -10),
    (-1000, -10),
    (4294967296, 16),
    (4294967296, 4294967296),
]

ENTRY = 0x00CB2720
SENTINEL = 0x30000000
STACK = 0x10000000
STACK_TOP = 0x10018000
EXPECTED_ESP = STACK_TOP + 20
MASK64 = (1 << 64) - 1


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
    numerator, divisor = case
    if divisor == 0:
        raise ValueError("zero divisor is outside the bounded proof")
    numerator_u = numerator & MASK64
    divisor_u = divisor & MASK64
    data = Path(pe_path).read_bytes()
    image_base, sections = pe_layout(data)
    uc = Uc(UC_ARCH_X86, UC_MODE_32)
    for name, rva, virtual_size, raw_offset, raw_size in sections:
        preferred = image_base + rva
        mapping_size = align_page(max(virtual_size, raw_size))
        uc.mem_map(preferred, mapping_size, UC_PROT_ALL)
        uc.mem_write(preferred, data[raw_offset:raw_offset + raw_size])

    uc.mem_map(STACK, 0x20000, UC_PROT_ALL)
    uc.reg_write(UC_X86_REG_ESP, STACK_TOP)
    uc.mem_write(
        STACK_TOP,
        struct.pack(
            "<IIIII",
            SENTINEL,
            numerator_u & 0xFFFFFFFF,
            (numerator_u >> 32) & 0xFFFFFFFF,
            divisor_u & 0xFFFFFFFF,
            (divisor_u >> 32) & 0xFFFFFFFF,
        ),
    )

    instruction_count = 0

    def hook(uc, address, size, user_data):
        nonlocal instruction_count
        instruction_count += 1
        if address == SENTINEL:
            uc.emu_stop()

    uc.hook_add(UC_HOOK_CODE, hook)
    uc.emu_start(ENTRY, SENTINEL, count=2000)
    quotient = (uc.reg_read(UC_X86_REG_EDX) << 32) | uc.reg_read(UC_X86_REG_EAX)
    return {
        "numerator": numerator_u,
        "divisor": divisor_u,
        "quotient": quotient,
        "eip": uc.reg_read(UC_X86_REG_EIP),
        "esp": uc.reg_read(UC_X86_REG_ESP),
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
        if len(fields) == 6:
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


def expected_quotient(case):
    numerator, divisor = case
    if divisor == 0:
        raise ValueError("zero divisor is outside the bounded proof")
    quotient = abs(numerator) // abs(divisor)
    if (numerator < 0) != (divisor < 0):
        quotient = -quotient
    return quotient & MASK64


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
        numerator, divisor = case
        numerator_u = numerator & MASK64
        divisor_u = divisor & MASK64
        input_match = model_row[:4] == [
            numerator_u & 0xFFFFFFFF,
            (numerator_u >> 32) & 0xFFFFFFFF,
            divisor_u & 0xFFFFFFFF,
            (divisor_u >> 32) & 0xFFFFFFFF,
        ]
        model_quotient = (model_row[5] << 32) | model_row[4]
        expected = expected_quotient(case)
        match = (
            input_match
            and original_result["quotient"] == expected
            and original_result["quotient"] == model_quotient
            and original_result["eip"] == SENTINEL
            and original_result["esp"] == EXPECTED_ESP
        )
        comparisons.append({
            "case": {
                "numerator": numerator,
                "divisor": divisor,
                "numeratorLow": numerator_u & 0xFFFFFFFF,
                "numeratorHigh": (numerator_u >> 32) & 0xFFFFFFFF,
                "divisorLow": divisor_u & 0xFFFFFFFF,
                "divisorHigh": (divisor_u >> 32) & 0xFFFFFFFF,
            },
            "original": original_result,
            "compiled": {
                "numeratorLow": model_row[0],
                "numeratorHigh": model_row[1],
                "divisorLow": model_row[2],
                "divisorHigh": model_row[3],
                "quotientLow": model_row[4],
                "quotientHigh": model_row[5],
                "quotient": model_quotient,
                "input_match": input_match,
            },
            "expectedQuotient": expected,
            "match": match,
        })
    result = {
        "scope": "internal helper 0x00cb2720 with nonzero signed 64-bit numerator/divisor; 64-bit divisor path limited to quotients fitting 32 bits; zero divisors, overflow, and INT64_MIN excluded",
        "cases": comparisons,
        "all_match": all(item["match"] for item in comparisons),
        "expected_esp": EXPECTED_ESP,
        "comparison": "exact input rows, expected and compiled quotient high/low, sentinel EIP, and final ESP",
    }
    Path(args.output).write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps({"all_match": result["all_match"], "cases": len(comparisons), "output": args.output}))
    return 0 if result["all_match"] else 1


if __name__ == "__main__":
    sys.exit(main())
