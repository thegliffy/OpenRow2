#!/usr/bin/env python3
"""Bounded callback-0 numeric 0x104/0x105 alias differential proof.

Run on glifftop with its scratch Unicorn Python. The original PE and compiled
model stay on glifftop; only text sources and evidence are committed.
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

# message, wParam, lParam, initial counter, negative GetAsyncKeyState result
CASES = [
    (0x104, 0x12345678, 0x001D0000, 0, 0),
    (0x105, 0x00000000, 0x001D0000, 0, 0),
    (0x104, 0x12345678, 0x001D0000, 0, 1),
    (0x104, 0x00000000, 0x00010000, 0, 0),
    (0x104, 0x00000000, 0x011D0000, 0, 0),
    (0x104, 0x00000000, 0x001D1234, 31, 0),
    (0x104, 0x00000000, 0x00010000, 31, 0),
    (0x104, 0x00000000, 0x01FF0000, 0, 0),
    (0x104, 0x00000000, 0x00000000, 0, 0),
    (0x105, 0x00000000, 0x001D0000, 31, 1),
    (0x105, 0x00000000, 0x011D0000, 31, 1),
    (0x105, 0x00000000, 0x001D0000, 0, 1),
]

ENTRY = 0x00C10CD0
DOWN_TARGET = 0x00C10D0D
UP_TARGET = 0x00C10D2F
HELPER = 0x00C10B10
SENTINEL = 0x30000000
GUARD = 0x0252A54E
DOWN_COUNTER = 0x0252A574
UP_COUNTER = 0x0252A57C
DOWN_RECORDS = 0x02348A80
UP_RECORDS = 0x02348980
IAT_KEY_STATE = 0x00DB82D0
STUB_KEY_STATE = 0x20000000
STACK = 0x10000000
STACK_TOP = 0x10018000
JUMP_TABLE = 0x00C10D68
BYTE_TABLE = 0x00C10D78
BYTE_TABLE_SIZE = 255
EXPECTED_ESP = STACK_TOP + 4


def align_page(value):
    return (value + 0xFFF) & ~0xFFF


def pe_layout(data):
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


def read_virtual(data, image_base, sections, address, size):
    for _, rva, _, raw_offset, raw_size in sections:
        preferred = image_base + rva
        if preferred <= address and address + size <= preferred + raw_size:
            offset = raw_offset + address - preferred
            return data[offset:offset + size]
    raise ValueError(f"virtual address {address:#x} is not file-backed")


def dispatch_evidence(pe_path):
    data = Path(pe_path).read_bytes()
    image_base, sections = pe_layout(data)
    jump = read_virtual(data, image_base, sections, JUMP_TABLE, 16)
    expected_jump = struct.pack("<IIII", 0x00C10D61, DOWN_TARGET, UP_TARGET, 0x00C10D2D)
    if jump != expected_jump:
        raise RuntimeError(f"unexpected callback-0 jump table: {jump.hex()}")
    table = read_virtual(data, image_base, sections, BYTE_TABLE, BYTE_TABLE_SIZE)
    expected_entries = {
        0x00C: 3,
        0x00D: 3,
        0x010: 3,
        0x011: 3,
        0x100: 1,
        0x101: 2,
        0x104: 1,
        0x105: 2,
    }
    actual = {}
    for message, expected in expected_entries.items():
        value = table[message - 7]
        if value != expected:
            raise RuntimeError(
                f"unexpected byte-table entry for {message:#x}: {value:#x} != {expected:#x}"
            )
        actual[hex(message)] = value
    return {
        "jump_table": [0x00C10D61, DOWN_TARGET, UP_TARGET, 0x00C10D2D],
        "byte_entries": actual,
    }


def emulate_original(pe_path, case):
    message, wparam, lparam, initial, negative = case
    if message not in (0x100, 0x101, 0x104, 0x105):
        raise ValueError(f"case outside the bounded callback-0 messages: {message:#x}")
    down = message in (0x100, 0x104)
    counter_address = DOWN_COUNTER if down else UP_COUNTER
    records = DOWN_RECORDS if down else UP_RECORDS
    record_address = records + initial * 8
    data = Path(pe_path).read_bytes()
    image_base, sections = pe_layout(data)
    uc = Uc(UC_ARCH_X86, UC_MODE_32)
    for _, rva, virtual_size, raw_offset, raw_size in sections:
        preferred = image_base + rva
        uc.mem_map(preferred, align_page(max(virtual_size, raw_size)), UC_PROT_ALL)
        uc.mem_write(preferred, data[raw_offset:raw_offset + raw_size])

    # mov ax, imm16 ; ret 4: GetAsyncKeyState is stdcall on i386.
    ax = 0x8000 if negative else 0
    uc.mem_map(0x20000000, 0x1000, UC_PROT_ALL)
    uc.mem_write(STUB_KEY_STATE, b"\x66\xb8" + struct.pack("<H", ax) + b"\xc2\x04\x00")
    uc.mem_write(IAT_KEY_STATE, struct.pack("<I", STUB_KEY_STATE))
    uc.mem_map(STACK, 0x20000, UC_PROT_ALL)
    uc.reg_write(UC_X86_REG_ESP, STACK_TOP)
    uc.mem_write(
        STACK_TOP,
        struct.pack("<IIIII", SENTINEL, message, wparam, lparam, 0),
    )
    uc.mem_write(GUARD, b"\x01")
    uc.mem_write(DOWN_COUNTER, struct.pack("<I", initial))
    uc.mem_write(UP_COUNTER, struct.pack("<I", initial))
    uc.mem_write(record_address, struct.pack("<I", 0))
    uc.mem_write(record_address + 4, b"\x00")

    target_address = None
    helper_calls = 0
    key_state_calls = 0

    def hook(uc, address, size, user_data):
        nonlocal target_address, helper_calls, key_state_calls
        if address in (DOWN_TARGET, UP_TARGET):
            target_address = address
        if address == HELPER:
            helper_calls += 1
        if address == STUB_KEY_STATE:
            key_state_calls += 1
        if address == SENTINEL:
            uc.emu_stop()

    uc.hook_add(UC_HOOK_CODE, hook)
    uc.emu_start(ENTRY, SENTINEL, count=1000)

    counter = struct.unpack("<I", uc.mem_read(counter_address, 4))[0]
    record_dword = struct.unpack("<I", uc.mem_read(record_address, 4))[0]
    record_byte = uc.mem_read(record_address + 4, 1)[0]
    eip = uc.reg_read(UC_X86_REG_EIP)
    esp = uc.reg_read(UC_X86_REG_ESP)
    if eip != SENTINEL:
        raise RuntimeError(f"original callback did not return to sentinel: eip={eip:#x}")
    if esp != EXPECTED_ESP:
        raise RuntimeError(f"original callback left an unbalanced stack: esp={esp:#x}")
    return {
        "counter": counter,
        "record_dword": record_dword,
        "record_byte": record_byte,
        "target_address": target_address,
        "helper_calls": helper_calls,
        "key_state_calls": key_state_calls,
        "eip": eip,
        "esp": esp,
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
        if len(fields) == 12:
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
    message, _, lparam, initial, negative = case
    down = message in (0x100, 0x104)
    key = ((lparam >> 16) & 0xFF) + (0x80 if ((lparam >> 16) & 0x100) else 0)
    if down:
        api = 1 if key == 0x1D else 0
        helper = not (key == 0x1D and negative)
        if helper:
            counter = 0 if initial == 31 else (initial + 1) & 0xFFFFFFFF
            record = key & 0xFF
            record_byte = 1
        else:
            counter = initial
            record = 0
            record_byte = 0
        target = DOWN_TARGET
    else:
        api = 0
        helper = False
        counter = 0 if initial == 31 else (initial + 1) & 0xFFFFFFFF
        record = key & 0xFF
        record_byte = 1
        target = UP_TARGET
    return {
        "key": key,
        "api": api,
        "helper": int(helper),
        "counter": counter,
        "record": record,
        "record_byte": record_byte,
        "target": target,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--pe", required=True)
    parser.add_argument("--model-exe", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    if not Path(args.model_exe).is_file():
        raise SystemExit(f"compiled model is missing: {args.model_exe}")

    dispatch = dispatch_evidence(args.pe)
    original = [emulate_original(args.pe, case) for case in CASES]
    compiled = run_compiled_model(args.model_exe)
    comparisons = []
    for case, original_result, model_row in zip(CASES, original, compiled):
        message, wparam, lparam, initial, negative = case
        model_key, model_api, model_helper, model_counter, model_record, model_byte, model_target = model_row[5:]
        expected = expected_state(case)
        match = (
            model_row[:5] == list(case)
            and model_key == expected["key"]
            and original_result["counter"] == expected["counter"]
            and original_result["record_dword"] == expected["record"]
            and original_result["record_byte"] == expected["record_byte"]
            and original_result["helper_calls"] == expected["helper"]
            and original_result["key_state_calls"] == expected["api"]
            and original_result["target_address"] == expected["target"]
            and original_result["counter"] == model_counter
            and original_result["record_dword"] == model_record
            and original_result["record_byte"] == model_byte
            and original_result["helper_calls"] == model_helper
            and original_result["key_state_calls"] == model_api
            and original_result["target_address"] == model_target
            and original_result["eip"] == SENTINEL
            and original_result["esp"] == EXPECTED_ESP
        )
        comparisons.append({
            "case": {
                "message": message,
                "wParam": wparam,
                "lParam": lparam,
                "initialCounter": initial,
                "negativeKeyState": negative,
            },
            "original": original_result,
            "compiled": {
                "key": model_key,
                "keyStateCalls": model_api,
                "helperCalls": model_helper,
                "counter": model_counter,
                "recordDword": model_record,
                "recordByte": model_byte,
                "target": model_target,
            },
            "expected": expected,
            "match": match,
        })
    result = {
        "scope": "callback-0 numeric messages 0x104/0x105 only; aliases of the 0x100/0x101 paths; dispatch-default, other messages, caller identity, real key-state API internals, and authoritative names excluded",
        "originalEntry": ENTRY,
        "downTarget": DOWN_TARGET,
        "upTarget": UP_TARGET,
        "helper": HELPER,
        "keyStateIat": IAT_KEY_STATE,
        "dispatch": dispatch,
        "cases": comparisons,
        "all_match": all(item["match"] for item in comparisons),
        "expected_esp": EXPECTED_ESP,
    }
    Path(args.output).write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps({"all_match": result["all_match"], "cases": len(comparisons), "output": args.output}, sort_keys=True))
    return 0 if result["all_match"] else 1


if __name__ == "__main__":
    sys.exit(main())
