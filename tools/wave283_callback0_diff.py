#!/usr/bin/env python3
"""Bounded callback-0 keyboard message differential proof.

Run on glifftop with its scratch Unicorn Python.  The original PE stays on
 glifftop; only text model/harness/evidence files are candidates for GitHub.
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
    (0x100, 0x12345678, 0x001D0000, 0, 0),
    (0x100, 0x12345678, 0x001D0000, 0, 1),
    (0x100, 0x00000000, 0x00010000, 0, 0),
    (0x100, 0x00000000, 0x011D0000, 0, 0),
    (0x100, 0x00000000, 0x001D1234, 31, 0),
    (0x100, 0x00000000, 0x00010000, 31, 0),
    (0x100, 0x00000000, 0x01FF0000, 0, 0),
    (0x100, 0x00000000, 0x00000000, 0, 0),
    (0x101, 0x00000000, 0x001D0000, 0, 0),
    (0x101, 0x00000000, 0x011D0000, 31, 1),
    (0x101, 0x00000000, 0x001D0000, 0, 1),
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


def align_page(value):
    return (value + 0xFFF) & ~0xFFF


def pe_sections(data):
    pe = struct.unpack_from("<I", data, 0x3C)[0]
    opt = pe + 24
    count = struct.unpack_from("<H", data, pe + 6)[0]
    table = opt + struct.unpack_from("<H", data, pe + 20)[0]
    result = []
    for index in range(count):
        offset = table + 40 * index
        name = data[offset:offset + 8].rstrip(b"\0")
        virtual_size, rva, raw_size, raw_offset = struct.unpack_from(
            "<IIII", data, offset + 8
        )
        result.append((name, rva, virtual_size, raw_offset, raw_size))
    return result


def emulate_original(pe_path, case):
    message, wparam, lparam, initial, negative = case
    data = Path(pe_path).read_bytes()
    uc = Uc(UC_ARCH_X86, UC_MODE_32)
    for name, rva, virtual_size, raw_offset, raw_size in pe_sections(data):
        if name not in (b".text", b".rdata", b".data"):
            continue
        preferred = 0x00400000 + rva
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

    target_seen = False
    helper_calls = 0
    key_state_calls = 0

    def hook(uc, address, size, user_data):
        nonlocal target_seen, helper_calls, key_state_calls
        if address in (DOWN_TARGET, UP_TARGET):
            target_seen = True
        if address == HELPER:
            helper_calls += 1
        if address == STUB_KEY_STATE:
            key_state_calls += 1
        if address == SENTINEL:
            uc.emu_stop()

    uc.hook_add(UC_HOOK_CODE, hook)
    uc.emu_start(ENTRY, SENTINEL, count=1000)

    down_counter = struct.unpack("<I", uc.mem_read(DOWN_COUNTER, 4))[0]
    up_counter = struct.unpack("<I", uc.mem_read(UP_COUNTER, 4))[0]
    counter = down_counter if message == 0x100 else up_counter
    records = DOWN_RECORDS if message == 0x100 else UP_RECORDS
    record_address = records + initial * 8
    record_dword = struct.unpack("<I", uc.mem_read(record_address, 4))[0]
    record_byte = uc.mem_read(record_address + 4, 1)[0]
    eip = uc.reg_read(UC_X86_REG_EIP)
    esp = uc.reg_read(UC_X86_REG_ESP)
    if eip != SENTINEL:
        raise RuntimeError(f"original callback did not return to sentinel: eip={eip:#x}")
    if esp != STACK_TOP + 4:
        raise RuntimeError(f"original callback left an unbalanced stack: esp={esp:#x}")
    return {
        "counter": counter,
        "record_dword": record_dword,
        "record_byte": record_byte,
        "target_seen": target_seen,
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
        message, wparam, lparam, initial, negative = case
        model_key, model_api, model_helper, model_counter, model_record, model_byte, model_handled = model_row[5:]
        expected_target = message in (0x100, 0x101)
        key = ((lparam >> 16) & 0xFF) + (0x80 if ((lparam >> 16) & 0x100) else 0)
        expected_api = 1 if (message == 0x100 and key == 0x1D) else 0
        expected_helper = message == 0x100 and not (
            key == 0x1D and negative
        )
        match = (
            model_row[:5] == list(case)
            and original_result["counter"] == model_counter
            and original_result["record_dword"] == model_record
            and original_result["record_byte"] == model_byte
            and original_result["target_seen"] == bool(model_handled)
            and original_result["helper_calls"] == model_helper
            and original_result["key_state_calls"] == model_api
            and original_result["target_seen"] == expected_target
            and original_result["helper_calls"] == (1 if expected_helper else 0)
            and original_result["key_state_calls"] == expected_api
            and original_result["eip"] == SENTINEL
            and original_result["esp"] == STACK_TOP + 4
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
                "handled": bool(model_handled),
            },
            "match": match,
        })
    result = {
        "scope": "callback-0 numeric messages 0x100 and 0x101 only; dispatch-default, 0x104/0x105, and caller identity excluded",
        "originalEntry": ENTRY,
        "downTarget": DOWN_TARGET,
        "upTarget": UP_TARGET,
        "helper": HELPER,
        "keyStateIat": IAT_KEY_STATE,
        "cases": comparisons,
        "all_match": all(item["match"] for item in comparisons),
    }
    Path(args.output).write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps({"all_match": result["all_match"], "cases": len(comparisons), "output": args.output}, sort_keys=True))
    return 0 if result["all_match"] else 1


if __name__ == "__main__":
    sys.exit(main())
