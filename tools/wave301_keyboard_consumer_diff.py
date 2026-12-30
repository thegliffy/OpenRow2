#!/usr/bin/env python3
"""Bounded original-PE differential for the keyboard down-record consumer."""
import argparse
import hashlib
import json
from pathlib import Path
import struct

from wave301_generate_keyboard_consumer_cases import validate_spec

from pe_differential_common import (
    map_pe,
    parse_hex_rows,
    pe_layout,
    read_verified_pe,
    run_wine,
    verify_pe_sha256,
)

PE_SHA256 = "a30f44419b81284b049120648730528da18ca10fe57e39c910c2061856cf69b0"
ENTRY = 0x00C11710
MAPPER = 0x00C10B80
DOWN_READ = 0x0252A570
UP_READ = 0x0252A578
CLEAR_FLAG = 0x0252A54F
HELD_BASE = 0x02348B80
HELD_BYTES = 0x0C00
DOWN_RECORDS = 0x02348A80
UP_RECORDS = 0x02348980
DOWN_COUNTER = 0x0252A574
UP_COUNTER = 0x0252A57C
INPUT_GUARD = 0x0252A54E
UNRELATED = 0x0252A590
RECORD_COUNT = 32
RECORD_BYTES = RECORD_COUNT * 8
UNRELATED_BYTES = 16
INPUT_STATE_BYTES = 537
STATE_BYTES = INPUT_STATE_BYTES + 4 + 4 + 1 + HELD_BYTES
MASK32 = 0xFFFFFFFF
UNUSED_MAPPER_VALUE = 0xFFFFFFFF
STACK_BASE = 0x10000000
STACK_TOP = STACK_BASE + 0x18000
RETURN_SENTINEL = 0x30000000
EXPECTED_ESP = STACK_TOP + 4

FIELD_NAMES = [
    "case", "initialDownRead", "finalDownRead", "downCounter",
    "initialUpRead", "finalUpRead", "upCounter", "clearFlag", "invalid",
    "mapperCalls",
] + [f"mapperKey{index}" for index in range(RECORD_COUNT)] + [
    f"mapperFlag{index}" for index in range(RECORD_COUNT)
]
NUMERIC_FIELDS = len(FIELD_NAMES)
ROW_COLUMNS = NUMERIC_FIELDS + 1


def input_state_bytes(case):
    down_records = bytearray([case["downRecordByte"]]) * RECORD_BYTES
    up_records = bytearray([case["upRecordByte"]]) * RECORD_BYTES
    for index in range(RECORD_COUNT):
        offset = index * 8
        struct.pack_into("<I", down_records, offset, case["keys"][index] & MASK32)
        down_records[offset + 4] = case["flags"][index]
        down_records[offset + 5] = 0x5A
    return b"".join((
        struct.pack("<I", case["downCounter"]),
        struct.pack("<I", case["upCounter"]),
        b"\x01",
        bytes(down_records),
        bytes(up_records),
        bytes([case["unrelatedByte"]]) * UNRELATED_BYTES,
    ))


def consumer_state_bytes(case, input_bytes, held_byte=None, clear_flag=None,
                         down_read=None, up_read=None):
    if held_byte is None:
        held_byte = case["heldByte"]
    if clear_flag is None:
        clear_flag = case["clearFlag"]
    if down_read is None:
        down_read = case["downRead"]
    if up_read is None:
        up_read = case["upRead"]
    return b"".join((
        input_bytes,
        struct.pack("<I", down_read),
        struct.pack("<I", up_read),
        bytes([clear_flag]),
        bytes([held_byte]) * HELD_BYTES,
    ))


def write_initial_state(uc, case):
    input_bytes = input_state_bytes(case)
    uc.mem_write(DOWN_COUNTER, input_bytes[0:4])
    uc.mem_write(UP_COUNTER, input_bytes[4:8])
    uc.mem_write(INPUT_GUARD, input_bytes[8:9])
    uc.mem_write(DOWN_RECORDS, input_bytes[9:9 + RECORD_BYTES])
    uc.mem_write(UP_RECORDS, input_bytes[9 + RECORD_BYTES:9 + 2 * RECORD_BYTES])
    uc.mem_write(UNRELATED, input_bytes[9 + 2 * RECORD_BYTES:])
    uc.mem_write(DOWN_READ, struct.pack("<I", case["downRead"]))
    uc.mem_write(UP_READ, struct.pack("<I", case["upRead"]))
    uc.mem_write(CLEAR_FLAG, bytes([case["clearFlag"]]))
    uc.mem_write(HELD_BASE, bytes([case["heldByte"]]) * HELD_BYTES)


def final_state_bytes(uc):
    input_bytes = b"".join((
        uc.mem_read(DOWN_COUNTER, 4),
        uc.mem_read(UP_COUNTER, 4),
        uc.mem_read(INPUT_GUARD, 1),
        uc.mem_read(DOWN_RECORDS, RECORD_BYTES),
        uc.mem_read(UP_RECORDS, RECORD_BYTES),
        uc.mem_read(UNRELATED, UNRELATED_BYTES),
    ))
    return b"".join((
        input_bytes,
        uc.mem_read(DOWN_READ, 4),
        uc.mem_read(UP_READ, 4),
        uc.mem_read(CLEAR_FLAG, 1),
        uc.mem_read(HELD_BASE, HELD_BYTES),
    ))


def mapper_stub(value):
    """Controlled mapper return; the original caller removes both arguments."""
    return b"\xb8" + struct.pack("<I", value & MASK32) + b"\xc3"


def run_original(case, index, data, image_base, sections):
    from unicorn import Uc, UcError, UC_ARCH_X86, UC_MODE_32, UC_PROT_ALL, UC_HOOK_CODE
    from unicorn.x86_const import UC_X86_REG_EIP, UC_X86_REG_ESP

    uc = Uc(UC_ARCH_X86, UC_MODE_32)
    map_pe(uc, data, image_base, sections, UC_PROT_ALL)
    uc.mem_map(STACK_BASE, 0x20000, UC_PROT_ALL)
    uc.mem_map(RETURN_SENTINEL & ~0xFFF, 0x1000, UC_PROT_ALL)
    uc.mem_write(RETURN_SENTINEL, b"\xc3")
    write_initial_state(uc, case)
    # The mapper is controlled, not reconstructed in this wave. The caller
    # executes add $8,%esp after the direct call, so the stub must use ret.
    uc.mem_write(MAPPER, mapper_stub(0x12345678))
    calls = []

    def hook_code(_uc, address, _size, _user_data):
        if address == MAPPER:
            esp = _uc.reg_read(UC_X86_REG_ESP)
            args = struct.unpack("<2I", _uc.mem_read(esp + 4, 8))
            calls.append(args)

    uc.hook_add(UC_HOOK_CODE, hook_code)
    uc.mem_write(STACK_TOP, struct.pack("<I", RETURN_SENTINEL))
    uc.reg_write(UC_X86_REG_ESP, STACK_TOP)
    try:
        uc.emu_start(ENTRY, RETURN_SENTINEL, count=100000)
    except UcError as error:
        raise RuntimeError(f"original consumer emulation failed for {case['name']}: {error}") from error
    eip = uc.reg_read(UC_X86_REG_EIP)
    esp = uc.reg_read(UC_X86_REG_ESP)
    if eip != RETURN_SENTINEL or esp != EXPECTED_ESP:
        raise RuntimeError(
            f"consumer did not return cleanly for {case['name']}: eip={eip:#x}, esp={esp:#x}"
        )
    state = final_state_bytes(uc)
    final_down = struct.unpack("<I", uc.mem_read(DOWN_READ, 4))[0]
    final_up = struct.unpack("<I", uc.mem_read(UP_READ, 4))[0]
    clear_flag = uc.mem_read(CLEAR_FLAG, 1)[0]
    keys = [UNUSED_MAPPER_VALUE] * RECORD_COUNT
    flags = [UNUSED_MAPPER_VALUE] * RECORD_COUNT
    for call_index, (key, flag) in enumerate(calls[:RECORD_COUNT]):
        keys[call_index] = key
        flags[call_index] = flag
    numbers = [
        index, case["downRead"], final_down, case["downCounter"],
        case["upRead"], final_up, case["upCounter"], clear_flag, 0, len(calls),
        *keys, *flags,
    ]
    return {
        "name": case["name"], "numbers": numbers, "state": state,
        "state_hex": state.hex(), "eip": eip, "esp": esp,
        "mapper_calls": calls,
    }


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
        for field, (expected, actual) in enumerate(zip(original_numbers, numbers)):
            if expected != actual:
                mismatches.append(
                    f"field {field} ({FIELD_NAMES[field]}): "
                    f"original={expected:#x}, model={actual:#x}"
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
                             else model_path.parent / "wave301_keyboard_consumer_cases_generated.h")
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
    rows = parse_hex_rows(completed.stdout, ROW_COLUMNS, STATE_BYTES)
    if len(rows) != len(originals):
        raise RuntimeError(f"model emitted {len(rows)} rows, expected {len(originals)}")
    mismatches = []
    model_rows = []
    for original, (numbers, state) in zip(originals, rows):
        model_rows.append({
            "numbers": numbers, "state_hex": state.hex(),
            "state_sha256": hashlib.sha256(state).hexdigest(),
        })
        mismatches.extend(compare_row(original, numbers))
        if original["state"] != state:
            mismatches.append(f"case {original['name']}: consumer state mismatch")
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
        "scope": "keyboard down-record consumer 0x00c11710 only; controlled mapper 0x00c10b80",
        "up_loop": "excluded; fixtures require upRead == upCounter",
        "cases": len(originals),
        "numeric_fields": NUMERIC_FIELDS,
        "state_bytes": STATE_BYTES,
        "all_match": not mismatches,
        "mismatches": mismatches,
        "original": [
            {key: value for key, value in original.items() if key != "state"}
            for original in originals
        ],
        "model": model_rows,
    }
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(proof, indent=2, sort_keys=True) + "\n")
    print(json.dumps({"cases": len(originals), "all_match": not mismatches,
                      "mismatches": len(mismatches), "state_bytes": STATE_BYTES},
                     sort_keys=True))
    if mismatches:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
