#!/usr/bin/env python3
"""Bounded composed dispatcher differential for callback-0 and callback-1."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE, UC_PROT_ALL
from unicorn.x86_const import (
    UC_X86_REG_EAX,
    UC_X86_REG_EIP,
    UC_X86_REG_ESP,
    UC_X86_REG_ESI,
)
from pe_differential_common import map_pe, parse_hex_rows, pe_layout, read_verified_pe, run_wine, verify_pe_sha256
from wave296_generate_dispatch_cases import validate_spec as validate_dispatch_spec

import wave291_callback0_persistent_diff as callback0
import wave296_callback1_persistent_diff as callback1

DISPATCH_ENTRY = 0x00BFA000
DISPATCH_LOOP_END = 0x00BFA03C
DISPATCH_TABLE = 0x02346D18
DISPATCH_COUNT = 0x0252A420
STACK = 0x10000000
STACK_SIZE = 0x20000
STACK_TOP = 0x10018000
STUB_BASE = 0x20000000
STUB_REGION_SIZE = 0x100000
SENTINEL = 0x30000000
EXPECTED_ESP = STACK_TOP - 16
PE_SHA256 = callback1.PE_SHA256
DEFAULT_PE = callback1.DEFAULT_PE


def compare_inputs(numbers, event, sequence=0, event_index=0):
    expected = [
        sequence, event_index, event["message"], event["wParam"],
        event["lParam"], event["negativeKeyState"], event["qpcEnabled"],
        event["qpc"], event["baseline"], event["divisor"],
    ]
    return [
        f"input field {index}: original={value:#x}, model={numbers[index]:#x}"
        for index, value in enumerate(expected)
        if numbers[index] != value
    ]


def compare_row(original, numbers, combined_state):
    """Return mismatches between an original event and a compiled model row."""
    if len(numbers) != 26:
        return [f"expected 26 numeric fields, got {len(numbers)}"]
    order = [0 if name == "keyboard" else 1 for name in original["order"]]
    expected = {
        10: len(order),
        11: 0,
        12: 0,
        13: original["keyboard_target"],
        14: original["keyboard_api_calls"],
        15: original["keyboard_helper_calls"],
        16: original["mouse_target"],
        17: original["mouse_common"],
        18: original["mouse_helper_seen"],
        19: original["mouse_helper_index"],
        20: original["mouse_enter_stubs"],
        21: original["mouse_leave_stubs"],
        22: original["mouse_qpc_stubs"],
        23: original["mouse_internal_calls"],
        24: 0,
        25: 0,
    }
    for index, value in enumerate(order):
        expected[11 + index] = value
    mismatches = [
        f"field {index}: original={value:#x}, model={numbers[index]:#x}"
        for index, value in expected.items()
        if numbers[index] != value
    ]
    expected_state = bytes.fromhex(original["keyboard_state_hex"]) + bytes.fromhex(
        original["mouse_state_hex"]
    )
    if combined_state != expected_state:
        mismatches.append("combined state differs")
    return mismatches


def run_original_event(pe_path, keyboard_initial, mouse_initial, event, callbacks=(0, 1)):
    """Run one dispatcher event through the original callback entries."""
    verify_pe_sha256(pe_path, PE_SHA256)
    data = read_verified_pe(pe_path)
    image_base, sections = pe_layout(data)
    uc = Uc(UC_ARCH_X86, UC_MODE_32)
    map_pe(uc, data, image_base, sections, UC_PROT_ALL)
    uc.mem_map(STACK, STACK_SIZE, UC_PROT_ALL)
    uc.mem_map(STUB_BASE, STUB_REGION_SIZE, UC_PROT_ALL)

    callback0.write_initial_state(uc, keyboard_initial)
    mouse_bytes = callback1.initial_state_bytes(mouse_initial)
    uc.mem_write(callback1.RECORD_BASE, mouse_bytes[:callback1.RECORD_BYTES])
    uc.mem_write(
        callback1.SCALAR,
        mouse_bytes[callback1.RECORD_BYTES:callback1.RECORD_BYTES + callback1.SCALAR_BYTES],
    )
    uc.mem_write(
        callback1.UNRELATED,
        mouse_bytes[callback1.RECORD_BYTES + callback1.SCALAR_BYTES:],
    )
    table_entries = [
        callback0.ENTRY if callback == 0 else callback1.ENTRY for callback in callbacks
    ]
    if table_entries:
        uc.mem_write(
            DISPATCH_TABLE,
            struct.pack("<" + "I" * len(table_entries), *table_entries),
        )
    uc.mem_write(DISPATCH_COUNT, struct.pack("<I", len(callbacks)))

    current = {}

    def hook_code(uc, address, size, user_data):
        if address == callback0.ENTRY:
            current["order"].append("keyboard")
        elif address == callback1.ENTRY:
            current["order"].append("mouse")
            current["mouse_called"] = 1
        if address in (callback0.DOWN_TARGET, callback0.UP_TARGET):
            current["keyboard_target"] = address
        if address == callback0.HELPER:
            current["keyboard_helper_calls"] += 1
        if address == current.get("key_stub"):
            current["keyboard_api_calls"] += 1
        if address in callback1.TARGETS:
            if address == callback1.COMMON_TARGET:
                current["mouse_common"] = 1
            else:
                current["mouse_target"] = address
        if address == callback1.HELPER:
            current["mouse_helper_seen"] = 1
            current["mouse_helper_indices"].append(uc.reg_read(UC_X86_REG_ESI))
        if address == callback1.INTERNAL_DIVISION:
            current["mouse_internal_calls"] += 1
        if address == current.get("enter_stub"):
            current["mouse_enter_stubs"] += 1
        if address == current.get("leave_stub"):
            current["mouse_leave_stubs"] += 1
        if address == current.get("qpc_stub"):
            current["mouse_qpc_stubs"] += 1
            esp = uc.reg_read(UC_X86_REG_ESP)
            pointer = struct.unpack("<I", uc.mem_read(esp + 4, 4))[0]
            uc.mem_write(pointer, struct.pack("<Q", current["qpc_value"]))
            uc.reg_write(UC_X86_REG_EAX, 1)

    uc.hook_add(UC_HOOK_CODE, hook_code)
    stub = STUB_BASE + 0x1000
    enter_stub = stub
    leave_stub = stub + 4
    qpc_stub = stub + 8
    key_stub = stub + 0x100
    ax = 0x8000 if event.get("negativeKeyState") else 0
    uc.mem_write(enter_stub, b"\xc2\x04\x00")
    uc.mem_write(leave_stub, b"\xc2\x04\x00")
    uc.mem_write(qpc_stub, b"\xc2\x04\x00")
    uc.mem_write(key_stub, b"\x66\xb8" + struct.pack("<H", ax) + b"\xc2\x04\x00")
    uc.mem_write(callback0.IAT_KEY_STATE, struct.pack("<I", key_stub))
    uc.mem_write(callback1.IAT_ENTER, struct.pack("<I", enter_stub))
    uc.mem_write(callback1.IAT_LEAVE, struct.pack("<I", leave_stub))
    uc.mem_write(callback1.IAT_QPC, struct.pack("<I", qpc_stub))
    uc.mem_write(callback1.QPC_DISABLE, bytes([1 if event["qpcEnabled"] else 0]))
    uc.mem_write(callback1.QPC_BASELINE, struct.pack("<Q", event["baseline"] & callback1.MASK64))
    uc.mem_write(callback1.QPC_DIVISOR, struct.pack("<Q", event["divisor"] & callback1.MASK64))
    uc.mem_write(
        STACK_TOP,
        struct.pack(
            "<IIIII",
            SENTINEL,
            0,
            event["message"] & 0xFFFFFFFF,
            event["wParam"] & 0xFFFFFFFF,
            event["lParam"] & 0xFFFFFFFF,
        ),
    )
    current.clear()
    current.update({
        "key_stub": key_stub,
        "enter_stub": enter_stub,
        "leave_stub": leave_stub,
        "qpc_stub": qpc_stub,
        "qpc_value": event["qpc"] & callback1.MASK64,
        "order": [],
        "keyboard_target": 0,
        "keyboard_helper_calls": 0,
        "keyboard_api_calls": 0,
        "mouse_target": 0,
        "mouse_called": 0,
        "mouse_common": 0,
        "mouse_helper_seen": 0,
        "mouse_helper_indices": [],
        "mouse_enter_stubs": 0,
        "mouse_leave_stubs": 0,
        "mouse_qpc_stubs": 0,
        "mouse_internal_calls": 0,
    })
    uc.reg_write(UC_X86_REG_ESP, STACK_TOP)
    uc.emu_start(DISPATCH_ENTRY, DISPATCH_LOOP_END, count=50000)
    eip = uc.reg_read(UC_X86_REG_EIP)
    esp = uc.reg_read(UC_X86_REG_ESP)
    if eip != DISPATCH_LOOP_END or esp != EXPECTED_ESP:
        raise RuntimeError(
            f"composed dispatcher did not stop at the loop boundary: "
            f"eip={eip:#x}, esp={esp:#x}, expected_esp={EXPECTED_ESP:#x}"
        )
    keyboard_state = callback0.canonical_state(uc)
    mouse_state = (
        bytes(uc.mem_read(callback1.RECORD_BASE, callback1.RECORD_BYTES))
        + bytes(uc.mem_read(callback1.SCALAR, callback1.SCALAR_BYTES))
        + bytes(uc.mem_read(callback1.UNRELATED, callback1.UNRELATED_BYTES))
    )
    return {
        "eip": eip,
        "esp": esp,
        "order": current["order"],
        "keyboard_target": current["keyboard_target"],
        "keyboard_helper_calls": current["keyboard_helper_calls"],
        "keyboard_api_calls": current["keyboard_api_calls"],
        "mouse_target": (current["mouse_target"] or callback1.COMMON_TARGET) if current["mouse_called"] else 0,
        "mouse_common": current["mouse_common"],
        "mouse_helper_seen": current["mouse_helper_seen"],
        "mouse_helper_index": current["mouse_helper_indices"][0] if current["mouse_helper_indices"] else 0,
        "mouse_enter_stubs": current["mouse_enter_stubs"],
        "mouse_leave_stubs": current["mouse_leave_stubs"],
        "mouse_qpc_stubs": current["mouse_qpc_stubs"],
        "mouse_internal_calls": current["mouse_internal_calls"],
        "keyboard_state_hex": keyboard_state.hex(),
        "mouse_state_hex": mouse_state.hex(),
    }


def run_original_sequence(pe_path, keyboard_initial, mouse_initial, events, callbacks):
    """Replay one persistent composed sequence in a single Unicorn instance."""
    verify_pe_sha256(pe_path, PE_SHA256)
    data = read_verified_pe(pe_path)
    image_base, sections = pe_layout(data)
    uc = Uc(UC_ARCH_X86, UC_MODE_32)
    map_pe(uc, data, image_base, sections, UC_PROT_ALL)
    uc.mem_map(STACK, STACK_SIZE, UC_PROT_ALL)
    uc.mem_map(STUB_BASE, STUB_REGION_SIZE, UC_PROT_ALL)
    callback0.write_initial_state(uc, keyboard_initial)
    mouse_bytes = callback1.initial_state_bytes(mouse_initial)
    uc.mem_write(callback1.RECORD_BASE, mouse_bytes[:callback1.RECORD_BYTES])
    uc.mem_write(
        callback1.SCALAR,
        mouse_bytes[callback1.RECORD_BYTES:callback1.RECORD_BYTES + callback1.SCALAR_BYTES],
    )
    uc.mem_write(
        callback1.UNRELATED,
        mouse_bytes[callback1.RECORD_BYTES + callback1.SCALAR_BYTES:],
    )
    table_entries = [
        callback0.ENTRY if callback == 0 else callback1.ENTRY for callback in callbacks
    ]
    if table_entries:
        uc.mem_write(
            DISPATCH_TABLE,
            struct.pack("<" + "I" * len(table_entries), *table_entries),
        )
    uc.mem_write(DISPATCH_COUNT, struct.pack("<I", len(callbacks)))
    current = {}

    def hook_code(uc, address, size, user_data):
        if address == callback0.ENTRY:
            current["order"].append("keyboard")
        elif address == callback1.ENTRY:
            current["order"].append("mouse")
            current["mouse_called"] = 1
        if address in (callback0.DOWN_TARGET, callback0.UP_TARGET):
            current["keyboard_target"] = address
        if address == callback0.HELPER:
            current["keyboard_helper_calls"] += 1
        if address == current.get("key_stub"):
            current["keyboard_api_calls"] += 1
        if address in callback1.TARGETS:
            if address == callback1.COMMON_TARGET:
                current["mouse_common"] = 1
            else:
                current["mouse_target"] = address
        if address == callback1.HELPER:
            current["mouse_helper_seen"] = 1
            current["mouse_helper_indices"].append(uc.reg_read(UC_X86_REG_ESI))
        if address == callback1.INTERNAL_DIVISION:
            current["mouse_internal_calls"] += 1
        if address == current.get("enter_stub"):
            current["mouse_enter_stubs"] += 1
        if address == current.get("leave_stub"):
            current["mouse_leave_stubs"] += 1
        if address == current.get("qpc_stub"):
            current["mouse_qpc_stubs"] += 1
            esp = uc.reg_read(UC_X86_REG_ESP)
            pointer = struct.unpack("<I", uc.mem_read(esp + 4, 4))[0]
            uc.mem_write(pointer, struct.pack("<Q", current["qpc_value"]))
            uc.reg_write(UC_X86_REG_EAX, 1)

    uc.hook_add(UC_HOOK_CODE, hook_code)
    rows = []
    for event_index, event in enumerate(events):
        stub = STUB_BASE + (event_index + 1) * 0x1000
        enter_stub = stub
        leave_stub = stub + 4
        qpc_stub = stub + 8
        key_stub = stub + 0x100
        ax = 0x8000 if event.get("negativeKeyState") else 0
        uc.mem_write(enter_stub, b"\xc2\x04\x00")
        uc.mem_write(leave_stub, b"\xc2\x04\x00")
        uc.mem_write(qpc_stub, b"\xc2\x04\x00")
        uc.mem_write(key_stub, b"\x66\xb8" + struct.pack("<H", ax) + b"\xc2\x04\x00")
        uc.mem_write(callback0.IAT_KEY_STATE, struct.pack("<I", key_stub))
        uc.mem_write(callback1.IAT_ENTER, struct.pack("<I", enter_stub))
        uc.mem_write(callback1.IAT_LEAVE, struct.pack("<I", leave_stub))
        uc.mem_write(callback1.IAT_QPC, struct.pack("<I", qpc_stub))
        uc.mem_write(callback1.QPC_DISABLE, bytes([1 if event["qpcEnabled"] else 0]))
        uc.mem_write(callback1.QPC_BASELINE, struct.pack("<Q", event["baseline"] & callback1.MASK64))
        uc.mem_write(callback1.QPC_DIVISOR, struct.pack("<Q", event["divisor"] & callback1.MASK64))
        uc.mem_write(
            STACK_TOP,
            struct.pack(
                "<IIIII",
                SENTINEL,
                0,
                event["message"] & 0xFFFFFFFF,
                event["wParam"] & 0xFFFFFFFF,
                event["lParam"] & 0xFFFFFFFF,
            ),
        )
        current.clear()
        current.update({
            "key_stub": key_stub,
            "enter_stub": enter_stub,
            "leave_stub": leave_stub,
            "qpc_stub": qpc_stub,
            "qpc_value": event["qpc"] & callback1.MASK64,
            "order": [],
            "keyboard_target": 0,
            "keyboard_helper_calls": 0,
            "keyboard_api_calls": 0,
            "mouse_target": 0,
            "mouse_called": 0,
            "mouse_common": 0,
            "mouse_helper_seen": 0,
            "mouse_helper_indices": [],
            "mouse_enter_stubs": 0,
            "mouse_leave_stubs": 0,
            "mouse_qpc_stubs": 0,
            "mouse_internal_calls": 0,
        })
        uc.reg_write(UC_X86_REG_ESP, STACK_TOP)
        uc.emu_start(DISPATCH_ENTRY, DISPATCH_LOOP_END, count=50000)
        eip = uc.reg_read(UC_X86_REG_EIP)
        esp = uc.reg_read(UC_X86_REG_ESP)
        if eip != DISPATCH_LOOP_END or esp != EXPECTED_ESP:
            raise RuntimeError(
                f"composed dispatcher event {event_index} did not stop cleanly: "
                f"eip={eip:#x}, esp={esp:#x}, expected_esp={EXPECTED_ESP:#x}"
            )
        keyboard_state = callback0.canonical_state(uc)
        mouse_state = (
            bytes(uc.mem_read(callback1.RECORD_BASE, callback1.RECORD_BYTES))
            + bytes(uc.mem_read(callback1.SCALAR, callback1.SCALAR_BYTES))
            + bytes(uc.mem_read(callback1.UNRELATED, callback1.UNRELATED_BYTES))
        )
        rows.append({
            "eip": eip,
            "esp": esp,
            "order": list(current["order"]),
            "keyboard_target": current["keyboard_target"],
            "keyboard_helper_calls": current["keyboard_helper_calls"],
            "keyboard_api_calls": current["keyboard_api_calls"],
            "mouse_target": (current["mouse_target"] or callback1.COMMON_TARGET) if current["mouse_called"] else 0,
            "mouse_common": current["mouse_common"],
            "mouse_helper_seen": current["mouse_helper_seen"],
            "mouse_helper_index": current["mouse_helper_indices"][0] if current["mouse_helper_indices"] else 0,
            "mouse_enter_stubs": current["mouse_enter_stubs"],
            "mouse_leave_stubs": current["mouse_leave_stubs"],
            "mouse_qpc_stubs": current["mouse_qpc_stubs"],
            "mouse_internal_calls": current["mouse_internal_calls"],
            "keyboard_state_hex": keyboard_state.hex(),
            "mouse_state_hex": mouse_state.hex(),
        })
    return rows


def run_composed_spec(pe_path, spec):
    validate_dispatch_spec(spec)
    rows = []
    for sequence_index, sequence in enumerate(spec["sequences"]):
        originals = run_original_sequence(
            pe_path,
            sequence["initial"]["keyboard"],
            sequence["initial"]["mouse"],
            sequence["events"],
            sequence["callbacks"],
        )
        for event_index, (event, original) in enumerate(zip(sequence["events"], originals)):
            original["sequence"] = sequence_index
            original["event"] = event_index
            original["inputs"] = event
            rows.append(original)
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--pe", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--model-exe")
    parser.add_argument("--spec")
    args = parser.parse_args()
    if args.spec:
        spec_bytes = Path(args.spec).read_bytes()
        spec = json.loads(spec_bytes)
        rows = run_composed_spec(args.pe, spec)
        result = {
            "sequences": len(spec["sequences"]),
            "cases": len(rows),
            "rows": rows,
            "caseSpecSha256": hashlib.sha256(spec_bytes).hexdigest(),
            "expected_esp": EXPECTED_ESP,
        }
        if args.model_exe:
            completed = run_wine(args.model_exe)
            if completed.returncode != 0:
                raise RuntimeError(f"compiled model failed: {completed.stderr}")
            model_rows = parse_hex_rows(
                completed.stdout,
                columns=27,
                state_bytes=callback0.STATE_SIZE + callback1.CALLBACK1_STATE_SIZE,
            )
            if len(model_rows) != len(rows):
                raise RuntimeError(
                    f"compiled model row count {len(model_rows)} != original case count {len(rows)}"
                )
            all_match = True
            for original, (numbers, state) in zip(rows, model_rows):
                event = original["inputs"]
                mismatches = compare_row(original, numbers, state)
                mismatches.extend(compare_inputs(
                    numbers, event, original["sequence"], original["event"]
                ))
                original["model"] = {"numbers": numbers, "state_hex": state.hex()}
                original["mismatches"] = mismatches
                if mismatches:
                    all_match = False
            result["all_match"] = all_match
        else:
            result["all_match"] = None
        Path(args.output).write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
        print(json.dumps({
            "sequences": result["sequences"],
            "cases": result["cases"],
            "all_match": result["all_match"],
        }))
        return 0 if result["all_match"] is not False else 1
    keyboard_initial = {
        "down_counter": 0,
        "up_counter": 0,
        "guard": 1,
        "record_byte": 0xA5,
        "unrelated_byte": 0x5A,
    }
    mouse_initial = {
        "records": [
            {"last": 100, "state": 0x01000000},
            {"last": 401, "state": 0},
            {"last": 0, "state": 0x01000000},
        ],
        "scalar": 5,
        "unrelated_bytes": [0x5A] * callback1.UNRELATED_BYTES,
    }
    event = {
        "message": 0x100,
        "wParam": 0,
        "lParam": 0x001D0000,
        "negativeKeyState": 0,
        "qpcEnabled": 0,
        "qpc": 0,
        "baseline": 0,
        "divisor": 10,
    }
    result = run_original_event(args.pe, keyboard_initial, mouse_initial, event)
    result["sequence"] = 0
    result["event"] = 0
    result["inputs"] = event
    if args.model_exe:
        completed = run_wine(args.model_exe)
        if completed.returncode != 0:
            raise RuntimeError(f"compiled model failed: {completed.stderr}")
        rows = parse_hex_rows(
            completed.stdout,
            columns=27,
            state_bytes=callback0.STATE_SIZE + callback1.CALLBACK1_STATE_SIZE,
        )
        if len(rows) != 1:
            raise RuntimeError(f"expected one compiled model row, got {len(rows)}")
        mismatches = compare_row(result, rows[0][0], rows[0][1])
        mismatches.extend(compare_inputs(rows[0][0], event))
        result["comparison"] = {"all_match": not mismatches, "mismatches": mismatches}
        if mismatches:
            raise RuntimeError("composed dispatcher mismatch: " + "; ".join(mismatches))
    Path(args.output).write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
