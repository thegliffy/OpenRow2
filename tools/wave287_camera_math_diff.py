#!/usr/bin/env python3
"""Bounded clamped camera-factor differential proof for routine 0x008a9020.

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
    UC_X86_REG_ECX,
    UC_X86_REG_EIP,
    UC_X86_REG_ESI,
    UC_X86_REG_ESP,
)

# stub, field18, camera[0x40], camera[0x3c], camera[0x38]
CASES = [
    (1500, 2.0, 1.0, 2.0, 3.0),
    (1500, 2.0, 1.0, 4.0, 5.0),
    (1000, 0.0, 1.0, 2.0, 3.0),
    (500, 0.0, 1.0, 2.0, 3.0),
    (1001, 0.0, 1.0, 2.0, 5.0),
    (999, 0.0, 1.0, 2.0, 5.0),
    (1500, 2.0, 1.0, 1.0, 3.0),
    (1500, 2.0, 1.0, 2.0, -3.0),
    (-1500, 2.0, 1.0, 2.0, 3.0),
    (2000, 0.0, 1.0, 1.0, 4.0),
    (999, -1.0, 1.0, 2.0, 3.0),
    (1001, -1.0, 1.0, 2.0, 3.0),
    (500, 0.0, 1.0, -2.0, 3.0),
    (1000, 0.0, 1.0, -2.0, 3.0),
    (1500, 2.0, 1.0, -2.0, 3.0),
    (500, 0.0, 1.0, 2.0, -3.0),
    (16777217, 0.0, 1.0, 2.0, 3.0),
    (2147483647, 0.0, 1.0, 2.0, 3.0),
    (-2147483648, 0.0, 1.0, 2.0, 3.0),
    (240489151, -3.728137731552124, -7.622714996337891, -4.229030132293701, 1.2926687002182007),
    (-1714568267, 0.8999351263046265, 2.465247631072998, 7.298195838928223, -8.054340362548828),
    (1000, 0.0, 1.0, 2.0, -3.0),
]

ENTRY = 0x008A9020
CALL_SITE = 0x008A9024
SENTINEL = 0x30000000
STACK = 0x10000000
STACK_TOP = 0x10018000
EXPECTED_ESP = STACK_TOP
STRUCT = 0x20000000
CAMERA = 0x20001000
GLOBAL_CAMERA = 0x025292F8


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


def f32(value):
    return struct.unpack("<f", struct.pack("<f", value))[0]


def float_bits(value):
    return struct.unpack("<I", struct.pack("<f", value))[0]


def expected_case(case):
    stub, field18, camera40, camera3c, camera38 = case
    if camera3c == 0.0:
        raise ValueError("zero camera divisor is outside the bounded proof")
    field18 = f32(field18)
    camera40 = f32(camera40)
    camera3c = f32(camera3c)
    camera38 = f32(camera38)
    # Unicorn's observed x87 path rounds each arithmetic step to float32.
    # The int32 stub is exact in binary64 before the division is rounded.
    quotient = f32(stub / 1000.0)
    x = f32(quotient + field18)
    diff = f32(x - camera40)
    if camera3c < 0.0:
        factor = camera38
    elif diff < 0.0:
        factor = f32(f32(0.0 / camera3c) * camera38)
    elif camera3c < diff:
        factor = camera38
    else:
        factor = f32(f32(diff / camera3c) * camera38)
    return {
        "stubBits": stub & 0xFFFFFFFF,
        "field18InputBits": float_bits(field18),
        "camera40Bits": float_bits(camera40),
        "camera3cBits": float_bits(camera3c),
        "camera38Bits": float_bits(camera38),
        "field18OutputBits": float_bits(x),
        "field18Output": x,
        "field1cBits": float_bits(factor),
        "field1c": factor,
        "ecxBits": float_bits(x),
    }


def emulate_original(pe_path, case):
    stub, field18, camera40, camera3c, camera38 = case
    if camera3c == 0.0:
        raise ValueError("zero camera divisor is outside the bounded proof")
    data = Path(pe_path).read_bytes()
    image_base, sections = pe_layout(data)
    uc = Uc(UC_ARCH_X86, UC_MODE_32)
    for name, rva, virtual_size, raw_offset, raw_size in sections:
        preferred = image_base + rva
        mapping_size = align_page(max(virtual_size, raw_size))
        uc.mem_map(preferred, mapping_size, UC_PROT_ALL)
        uc.mem_write(preferred, data[raw_offset:raw_offset + raw_size])
    # Controlled cdecl callee result: replace the 5-byte call with mov eax, imm32.
    uc.mem_write(CALL_SITE, b"\xb8" + struct.pack("<I", stub & 0xFFFFFFFF))
    uc.mem_map(STACK, 0x20000, UC_PROT_ALL)
    uc.mem_map(STRUCT, 0x3000, UC_PROT_ALL)
    uc.reg_write(UC_X86_REG_ESP, STACK_TOP - 4)
    uc.mem_write(STACK_TOP - 4, struct.pack("<I", SENTINEL))
    uc.reg_write(UC_X86_REG_ESI, STRUCT)
    uc.mem_write(STRUCT + 0x18, struct.pack("<f", f32(field18)))
    uc.mem_write(STRUCT + 0x1C, struct.pack("<f", 99.0))
    uc.mem_write(CAMERA + 0x40, struct.pack("<f", f32(camera40)))
    uc.mem_write(CAMERA + 0x3C, struct.pack("<f", f32(camera3c)))
    uc.mem_write(CAMERA + 0x38, struct.pack("<f", f32(camera38)))
    uc.mem_write(GLOBAL_CAMERA, struct.pack("<I", CAMERA))

    instruction_count = 0

    def hook(uc, address, size, user_data):
        nonlocal instruction_count
        instruction_count += 1
        if address == SENTINEL:
            uc.emu_stop()

    uc.hook_add(UC_HOOK_CODE, hook)
    uc.emu_start(ENTRY, SENTINEL, count=500)
    field18_raw = uc.mem_read(STRUCT + 0x18, 4)
    field1c_raw = uc.mem_read(STRUCT + 0x1C, 4)
    return {
        "field18Bits": struct.unpack("<I", field18_raw)[0],
        "field18": struct.unpack("<f", field18_raw)[0],
        "field1cBits": struct.unpack("<I", field1c_raw)[0],
        "field1c": struct.unpack("<f", field1c_raw)[0],
        "ecx": uc.reg_read(UC_X86_REG_ECX),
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
        if len(fields) == 8:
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
        expected = expected_case(case)
        expected_inputs = [
            expected["stubBits"],
            expected["field18InputBits"],
            expected["camera40Bits"],
            expected["camera3cBits"],
            expected["camera38Bits"],
        ]
        input_match = model_row[:5] == expected_inputs
        original_expected_match = (
            original_result["field18Bits"] == expected["field18OutputBits"]
            and original_result["field1cBits"] == expected["field1cBits"]
            and original_result["ecx"] == expected["ecxBits"]
            and original_result["eip"] == SENTINEL
            and original_result["esp"] == EXPECTED_ESP
        )
        compiled_match = (
            model_row[5] == original_result["field18Bits"]
            and model_row[6] == original_result["field1cBits"]
            and model_row[7] == original_result["ecx"]
        )
        comparisons.append({
            "case": {
                "stub": case[0],
                "field18": case[1],
                "camera40": case[2],
                "camera3c": case[3],
                "camera38": case[4],
            },
            "original": original_result,
            "compiled": {
                "stubBits": model_row[0],
                "field18InputBits": model_row[1],
                "camera40Bits": model_row[2],
                "camera3cBits": model_row[3],
                "camera38Bits": model_row[4],
                "field18OutputBits": model_row[5],
                "field1cBits": model_row[6],
                "ecxBits": model_row[7],
                "input_match": input_match,
            },
            "expected": expected,
            "original_expected_match": original_expected_match,
            "compiled_match": compiled_match,
            "match": input_match and original_expected_match and compiled_match,
        })
    result = {
        "scope": "camera-math routine 0x008a9020 through final ret 0x008a90b0 (alternate rets 0x008a9087 and 0x008a90a3) with controlled EAX result replacing callee 0xbdd2a0; nonzero finite camera[0x3c], finite inputs and intermediates only; callee internals, non-finite cases, other camera routines, and unobserved x87 stack contents excluded",
        "precision": "Unicorn-observed float32 rounding at each x87 arithmetic step; hardware 80-bit extended-precision behavior is not claimed",
        "cases": comparisons,
        "all_match": all(item["match"] for item in comparisons),
        "expected_esp": EXPECTED_ESP,
        "comparison": "exact input rows, field18/field1c float bits, Python expected float32 results, sentinel EIP, final ESP, and final ECX",
    }
    Path(args.output).write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps({"all_match": result["all_match"], "cases": len(comparisons), "output": args.output}))
    return 0 if result["all_match"] else 1


if __name__ == "__main__":
    sys.exit(main())
