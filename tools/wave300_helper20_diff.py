#!/usr/bin/env python3
"""Bounded original-PE differential for the 0x00bf9f20 PostMessageW wrapper."""
import argparse
import hashlib
import json
from pathlib import Path
import struct

from wave300_generate_helper20_cases import validate_spec

from pe_differential_common import (
    map_pe,
    parse_hex_rows,
    pe_layout,
    read_verified_pe,
    run_wine,
    verify_pe_sha256,
)

PE_SHA256 = "a30f44419b81284b049120648730528da18ca10fe57e39c910c2061856cf69b0"
HELPER_20 = 0x00BF9F20
POST_MESSAGE_IAT = 0x00DB828C
HELPER_GLOBAL = 0x0252A410
PARAM_COUNT = 4
MASK32 = 0xFFFFFFFF
STACK_BASE = 0x04000000
STACK_TOP = STACK_BASE + 0x1000
STUB_BASE = 0x04100000
RETURN_SENTINEL = 0x04200000
EXPECTED_ESP = STACK_TOP + 4
FIELD_NAMES = [
    "case", "globalValue", "postMessageResult", "argument0", "argument1",
    "argument2", "argument3", "callCount",
]
NUMERIC_FIELDS = len(FIELD_NAMES)
ROW_COLUMNS = NUMERIC_FIELDS


def mov_eax_ret(value):
    return b"\xb8" + struct.pack("<I", value & MASK32) + b"\xc2\x10\x00"


def run_original(case, index, data, image_base, sections):
    from unicorn import Uc, UcError, UC_ARCH_X86, UC_MODE_32, UC_PROT_ALL, UC_HOOK_CODE
    from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_EIP, UC_X86_REG_ESP

    uc = Uc(UC_ARCH_X86, UC_MODE_32)
    map_pe(uc, data, image_base, sections, UC_PROT_ALL)
    uc.mem_map(STACK_BASE, 0x2000, UC_PROT_ALL)
    uc.mem_map(STUB_BASE, 0x1000, UC_PROT_ALL)
    uc.mem_map(RETURN_SENTINEL & ~0xFFF, 0x1000, UC_PROT_ALL)
    uc.mem_write(RETURN_SENTINEL, b"\xc3")
    global_value = case["globalValue"] & MASK32
    post_message_result = case["postMessageResult"] & MASK32
    uc.mem_write(HELPER_GLOBAL, struct.pack("<I", global_value))
    uc.mem_write(STUB_BASE, mov_eax_ret(post_message_result))
    uc.mem_write(POST_MESSAGE_IAT, struct.pack("<I", STUB_BASE))
    # The helper's return address is at STACK_TOP; its four pushed arguments
    # are consumed by the controlled stdcall stub before the helper returns.
    uc.mem_write(STACK_TOP, struct.pack("<I", RETURN_SENTINEL))
    uc.reg_write(UC_X86_REG_ESP, STACK_TOP)
    calls = []

    def hook_code(_uc, address, _size, _user_data):
        if address == STUB_BASE:
            esp = _uc.reg_read(UC_X86_REG_ESP)
            args = struct.unpack("<4I", _uc.mem_read(esp + 4, 16))
            calls.append(args)

    uc.hook_add(UC_HOOK_CODE, hook_code)
    try:
        uc.emu_start(HELPER_20, RETURN_SENTINEL, count=100)
    except UcError as error:
        raise RuntimeError(f"original helper emulation failed for {case['name']}: {error}") from error
    eip = uc.reg_read(UC_X86_REG_EIP)
    esp = uc.reg_read(UC_X86_REG_ESP)
    if eip != RETURN_SENTINEL or esp != EXPECTED_ESP:
        raise RuntimeError(
            f"helper did not return cleanly for {case['name']}: eip={eip:#x}, esp={esp:#x}"
        )
    result = uc.reg_read(UC_X86_REG_EAX)
    if len(calls) != 1:
        raise RuntimeError(f"expected one PostMessageW call for {case['name']}, got {len(calls)}")
    numbers = [index, global_value, result, *calls[0], len(calls)]
    return {"name": case["name"], "numbers": numbers, "eip": eip, "esp": esp}


def compare_row(original, numbers):
    mismatches = []
    original_numbers = original["numbers"]
    if len(original_numbers) != NUMERIC_FIELDS:
        mismatches.append(
            f"expected {NUMERIC_FIELDS} original numeric fields, got {len(original_numbers)}"
        )
    if len(numbers) != NUMERIC_FIELDS:
        mismatches.append(f"expected {NUMERIC_FIELDS} numeric fields, got {len(numbers)}")
    if len(original_numbers) == NUMERIC_FIELDS and len(numbers) == NUMERIC_FIELDS:
        for index, (expected, actual) in enumerate(zip(original_numbers, numbers)):
            if expected != actual:
                name = FIELD_NAMES[index]
                mismatches.append(
                    f"field {index} ({name}): original={expected:#x}, model={actual:#x}"
                )
    return mismatches


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--pe", required=True)
    parser.add_argument("--spec", required=True)
    parser.add_argument("--model-exe", required=True)
    parser.add_argument("--model-source")
    parser.add_argument("--generated-header")
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    spec_path = Path(args.spec)
    spec_bytes = spec_path.read_bytes()
    spec = validate_spec(json.loads(spec_bytes))
    model_path = Path(args.model_exe)
    if not model_path.is_file():
        raise RuntimeError(f"model executable not found: {model_path}")
    model_source_path = Path(args.model_source) if args.model_source else model_path.with_suffix(".c")
    generated_header_path = (Path(args.generated_header) if args.generated_header
                             else model_path.parent / "wave300_helper20_cases_generated.h")
    if not model_source_path.is_file():
        raise RuntimeError(f"model source not found: {model_source_path}")
    if not generated_header_path.is_file():
        raise RuntimeError(f"generated header not found: {generated_header_path}")
    pe_hash = verify_pe_sha256(args.pe, PE_SHA256)
    data = read_verified_pe(args.pe)
    image_base, sections = pe_layout(data)
    originals = [run_original(case, index, data, image_base, sections)
                 for index, case in enumerate(spec["cases"])]
    completed = run_wine(model_path)
    if completed.returncode != 0:
        raise RuntimeError(f"Wine model failed: {completed.stderr}\n{completed.stdout}")
    rows = parse_hex_rows(completed.stdout, ROW_COLUMNS)
    if len(rows) != len(originals):
        raise RuntimeError(f"model emitted {len(rows)} rows, expected {len(originals)}")
    mismatches = []
    model_rows = []
    for original, numbers in zip(originals, rows):
        model_rows.append({"numbers": numbers})
        mismatches.extend(compare_row(original, numbers))
    proof = {
        "pe": args.pe,
        "pe_sha256": pe_hash,
        "spec": str(spec_path),
        "spec_sha256": hashlib.sha256(spec_bytes).hexdigest(),
        "model_exe_sha256": hashlib.sha256(model_path.read_bytes()).hexdigest(),
        "model_source": str(model_source_path),
        "model_source_sha256": hashlib.sha256(model_source_path.read_bytes()).hexdigest(),
        "generated_header": str(generated_header_path),
        "generated_header_sha256": hashlib.sha256(generated_header_path.read_bytes()).hexdigest(),
        "harness": str(Path(__file__).resolve()),
        "harness_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "run": {"host": "glifftop", "python": "audit-venv"},
        "scope": "0x00bf9f20 PostMessageW wrapper only; 0x00bf9f50 remains opaque",
        "cases": len(originals),
        "all_match": not mismatches,
        "mismatches": mismatches,
        "original": originals,
        "model": model_rows,
    }
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(proof, indent=2, sort_keys=True) + "\n")
    print(json.dumps({"cases": len(originals), "all_match": not mismatches,
                      "mismatches": len(mismatches)}, sort_keys=True))
    if mismatches:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
