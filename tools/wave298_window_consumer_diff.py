#!/usr/bin/env python3
"""Bounded post-dispatcher window-consumer PE/Wine differential."""
import argparse
import hashlib
import json
from pathlib import Path
import struct

from pe_differential_common import (
    map_pe,
    parse_hex_rows,
    pe_layout,
    read_verified_pe,
    run_wine,
    verify_pe_sha256,
)
from wave298_generate_window_consumer_cases import validate_spec as validate_consumer_spec
from unicorn import Uc, UcError, UC_ARCH_X86, UC_MODE_32, UC_PROT_ALL, UC_HOOK_CODE
from unicorn.x86_const import (
    UC_X86_REG_EAX,
    UC_X86_REG_EBP,
    UC_X86_REG_EBX,
    UC_X86_REG_ECX,
    UC_X86_REG_EDI,
    UC_X86_REG_EIP,
    UC_X86_REG_ESI,
    UC_X86_REG_ESP,
)

PE_SHA256 = "a30f44419b81284b049120648730528da18ca10fe57e39c910c2061856cf69b0"
DISPATCH_ENTRY = 0x00BFA000
STACK_BASE = 0x04000000
STACK_TOP = STACK_BASE + 0x1000
STUB_BASE = 0x04100000
RETURN_SENTINEL = 0x04200000
STUB_IMM = STUB_BASE
STUB_DEF = STUB_BASE + 0x10
STUB_FOCUS = STUB_BASE + 0x20
STUB_ASYNC = STUB_BASE + 0x30
STUB_EXTRA = STUB_BASE + 0x40
STUB_POST_MESSAGE = STUB_BASE + 0x50
HELPER_50 = 0x00BF9F50
HELPER_20 = 0x00BF9F20
HELPER20_GLOBAL = 0x0252A410
POST_MESSAGE_IAT = 0x00DB828C
FLAG_FOCUS = 0x0252A406
HWND_GLOBAL = 0x0252A414
FLAG_41C = 0x0252A41C
CALLBACK_COUNT = 0x0252A420
MASK32 = 0xFFFFFFFF
NUMERIC_FIELDS = 27
ROW_COLUMNS = 28
STATE_BYTES = 2

CALL_IMM = 1
CALL_DEF = 2
CALL_FOCUS = 3
CALL_ASYNC = 4
CALL_EXTRA = 5
CALL_HELPER_50 = 6
CALL_HELPER_20 = 7
CALL_NAMES = {
    CALL_IMM: "ImmIsUIMessageW",
    CALL_DEF: "DefWindowProcA",
    CALL_FOCUS: "SetFocus",
    CALL_ASYNC: "GetAsyncKeyState",
    CALL_EXTRA: "extra_thunk_0xccd4f8",
    CALL_HELPER_50: "opaque_helper_0xbf9f50",
    CALL_HELPER_20: "opaque_helper_0xbf9f20",
}
FIELD_NAMES = [
    "case", "message", "wParam", "lParam", "hwnd", "immResult",
    "defResult", "asyncResult", "result", "flagFocus", "flag41c",
    "callCount", "call0", "call1", "call2", "call3", "call4",
    "call5", "call6", "call7",
    "helper20_global", "post_message_result",
    "post_message_argument0", "post_message_argument1",
    "post_message_argument2", "post_message_argument3",
    "post_message_call_count",
]


def validate_spec(spec):
    return validate_consumer_spec(spec)


def mov_eax_ret(value, cleanup):
    if cleanup == 0x10:
        return b"\xb8" + struct.pack("<I", value) + b"\xc2\x10\x00"
    if cleanup == 4:
        return b"\xb8" + struct.pack("<I", value) + b"\xc2\x04\x00"
    raise ValueError("unsupported stub cleanup")


def install_stubs(uc, case):
    stubs = {
        STUB_IMM: mov_eax_ret(case["immResult"], 0x10),
        STUB_DEF: mov_eax_ret(case["defResult"], 0x10),
        STUB_FOCUS: mov_eax_ret(0, 4),
        STUB_ASYNC: mov_eax_ret(case["asyncResult"], 4),
        STUB_EXTRA: mov_eax_ret(0, 4),
        STUB_POST_MESSAGE: mov_eax_ret(case["defResult"], 0x10),
    }
    for address, code in stubs.items():
        uc.mem_write(address, code)
    uc.mem_write(HELPER_50, b"\xc3")
    for iat, stub in (
        (0x00DB8048, STUB_IMM),
        (0x00DB82CC, STUB_DEF),
        (0x00DB8280, STUB_FOCUS),
        (0x00DB82D0, STUB_ASYNC),
        (0x00DB83B4, STUB_EXTRA),
        (POST_MESSAGE_IAT, STUB_POST_MESSAGE),
    ):
        uc.mem_write(iat, struct.pack("<I", stub))


def call_map():
    return {
        STUB_IMM: CALL_IMM,
        STUB_DEF: CALL_DEF,
        STUB_FOCUS: CALL_FOCUS,
        STUB_ASYNC: CALL_ASYNC,
        STUB_EXTRA: CALL_EXTRA,
        HELPER_50: CALL_HELPER_50,
        HELPER_20: CALL_HELPER_20,
    }


def original_numbers(case, index, result, flags, calls,
                     helper_global, post_message_result, post_message_calls):
    padded = list(calls[:8]) + [0] * (8 - len(calls[:8]))
    post_message_arguments = (
        list(post_message_calls[0]) if post_message_calls else [0, 0, 0, 0]
    )
    return [
        index, case["message"], case["wParam"], case["lParam"], case["hwnd"],
        case["immResult"], case["defResult"], case["asyncResult"], result,
        flags[0], flags[1], len(calls), *padded,
        helper_global, post_message_result, *post_message_arguments,
        len(post_message_calls),
    ]


def run_original(case, index, data, image_base, sections):
    uc = Uc(UC_ARCH_X86, UC_MODE_32)
    map_pe(uc, data, image_base, sections, UC_PROT_ALL)
    uc.mem_map(STACK_BASE, 0x2000, UC_PROT_ALL)
    uc.mem_map(STUB_BASE, 0x1000, UC_PROT_ALL)
    install_stubs(uc, case)
    uc.mem_write(STACK_TOP, struct.pack(
        "<5I", RETURN_SENTINEL, case["hwnd"], case["message"],
        case["wParam"], case["lParam"],
    ))
    uc.mem_write(HWND_GLOBAL, struct.pack("<I", case["hwnd"]))
    uc.mem_write(HELPER20_GLOBAL, struct.pack("<I", case["hwnd"]))
    uc.mem_write(FLAG_FOCUS, bytes([case["initialFocusFlag"]]))
    uc.mem_write(FLAG_41C, bytes([case["initial41cFlag"]]))
    uc.mem_write(CALLBACK_COUNT, struct.pack("<I", 0))
    uc.reg_write(UC_X86_REG_ESP, STACK_TOP)
    uc.reg_write(UC_X86_REG_EBX, case["wParam"])
    uc.reg_write(UC_X86_REG_EBP, case["message"])
    uc.reg_write(UC_X86_REG_ESI, case["lParam"])
    uc.reg_write(UC_X86_REG_EDI, case["hwnd"])
    calls = []
    post_message_calls = []
    post_message_results = []
    addresses = call_map()

    def hook_code(_uc, address, _size, _user_data):
        if address in addresses:
            calls.append(addresses[address])
        if address == STUB_POST_MESSAGE:
            esp = _uc.reg_read(UC_X86_REG_ESP)
            arguments = struct.unpack("<4I", _uc.mem_read(esp + 4, 16))
            post_message_calls.append(arguments)
        if address == STUB_POST_MESSAGE + 5:
            post_message_results.append(_uc.reg_read(UC_X86_REG_EAX))

    uc.hook_add(UC_HOOK_CODE, hook_code)
    try:
        uc.emu_start(DISPATCH_ENTRY, RETURN_SENTINEL, count=100000)
    except UcError as error:
        raise RuntimeError(f"original emulation failed for {case['name']}: {error}") from error
    eip = uc.reg_read(UC_X86_REG_EIP)
    esp = uc.reg_read(UC_X86_REG_ESP)
    if eip != RETURN_SENTINEL:
        raise RuntimeError(f"return sentinel not reached for {case['name']}: {eip:#x}")
    if esp != STACK_TOP + 20:
        raise RuntimeError(f"unbalanced stack for {case['name']}: {esp:#x}")
    result = uc.reg_read(UC_X86_REG_EAX)
    flags = (uc.mem_read(FLAG_FOCUS, 1)[0], uc.mem_read(FLAG_41C, 1)[0])
    helper_global = struct.unpack("<I", uc.mem_read(HELPER20_GLOBAL, 4))[0]
    post_message_result = (
        post_message_results[0] if post_message_results else case["defResult"]
    )
    numbers = original_numbers(
        case, index, result, flags, calls, helper_global, post_message_result,
        post_message_calls,
    )
    return {
        "name": case["name"], "numbers": numbers, "state_hex": bytes(flags).hex(),
        "eip": eip, "esp": esp,
        "calls": [CALL_NAMES[call] for call in calls],
    }


def compare_row(original, numbers, state):
    mismatches = []
    for index, (expected, actual) in enumerate(zip(original["numbers"], numbers)):
        if expected != actual:
            name = FIELD_NAMES[index] if index < len(FIELD_NAMES) else str(index)
            mismatches.append(
                f"field {index} ({name}): original={expected:#x}, model={actual:#x}"
            )
    if len(original["numbers"]) != len(numbers):
        mismatches.append("numeric field count differs")
    if original["state_hex"] != state.hex():
        mismatches.append(
            f"state: original={original['state_hex']}, model={state.hex()}"
        )
    return mismatches


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--pe", required=True)
    parser.add_argument("--spec", required=True)
    parser.add_argument("--model-exe", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    spec_path = Path(args.spec)
    spec_bytes = spec_path.read_bytes()
    spec = validate_spec(json.loads(spec_bytes))
    model_path = Path(args.model_exe)
    if not model_path.is_file():
        raise RuntimeError(f"model executable not found: {model_path}")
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
        model_rows.append({"numbers": numbers, "state_hex": state.hex()})
        mismatches.extend(compare_row(original, numbers, state))
    proof = {
        "pe": args.pe,
        "pe_sha256": pe_hash,
        "spec": str(spec_path),
        "spec_sha256": hashlib.sha256(spec_bytes).hexdigest(),
        "scope": "post-dispatcher window consumer; opaque internal helpers",
        "cases": len(originals),
        "all_match": not mismatches,
        "mismatches": mismatches,
        "original": originals,
        "model": model_rows,
    }
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(proof, indent=2) + "\n")
    print(json.dumps({"cases": len(originals), "all_match": not mismatches,
                      "mismatches": len(mismatches)}))
    if mismatches:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
