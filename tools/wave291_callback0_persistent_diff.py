#!/usr/bin/env python3
"""Wave 291 persistent-state callback-0 differential proof.

Run on glifftop with its scratch Unicorn Python. The original PE and compiled
model stay on glifftop; only text sources and evidence are committed.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE, UC_PROT_ALL
from unicorn.x86_const import UC_X86_REG_EIP, UC_X86_REG_ESP
from pe_differential_common import (
    map_pe,
    parse_hex_rows,
    pe_layout,
    read_verified_pe,
    read_virtual,
    run_wine,
    verify_pe_sha256,
)

# Each sequence starts with previously populated state. Events are replayed in
# order against both implementations without resetting that state between events.
CASE_SPEC = Path(__file__).with_name("wave291_callback0_persistent_cases.json")
CASE_SPEC_BYTES = CASE_SPEC.read_bytes()


def load_sequences():
    spec = json.loads(CASE_SPEC_BYTES)
    return [
        {
            "name": sequence["name"],
            "initial": sequence["initial"],
            "events": [
                (
                    event["message"],
                    event["wParam"],
                    event["lParam"],
                    event["negativeKeyState"],
                )
                for event in sequence["events"]
            ],
        }
        for sequence in spec["sequences"]
    ]


SEQUENCES = load_sequences()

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
UNRELATED = 0x0252A590
IAT_KEY_STATE = 0x00DB82D0
STUB_KEY_STATE = 0x20000000
STACK = 0x10000000
STACK_TOP = 0x10018000
JUMP_TABLE = 0x00C10D68
BYTE_TABLE = 0x00C10D78
BYTE_TABLE_SIZE = 255
EXPECTED_ESP = STACK_TOP + 4
RECORD_COUNT = 32
RECORD_STRIDE = 8
RECORD_BYTES = RECORD_COUNT * RECORD_STRIDE
UNRELATED_BYTES = 16
STATE_SIZE = 4 + 4 + 1 + (2 * RECORD_BYTES) + UNRELATED_BYTES
PE_SHA256 = "a30f44419b81284b049120648730528da18ca10fe57e39c910c2061856cf69b0"


def dispatch_evidence(pe_path):
    data = read_verified_pe(pe_path)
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


def initial_layout(initial):
    record_byte = initial["record_byte"]
    guard = initial.get("guard", 1)
    down_record = initial.get("down_record_byte", record_byte)
    up_record = initial.get("up_record_byte", record_byte)
    unrelated = initial.get("unrelated_bytes")
    if unrelated is None:
        unrelated = [initial["unrelated_byte"]] * UNRELATED_BYTES
    if len(unrelated) != UNRELATED_BYTES:
        raise ValueError("unrelated_bytes must contain exactly 16 values")
    return guard, down_record, up_record, bytes(unrelated)


def initial_state_bytes(initial):
    guard, down_record, up_record, unrelated = initial_layout(initial)
    return b"".join([
        struct.pack("<I", initial["down_counter"]),
        struct.pack("<I", initial["up_counter"]),
        bytes([guard]),
        bytes([down_record]) * RECORD_BYTES,
        bytes([up_record]) * RECORD_BYTES,
        unrelated,
    ])


def write_initial_state(uc, initial):
    down = struct.pack("<I", initial["down_counter"])
    up = struct.pack("<I", initial["up_counter"])
    guard, down_record, up_record, unrelated = initial_layout(initial)
    uc.mem_write(DOWN_COUNTER, down)
    uc.mem_write(UP_COUNTER, up)
    uc.mem_write(GUARD, bytes([guard]))
    uc.mem_write(DOWN_RECORDS, bytes([down_record]) * RECORD_BYTES)
    uc.mem_write(UP_RECORDS, bytes([up_record]) * RECORD_BYTES)
    uc.mem_write(UNRELATED, unrelated)


def canonical_state(uc):
    return b"".join([
        uc.mem_read(DOWN_COUNTER, 4),
        uc.mem_read(UP_COUNTER, 4),
        uc.mem_read(GUARD, 1),
        uc.mem_read(DOWN_RECORDS, RECORD_BYTES),
        uc.mem_read(UP_RECORDS, RECORD_BYTES),
        uc.mem_read(UNRELATED, UNRELATED_BYTES),
    ])


def reference_event(state, event):
    """Oracle for the bounded callback-0 paths, operating on persistent bytes."""
    message, wparam, lparam, negative = event
    del wparam
    if state[8] == 0:
        return 0, 0, 0, state
    down = message in (0x100, 0x104)
    target = DOWN_TARGET if down else UP_TARGET
    key = ((lparam >> 16) & 0xFF) + (0x80 if ((lparam >> 16) & 0x100) else 0)
    api = int(down and key == 0x1D)
    helper = 0
    if down and key == 0x1D and negative:
        return target, api, helper, state
    counter_offset = 0 if down else 4
    counter = struct.unpack_from("<I", state, counter_offset)[0]
    if counter > 31:
        raise ValueError(f"counter outside the bounded 0..31 record domain: {counter}")
    helper = 1 if down else 0
    records_offset = 9 if down else 9 + RECORD_BYTES
    record_offset = records_offset + counter * RECORD_STRIDE
    struct.pack_into("<I", state, record_offset, key & 0xFF)
    state[record_offset + 4] = 1
    next_counter = 0 if counter == 31 else counter + 1
    struct.pack_into("<I", state, counter_offset, next_counter)
    return target, api, helper, state


def emulate_sequence(pe_path, sequence):
    data = read_verified_pe(pe_path)
    image_base, sections = pe_layout(data)
    uc = Uc(UC_ARCH_X86, UC_MODE_32)
    map_pe(uc, data, image_base, sections, UC_PROT_ALL)
    # Each event gets a fresh stub address. Rewriting one stub page leaves
    # Unicorn's translated block cached and can reuse the previous AX result.
    uc.mem_map(0x20000000, 0x100000, UC_PROT_ALL)
    uc.mem_map(STACK, 0x20000, UC_PROT_ALL)
    write_initial_state(uc, sequence["initial"])

    target_address = 0
    helper_calls = 0
    key_state_calls = 0
    current_stub = STUB_KEY_STATE

    def hook(uc, address, size, user_data):
        nonlocal target_address, helper_calls, key_state_calls
        if address in (DOWN_TARGET, UP_TARGET):
            target_address = address
        if address == HELPER:
            helper_calls += 1
        if address == current_stub:
            key_state_calls += 1
        if address == SENTINEL:
            uc.emu_stop()

    uc.hook_add(UC_HOOK_CODE, hook)
    results = []
    for event_index, event in enumerate(sequence["events"]):
        message, wparam, lparam, negative = event
        if message not in (0x100, 0x101, 0x104, 0x105):
            raise ValueError(f"case outside the bounded callback-0 messages: {message:#x}")
        ax = 0x8000 if negative else 0
        current_stub = STUB_KEY_STATE + event_index * 0x1000
        uc.mem_write(current_stub, b"\x66\xb8" + struct.pack("<H", ax) + b"\xc2\x04\x00")
        uc.mem_write(IAT_KEY_STATE, struct.pack("<I", current_stub))
        uc.reg_write(UC_X86_REG_ESP, STACK_TOP)
        uc.mem_write(STACK_TOP, struct.pack("<IIIII", SENTINEL, message, wparam, lparam, 0))
        target_address = 0
        helper_calls = 0
        key_state_calls = 0
        uc.emu_start(ENTRY, SENTINEL, count=1000)
        eip = uc.reg_read(UC_X86_REG_EIP)
        esp = uc.reg_read(UC_X86_REG_ESP)
        if eip != SENTINEL:
            raise RuntimeError(f"original callback did not return to sentinel: eip={eip:#x}")
        if esp != EXPECTED_ESP:
            raise RuntimeError(f"original callback left an unbalanced stack: esp={esp:#x}")
        results.append({
            "event": event_index,
            "state_hex": canonical_state(uc).hex(),
            "target_address": target_address,
            "helper_calls": helper_calls,
            "key_state_calls": key_state_calls,
            "eip": eip,
            "esp": esp,
        })
    return results


def run_compiled_model(executable):
    completed = run_wine(executable)
    if completed.returncode != 0:
        raise RuntimeError(
            f"compiled model exited {completed.returncode}: {completed.stderr}"
        )
    rows = parse_hex_rows(completed.stdout, columns=10, state_bytes=STATE_SIZE)
    expected_rows = sum(len(sequence["events"]) for sequence in SEQUENCES)
    if len(rows) != expected_rows:
        raise RuntimeError(
            f"compiled model returned {len(rows)} rows, expected {expected_rows}; "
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

    actual_sha = verify_pe_sha256(args.pe, PE_SHA256)
    spec_sha = hashlib.sha256(CASE_SPEC_BYTES).hexdigest()
    dispatch = dispatch_evidence(args.pe)
    compiled = run_compiled_model(args.model_exe)
    comparisons = []
    row_index = 0
    for sequence_index, sequence in enumerate(SEQUENCES):
        state = bytearray(initial_state_bytes(sequence["initial"]))
        original_results = emulate_sequence(args.pe, sequence)
        for event_index, event in enumerate(sequence["events"]):
            target, api, helper, state = reference_event(state, event)
            original = original_results[event_index]
            numbers, model_state = compiled[row_index]
            row_index += 1
            seq_index, model_event, message, wparam, lparam, negative, model_target, model_api, model_helper = numbers
            expected_inputs = [sequence_index, event_index, event[0], event[1], event[2], event[3]]
            match = (
                [seq_index, model_event, message, wparam, lparam, negative] == expected_inputs
                and original["state_hex"] == state.hex()
                and original["target_address"] == target
                and original["helper_calls"] == helper
                and original["key_state_calls"] == api
                and original["eip"] == SENTINEL
                and original["esp"] == EXPECTED_ESP
                and model_state == state
                and model_target == target
                and model_api == api
                and model_helper == helper
            )
            comparisons.append({
                "sequence": sequence["name"],
                "sequence_index": sequence_index,
                "event_index": event_index,
                "case": {
                    "message": event[0],
                    "wParam": event[1],
                    "lParam": event[2],
                    "negativeKeyState": event[3],
                },
                "original": original,
                "compiled": {
                    "target": model_target,
                    "keyStateCalls": model_api,
                    "helperCalls": model_helper,
                    "state_hex": model_state.hex(),
                },
                "expected": {
                    "target": target,
                    "api": api,
                    "helper": helper,
                    "state_hex": state.hex(),
                },
                "match": match,
            })
    result = {
        "scope": "callback-0 numeric messages 0x100/0x101/0x104/0x105; persistent bounded record state; dispatch-default, other messages, caller identity, real key-state API internals, complete array bounds, and authoritative names excluded",
        "originalEntry": ENTRY,
        "downTarget": DOWN_TARGET,
        "upTarget": UP_TARGET,
        "helper": HELPER,
        "keyStateIat": IAT_KEY_STATE,
        "peSha256": actual_sha,
        "caseSpecSha256": spec_sha,
        "dispatch": dispatch,
        "sequences": comparisons,
        "all_match": all(item["match"] for item in comparisons),
        "expected_esp": EXPECTED_ESP,
    }
    Path(args.output).write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps({"all_match": result["all_match"], "cases": len(comparisons), "output": args.output}, sort_keys=True))
    return 0 if result["all_match"] else 1


if __name__ == "__main__":
    sys.exit(main())
