#!/usr/bin/env python3
"""Bounded callback-1 persistent-state differential harness."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import sys

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE, UC_PROT_ALL
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP
from pe_differential_common import (
    map_pe,
    parse_hex_rows,
    pe_layout,
    read_verified_pe,
    read_virtual,
    run_wine,
    verify_pe_sha256,
)


RECORD_BYTES = 24
SCALAR_BYTES = 4
UNRELATED_BYTES = 16
CALLBACK1_STATE_SIZE = RECORD_BYTES + SCALAR_BYTES + UNRELATED_BYTES


def initial_state_bytes(initial):
    """Pack three raw records, the scalar, and unrelated preservation bytes."""
    records = initial["records"]
    if len(records) != 3:
        raise ValueError("callback-1 state requires exactly three records")
    packed = bytearray()
    for record in records:
        packed += struct.pack("<II", record["last"] & 0xFFFFFFFF, record["state"] & 0xFFFFFFFF)
    packed += struct.pack("<I", initial["scalar"] & 0xFFFFFFFF)
    unrelated = initial.get("unrelated_bytes")
    if unrelated is None:
        unrelated = bytes([initial.get("unrelated_byte", 0)] * UNRELATED_BYTES)
    if len(unrelated) != UNRELATED_BYTES:
        raise ValueError(f"unrelated state must contain {UNRELATED_BYTES} bytes")
    packed += bytes(unrelated)
    return bytes(packed)


def reference_helper(state, event, index, target):
    """Model the bounded callback-1 helper for one record index."""
    state = bytearray(state)
    result = {
        "target": target,
        "common": 0,
        "helper_seen": 1,
        "helper_index": index,
        "enter_stubs": 1,
        "leave_stubs": 1,
        "qpc_stubs": 0,
        "internal_calls": 0,
    }
    offset = index * 8
    if state[offset + 7] != 1:
        last = struct.unpack_from("<I", state, offset)[0]
        if event["qpcEnabled"]:
            mask = 0xFFFFFFFFFFFFFFFF
            numerator = (event["qpc"] - event["baseline"]) & mask
            divisor = event["divisor"] & mask
            numerator_negative = numerator >> 63
            divisor_negative = divisor >> 63
            numerator_magnitude = ((-numerator) & mask) if numerator_negative else numerator
            divisor_magnitude = ((-divisor) & mask) if divisor_negative else divisor
            if divisor_magnitude == 0:
                result["invalid"] = 1
                result["enter_stubs"] = 0
                result["leave_stubs"] = 0
                return result, bytes(state)
            quotient = (numerator_magnitude // divisor_magnitude) & mask
            if numerator_negative != divisor_negative:
                quotient = (-quotient) & mask
            new_last = quotient & 0xFFFFFFFF
            result["qpc_stubs"] = 2
            result["internal_calls"] = 2
        else:
            new_last = 0
        state[offset + 4] = 1
        state[offset:offset + 4] = struct.pack("<I", new_last)
        delta = (new_last - last) & 0xFFFFFFFF
        if delta >= 0x80000000:
            delta -= 0x100000000
        if delta < 400:
            state[offset + 6] = 1
        state[offset + 7] = 1
    return result, bytes(state)


def reference_event(state, event):
    """Return the reference result and updated state for one callback-1 event."""
    state = bytearray(state)
    message = event["message"]
    if message == 0x201:
        return reference_helper(state, event, 0, 0x00C1F01B)
    if message == 0x204:
        return reference_helper(state, event, 2, 0x00C1F062)
    if message == 0x207:
        return reference_helper(state, event, 1, 0x00C1F0A8)
    result = {
        "target": 0,
        "common": 0,
        "helper_seen": 0,
        "helper_index": 0,
        "enter_stubs": 0,
        "leave_stubs": 0,
        "qpc_stubs": 0,
        "internal_calls": 0,
    }
    if message == 0x202:
        result.update({
            "target": 0x00C1F037,
            "enter_stubs": 1,
            "leave_stubs": 1,
        })
        if state[7] == 0:
            result["common"] = 1
        else:
            state[5] = 1
            state[7] = 0
    if message == 0x205:
        result.update({
            "target": 0x00C1F081,
            "enter_stubs": 1,
            "leave_stubs": 1,
        })
        if state[23] == 0:
            result["common"] = 1
        else:
            state[21] = 1
            state[23] = 0
    if message == 0x208:
        result.update({
            "target": 0x00C1F0C7,
            "enter_stubs": 1,
            "leave_stubs": 1,
        })
        if state[15] == 0:
            result["common"] = 1
        else:
            state[13] = 1
            state[15] = 0
    if message == 0x20A:
        result.update({
            "target": 0x00C1F0EE,
            "common": 1,
            "enter_stubs": 1,
            "leave_stubs": 1,
        })
        delta = (event["wParam"] >> 16) & 0xFFFF
        if delta & 0x8000:
            delta -= 0x10000
        scalar = struct.unpack_from("<I", state, 24)[0]
        state[24:28] = struct.pack("<I", (scalar + delta) & 0xFFFFFFFF)
    if message in (0x203, 0x206, 0x209):
        result.update({
            "target": 0x00C1F0FD,
            "common": 1,
            "enter_stubs": 1,
            "leave_stubs": 1,
        })
    if result["target"] == 0:
        result.update({
            "target": 0x00C1F0FD,
            "common": 1,
            "enter_stubs": 1,
            "leave_stubs": 1,
        })
    return result, bytes(state)


ENTRY = 0x00C1EFF0
HELPER = 0x00C194D0
INTERNAL_DIVISION = 0x00CB2720
SENTINEL = 0x30000000
COMMON_TARGET = 0x00C1F0FD
TARGETS = (
    0x00C1F01B,
    0x00C1F037,
    COMMON_TARGET,
    0x00C1F062,
    0x00C1F081,
    COMMON_TARGET,
    0x00C1F0A8,
    0x00C1F0C7,
    COMMON_TARGET,
    0x00C1F0EE,
)
JUMP_TABLE = 0x00C1F110
RECORD_BASE = 0x0234F46C
SCALAR = 0x0234F460
UNRELATED = 0x0252A590
QPC_DISABLE = 0x0252A404
QPC_BASELINE = 0x02346508
QPC_DIVISOR = 0x023464F8
IAT_QPC = 0x00DB8114
IAT_ENTER = 0x00DB80CC
IAT_LEAVE = 0x00DB80D0
CRITICAL_SECTION = 0x0234F9E0
STUB_BASE = 0x20000000
STUB_REGION_SIZE = 0x100000
STACK = 0x10000000
STACK_SIZE = 0x20000
STACK_TOP = 0x10018000
EXPECTED_ESP = STACK_TOP + 4
PE_SHA256 = "a30f44419b81284b049120648730528da18ca10fe57e39c910c2061856cf69b0"
DEFAULT_PE = "/home/gliffy/.cache/zword-crosscheck-full/main-pe-full-disk.exe"
MASK64 = 0xFFFFFFFFFFFFFFFF


def dispatch_evidence(pe_path):
    """Assert the raw callback entry prefix and complete callback-1 jump table."""
    data = read_verified_pe(pe_path)
    image_base, sections = pe_layout(data)
    prefix = bytes.fromhex("558bec83e4f8515668e0f93402ff15cc80db00")
    actual_prefix = read_virtual(data, image_base, sections, ENTRY, len(prefix))
    if actual_prefix != prefix:
        raise RuntimeError(f"unexpected callback-1 entry bytes: {actual_prefix.hex()}")
    table = struct.unpack(
        "<10I",
        read_virtual(data, image_base, sections, JUMP_TABLE, 40),
    )
    if table != TARGETS:
        raise RuntimeError(f"unexpected callback-1 jump table: {table}")
    return table


def run_original_sequence(initial, events, pe_path=None):
    """Replay one persistent callback-1 sequence against the original PE."""
    pe_path = pe_path or os.environ.get("OPENROW2_PE", DEFAULT_PE)
    verify_pe_sha256(pe_path, PE_SHA256)
    dispatch_evidence(pe_path)
    data = read_verified_pe(pe_path)
    image_base, sections = pe_layout(data)
    uc = Uc(UC_ARCH_X86, UC_MODE_32)
    map_pe(uc, data, image_base, sections, UC_PROT_ALL)
    uc.mem_map(STACK, STACK_SIZE, UC_PROT_ALL)
    uc.mem_map(STUB_BASE, STUB_REGION_SIZE, UC_PROT_ALL)

    initial_bytes = initial_state_bytes(initial)
    uc.mem_write(RECORD_BASE, initial_bytes[:RECORD_BYTES])
    uc.mem_write(SCALAR, initial_bytes[RECORD_BYTES:RECORD_BYTES + SCALAR_BYTES])
    uc.mem_write(UNRELATED, initial_bytes[RECORD_BYTES + SCALAR_BYTES:])

    current = {}

    def hook_code(uc, address, size, user_data):
        if address in TARGETS:
            if address == COMMON_TARGET:
                current["common_seen"] = True
            else:
                current["selected_target"] = address
        if address == HELPER:
            current["helper_seen"] = True
            current["helper_indices"].append(uc.reg_read(UC_X86_REG_ESI))
        if address == INTERNAL_DIVISION:
            current["internal_calls"] += 1
        if address == current.get("enter_stub"):
            current["enter_stubs"] += 1
        if address == current.get("leave_stub"):
            current["leave_stubs"] += 1
        if address == current.get("qpc_stub"):
            current["qpc_stubs"] += 1
            esp = uc.reg_read(UC_X86_REG_ESP)
            pointer = struct.unpack("<I", uc.mem_read(esp + 4, 4))[0]
            uc.mem_write(pointer, struct.pack("<Q", current["qpc_value"]))
            uc.reg_write(UC_X86_REG_EAX, 1)

    uc.hook_add(UC_HOOK_CODE, hook_code)
    rows = []
    for event_index, event in enumerate(events):
        stub = STUB_BASE + event_index * 0x1000
        enter_stub = stub
        leave_stub = stub + 4
        qpc_stub = stub + 8
        uc.mem_write(enter_stub, b"\xc2\x04\x00")
        uc.mem_write(leave_stub, b"\xc2\x04\x00")
        uc.mem_write(qpc_stub, b"\xc2\x04\x00")
        uc.mem_write(IAT_ENTER, struct.pack("<I", enter_stub))
        uc.mem_write(IAT_LEAVE, struct.pack("<I", leave_stub))
        uc.mem_write(IAT_QPC, struct.pack("<I", qpc_stub))
        uc.mem_write(QPC_DISABLE, bytes([1 if event["qpcEnabled"] else 0]))
        uc.mem_write(QPC_BASELINE, struct.pack("<Q", event["baseline"] & MASK64))
        uc.mem_write(QPC_DIVISOR, struct.pack("<Q", event["divisor"] & MASK64))
        uc.mem_write(
            STACK_TOP,
            struct.pack(
                "<IIII",
                SENTINEL,
                event["message"] & 0xFFFFFFFF,
                event["wParam"] & 0xFFFFFFFF,
                event["lParam"] & 0xFFFFFFFF,
            ),
        )
        current.clear()
        current.update({
            "enter_stub": enter_stub,
            "leave_stub": leave_stub,
            "qpc_stub": qpc_stub,
            "qpc_value": event["qpc"] & MASK64,
            "enter_stubs": 0,
            "leave_stubs": 0,
            "qpc_stubs": 0,
            "internal_calls": 0,
            "common_seen": False,
            "selected_target": None,
            "helper_seen": False,
            "helper_indices": [],
        })
        uc.reg_write(UC_X86_REG_ESP, STACK_TOP)
        uc.emu_start(ENTRY, SENTINEL, count=20000)
        eip = uc.reg_read(UC_X86_REG_EIP)
        esp = uc.reg_read(UC_X86_REG_ESP)
        if eip != SENTINEL or esp != EXPECTED_ESP:
            raise RuntimeError(
                f"callback-1 event {event_index} did not return cleanly: "
                f"eip={eip:#x}, esp={esp:#x}, expected_esp={EXPECTED_ESP:#x}"
            )
        state = (
            bytes(uc.mem_read(RECORD_BASE, RECORD_BYTES))
            + bytes(uc.mem_read(SCALAR, SCALAR_BYTES))
            + bytes(uc.mem_read(UNRELATED, UNRELATED_BYTES))
        )
        rows.append({
            "target": current["selected_target"] or COMMON_TARGET,
            "common": int(current["common_seen"]),
            "helper_seen": int(current["helper_seen"]),
            "helper_index": current["helper_indices"][0] if current["helper_indices"] else 0,
            "enter_stubs": current["enter_stubs"],
            "leave_stubs": current["leave_stubs"],
            "qpc_stubs": current["qpc_stubs"],
            "internal_calls": current["internal_calls"],
            "eip": eip,
            "esp": esp,
            "state": state,
        })
    return rows


CASE_SPEC = Path(__file__).with_name("wave296_callback1_persistent_cases.json")
CASE_SPEC_BYTES = CASE_SPEC.read_bytes()


def load_sequences():
    spec = json.loads(CASE_SPEC_BYTES)
    return spec["sequences"]


SEQUENCES = load_sequences()


def run_compiled_model(executable):
    completed = run_wine(executable)
    if completed.returncode != 0:
        raise RuntimeError(
            f"compiled model exited {completed.returncode}: {completed.stderr}"
        )
    rows = parse_hex_rows(completed.stdout, columns=18, state_bytes=CALLBACK1_STATE_SIZE)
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
        original_results = run_original_sequence(sequence["initial"], sequence["events"], args.pe)
        for event_index, event in enumerate(sequence["events"]):
            expected, state = reference_event(state, event)
            original = original_results[event_index]
            numbers, model_state = compiled[row_index]
            row_index += 1
            expected_inputs = [
                sequence_index,
                event_index,
                event["message"],
                event["wParam"],
                event["lParam"],
                event["qpcEnabled"],
                event["qpc"],
                event["baseline"],
                event["divisor"],
            ]
            model_fields = {
                "target": numbers[9],
                "common": numbers[10],
                "helper_seen": numbers[11],
                "helper_index": numbers[12],
                "enter_stubs": numbers[13],
                "leave_stubs": numbers[14],
                "qpc_stubs": numbers[15],
                "internal_calls": numbers[16],
            }
            match = (
                numbers[:9] == expected_inputs
                and original["eip"] == SENTINEL
                and original["esp"] == EXPECTED_ESP
                and original["state"] == bytes(state)
                and all(original[key] == expected[key] for key in model_fields)
                and model_state == bytes(state)
                and all(model_fields[key] == expected[key] for key in model_fields)
            )
            comparisons.append({
                "sequence": sequence["name"],
                "sequence_index": sequence_index,
                "event_index": event_index,
                "case": event,
                "original": {
                    **{key: value for key, value in original.items() if key != "state"},
                    "state_hex": original["state"].hex(),
                },
                "compiled": {
                    **model_fields,
                    "state_hex": model_state.hex(),
                },
                "expected": {
                    **expected,
                    "state_hex": bytes(state).hex(),
                },
                "match": match,
            })
    result = {
        "scope": "callback-1 numeric messages 0x200 through 0x20B; persistent three-record/scalar state; controlled QPC and critical-section stubs; caller identity, real API internals, and authoritative names excluded",
        "originalEntry": ENTRY,
        "helper": HELPER,
        "internalDivision": INTERNAL_DIVISION,
        "jumpTable": list(TARGETS),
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
