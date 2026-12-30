#!/usr/bin/env python3
"""Bounded composed keyboard/mouse dispatcher and window-consumer differential."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys

from unicorn import Uc, UcError, UC_ARCH_X86, UC_MODE_32, UC_PROT_ALL, UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP

from pe_differential_common import (
    map_pe,
    parse_hex_rows,
    pe_layout,
    read_verified_pe,
    run_wine,
    verify_pe_sha256,
)
import wave291_callback0_persistent_diff as callback0
import wave296_callback1_persistent_diff as callback1
from wave299_generate_composed_input_cases import validate_spec

DISPATCH_ENTRY = 0x00BFA000
DISPATCH_LOOP_END = 0x00BFA03C
DISPATCH_TABLE = 0x02346D18
DISPATCH_COUNT = 0x0252A420
STACK = 0x10000000
STACK_SIZE = 0x20000
STACK_TOP = 0x10018000
STUB_BASE = 0x20000000
# One 4 KiB stub page per event; 16 MiB covers the 2,048-event long replay.
STUB_REGION_SIZE = 0x1000000
RETURN_SENTINEL = 0x30000000
EXPECTED_ESP = STACK_TOP + 20
FLAG_FOCUS = 0x0252A406
HWND_GLOBAL = 0x0252A414
FLAG_41C = 0x0252A41C
HELPER_50 = 0x00BF9F50
HELPER_20 = 0x00BF9F20
HELPER20_GLOBAL = 0x0252A410
POST_MESSAGE_IAT = 0x00DB828C
IMM_IAT = 0x00DB8048
DEF_IAT = 0x00DB82CC
FOCUS_IAT = 0x00DB8280
ASYNC_IAT = 0x00DB82D0
EXTRA_IAT = 0x00DB83B4
MASK32 = 0xFFFFFFFF
UNUSED_ORDER = 0xFFFFFFFF
PE_SHA256 = callback1.PE_SHA256
DEFAULT_PE = callback1.DEFAULT_PE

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
    "sequence", "event", "callback_count", "order0", "order1",
    "message", "wParam", "lParam", "negativeKeyState", "qpcEnabled",
    "qpc_lo", "qpc_hi", "baseline_lo", "baseline_hi", "divisor_lo", "divisor_hi",
    "hwnd", "immResult", "defResult", "asyncResult",
    "keyboard_target", "keyboard_api_calls", "keyboard_helper_calls",
    "mouse_target", "mouse_common", "mouse_helper_seen", "mouse_helper_index",
    "mouse_enter_stubs", "mouse_leave_stubs", "mouse_qpc_stubs", "mouse_internal_calls",
    "consumer_result", "consumer_flag_focus", "consumer_flag_41c", "consumer_call_count",
    "consumer_call0", "consumer_call1", "consumer_call2", "consumer_call3",
    "consumer_call4", "consumer_call5", "consumer_call6", "consumer_call7",
    "helper20_global", "post_message_result",
    "post_message_argument0", "post_message_argument1",
    "post_message_argument2", "post_message_argument3",
    "post_message_call_count",
]
NUMERIC_FIELDS = len(FIELD_NAMES)
ROW_COLUMNS = NUMERIC_FIELDS + 1
STATE_BYTES = callback0.STATE_SIZE + callback1.CALLBACK1_STATE_SIZE + 2


def mov_eax_ret(value, cleanup):
    if cleanup == 0x10:
        return b"\xb8" + struct.pack("<I", value & MASK32) + b"\xc2\x10\x00"
    if cleanup == 4:
        return b"\xb8" + struct.pack("<I", value & MASK32) + b"\xc2\x04\x00"
    raise ValueError("unsupported stub cleanup")


def install_event_stubs(uc, event, event_index):
    stub = STUB_BASE + (event_index + 1) * 0x1000
    stubs = {
        "imm": stub,
        "def": stub + 0x10,
        "focus": stub + 0x20,
        "async": stub + 0x30,
        "extra": stub + 0x40,
        "enter": stub + 0x100,
        "leave": stub + 0x104,
        "qpc": stub + 0x108,
        "post_message": stub + 0x50,
    }
    uc.mem_write(stubs["imm"], mov_eax_ret(event["immResult"], 0x10))
    uc.mem_write(stubs["def"], mov_eax_ret(event["defResult"], 0x10))
    uc.mem_write(stubs["focus"], mov_eax_ret(0, 4))
    uc.mem_write(stubs["async"], mov_eax_ret(event["asyncResult"], 4))
    uc.mem_write(stubs["extra"], mov_eax_ret(0, 4))
    uc.mem_write(stubs["enter"], b"\xc2\x04\x00")
    uc.mem_write(stubs["leave"], b"\xc2\x04\x00")
    uc.mem_write(stubs["qpc"], b"\xc2\x04\x00")
    uc.mem_write(stubs["post_message"], mov_eax_ret(event["defResult"], 0x10))
    uc.mem_write(HELPER_50, b"\xc3")
    for iat, address in (
        (IMM_IAT, stubs["imm"]),
        (DEF_IAT, stubs["def"]),
        (FOCUS_IAT, stubs["focus"]),
        (ASYNC_IAT, stubs["async"]),
        (EXTRA_IAT, stubs["extra"]),
        (POST_MESSAGE_IAT, stubs["post_message"]),
        (callback1.IAT_ENTER, stubs["enter"]),
        (callback1.IAT_LEAVE, stubs["leave"]),
        (callback1.IAT_QPC, stubs["qpc"]),
        (callback0.IAT_KEY_STATE, stubs["async"]),
    ):
        uc.mem_write(iat, struct.pack("<I", address))
    uc.mem_write(callback1.QPC_DISABLE, bytes([1 if event["qpcEnabled"] else 0]))
    uc.mem_write(callback1.QPC_BASELINE, struct.pack("<Q", event["baseline"] & callback1.MASK64))
    uc.mem_write(callback1.QPC_DIVISOR, struct.pack("<Q", event["divisor"] & callback1.MASK64))
    return stubs


def consumer_call_map(stubs):
    return {
        stubs["imm"]: CALL_IMM,
        stubs["def"]: CALL_DEF,
        stubs["focus"]: CALL_FOCUS,
        stubs["async"]: CALL_ASYNC,
        stubs["extra"]: CALL_EXTRA,
        HELPER_50: CALL_HELPER_50,
        HELPER_20: CALL_HELPER_20,
    }


def original_numbers(sequence_index, event_index, sequence, event, current,
                     result, flags, calls, helper_global, post_message_result,
                     post_message_calls):
    order = [UNUSED_ORDER, UNUSED_ORDER]
    for index, name in enumerate(current["order"][:2]):
        order[index] = 0 if name == "keyboard" else 1
    mouse_target = (
        (current["mouse_target"] or callback1.COMMON_TARGET)
        if current["mouse_called"] else 0
    )
    padded = list(calls[:8]) + [0] * (8 - len(calls[:8]))
    post_message_arguments = (
        list(post_message_calls[0]) if post_message_calls else [0, 0, 0, 0]
    )
    return [
        sequence_index, event_index, len(sequence["callbacks"]), order[0], order[1],
        event["message"], event["wParam"], event["lParam"],
        event["negativeKeyState"], event["qpcEnabled"],
        event["qpc"] & MASK32, (event["qpc"] >> 32) & MASK32,
        event["baseline"] & MASK32, (event["baseline"] >> 32) & MASK32,
        event["divisor"] & MASK32, (event["divisor"] >> 32) & MASK32,
        event["hwnd"], event["immResult"], event["defResult"], event["asyncResult"],
        current["keyboard_target"], current["keyboard_api_calls"],
        current["keyboard_helper_calls"], mouse_target, current["mouse_common"],
        current["mouse_helper_seen"],
        current["mouse_helper_indices"][0] if current["mouse_helper_indices"] else 0,
        current["mouse_enter_stubs"], current["mouse_leave_stubs"],
        current["mouse_qpc_stubs"], current["mouse_internal_calls"],
        result, flags[0], flags[1], len(calls), *padded,
        helper_global, post_message_result, *post_message_arguments,
        len(post_message_calls),
    ]


def run_original_sequence(data, image_base, sections, sequence, sequence_index):
    uc = Uc(UC_ARCH_X86, UC_MODE_32)
    map_pe(uc, data, image_base, sections, UC_PROT_ALL)
    uc.mem_map(STACK, STACK_SIZE, UC_PROT_ALL)
    uc.mem_map(STUB_BASE, STUB_REGION_SIZE, UC_PROT_ALL)
    callback0.write_initial_state(uc, sequence["initial"]["keyboard"])
    mouse_bytes = callback1.initial_state_bytes(sequence["initial"]["mouse"])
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
        callback0.ENTRY if callback == 0 else callback1.ENTRY
        for callback in sequence["callbacks"]
    ]
    if table_entries:
        uc.mem_write(DISPATCH_TABLE, struct.pack("<" + "I" * len(table_entries), *table_entries))
    uc.mem_write(DISPATCH_COUNT, struct.pack("<I", len(sequence["callbacks"])))
    uc.mem_write(FLAG_FOCUS, bytes([sequence["initial"]["consumer"]["initialFocusFlag"]]))
    uc.mem_write(FLAG_41C, bytes([sequence["initial"]["consumer"]["initial41cFlag"]]))
    current = {}

    def hook_code(_uc, address, _size, _user_data):
        if address == DISPATCH_LOOP_END:
            current["post_loop"] = True
        if address == callback0.ENTRY:
            current["order"].append("keyboard")
        elif address == callback1.ENTRY:
            current["order"].append("mouse")
            current["mouse_called"] = 1
        if address in (callback0.DOWN_TARGET, callback0.UP_TARGET):
            current["keyboard_target"] = address
        if address == callback0.HELPER:
            current["keyboard_helper_calls"] += 1
        if address == current.get("async_stub") and not current.get("post_loop"):
            current["keyboard_api_calls"] += 1
        if address in callback1.TARGETS:
            if address == callback1.COMMON_TARGET:
                current["mouse_common"] = 1
            else:
                current["mouse_target"] = address
        if address == callback1.HELPER:
            current["mouse_helper_seen"] = 1
            current["mouse_helper_indices"].append(_uc.reg_read(UC_X86_REG_ESI))
        if address == callback1.INTERNAL_DIVISION:
            current["mouse_internal_calls"] += 1
        if address == current.get("enter_stub"):
            current["mouse_enter_stubs"] += 1
        if address == current.get("leave_stub"):
            current["mouse_leave_stubs"] += 1
        if address == current.get("qpc_stub"):
            current["mouse_qpc_stubs"] += 1
            esp = _uc.reg_read(UC_X86_REG_ESP)
            pointer = struct.unpack("<I", _uc.mem_read(esp + 4, 4))[0]
            _uc.mem_write(pointer, struct.pack("<Q", current["qpc_value"]))
            _uc.reg_write(UC_X86_REG_EAX, 1)
        if current.get("post_loop"):
            if address == current.get("post_message_stub"):
                esp = _uc.reg_read(UC_X86_REG_ESP)
                arguments = struct.unpack("<4I", _uc.mem_read(esp + 4, 16))
                current["post_message_calls"].append(arguments)
            if address == current.get("post_message_stub") + 5:
                current["post_message_results"].append(_uc.reg_read(UC_X86_REG_EAX))
            call = current.get("call_map", {}).get(address)
            if call is not None:
                current["consumer_calls"].append(call)

    uc.hook_add(UC_HOOK_CODE, hook_code)
    rows = []
    for event_index, event in enumerate(sequence["events"]):
        stubs = install_event_stubs(uc, event, event_index)
        current.clear()
        current.update({
            "stubs": stubs,
            "call_map": consumer_call_map(stubs),
            "async_stub": stubs["async"],
            "enter_stub": stubs["enter"],
            "leave_stub": stubs["leave"],
            "qpc_stub": stubs["qpc"],
            "post_message_stub": stubs["post_message"],
            "post_message_calls": [],
            "post_message_results": [],
            "qpc_value": event["qpc"] & callback1.MASK64,
            "post_loop": False,
            "order": [],
            "keyboard_target": 0,
            "keyboard_api_calls": 0,
            "keyboard_helper_calls": 0,
            "mouse_target": 0,
            "mouse_called": 0,
            "mouse_common": 0,
            "mouse_helper_seen": 0,
            "mouse_helper_indices": [],
            "mouse_enter_stubs": 0,
            "mouse_leave_stubs": 0,
            "mouse_qpc_stubs": 0,
            "mouse_internal_calls": 0,
            "consumer_calls": [],
        })
        uc.mem_write(HWND_GLOBAL, struct.pack("<I", event["hwnd"]))
        uc.mem_write(HELPER20_GLOBAL, struct.pack("<I", event["hwnd"]))
        uc.mem_write(STACK_TOP, struct.pack(
            "<5I", RETURN_SENTINEL, event["hwnd"], event["message"],
            event["wParam"], event["lParam"],
        ))
        uc.reg_write(UC_X86_REG_ESP, STACK_TOP)
        try:
            uc.emu_start(DISPATCH_ENTRY, RETURN_SENTINEL, count=100000)
        except UcError as error:
            raise RuntimeError(
                f"original composed emulation failed for sequence {sequence_index}, "
                f"event {event_index}: {error}"
            ) from error
        eip = uc.reg_read(UC_X86_REG_EIP)
        esp = uc.reg_read(UC_X86_REG_ESP)
        if eip != RETURN_SENTINEL or esp != EXPECTED_ESP:
            raise RuntimeError(
                f"composed event did not return cleanly: eip={eip:#x}, esp={esp:#x}, "
                f"expected_esp={EXPECTED_ESP:#x}"
            )
        result = uc.reg_read(UC_X86_REG_EAX)
        flags = (uc.mem_read(FLAG_FOCUS, 1)[0], uc.mem_read(FLAG_41C, 1)[0])
        calls = list(current["consumer_calls"])
        keyboard_state = callback0.canonical_state(uc)
        mouse_state = (
            bytes(uc.mem_read(callback1.RECORD_BASE, callback1.RECORD_BYTES))
            + bytes(uc.mem_read(callback1.SCALAR, callback1.SCALAR_BYTES))
            + bytes(uc.mem_read(callback1.UNRELATED, callback1.UNRELATED_BYTES))
        )
        state = keyboard_state + mouse_state + bytes(flags)
        helper_global = struct.unpack("<I", uc.mem_read(HELPER20_GLOBAL, 4))[0]
        post_message_result = (
            current["post_message_results"][0]
            if current["post_message_results"] else event["defResult"]
        )
        rows.append({
            "numbers": original_numbers(
                sequence_index, event_index, sequence, event, current, result, flags, calls,
                helper_global, post_message_result, current["post_message_calls"]
            ),
            "state_hex": state.hex(),
            "eip": eip,
            "esp": esp,
            "calls": [CALL_NAMES[call] for call in calls],
        })
    return rows


def run_original_spec(pe_path, spec):
    validate_spec(spec)
    verify_pe_sha256(pe_path, PE_SHA256)
    data = read_verified_pe(pe_path)
    image_base, sections = pe_layout(data)
    rows = []
    for sequence_index, sequence in enumerate(spec["sequences"]):
        rows.extend(run_original_sequence(data, image_base, sections, sequence, sequence_index))
    return rows


def compare_row(original, numbers, state):
    mismatches = []
    if len(numbers) != NUMERIC_FIELDS:
        mismatches.append(f"expected {NUMERIC_FIELDS} numeric fields, got {len(numbers)}")
    for index, (expected, actual) in enumerate(zip(original["numbers"], numbers)):
        if expected != actual:
            name = FIELD_NAMES[index] if index < len(FIELD_NAMES) else str(index)
            mismatches.append(
                f"field {index} ({name}): original={expected:#x}, model={actual:#x}"
            )
    if original["state_hex"] != state.hex():
        mismatches.append(
            f"state: original={original['state_hex']}, model={state.hex()}"
        )
    return mismatches


def run_compiled_model(executable, expected_rows):
    completed = run_wine(executable)
    if completed.returncode != 0:
        raise RuntimeError(f"Wine model failed: {completed.stderr}\n{completed.stdout}")
    rows = parse_hex_rows(completed.stdout, ROW_COLUMNS, STATE_BYTES)
    if len(rows) != expected_rows:
        raise RuntimeError(f"model emitted {len(rows)} rows, expected {expected_rows}")
    return rows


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
    originals = run_original_spec(args.pe, spec)
    model_rows = run_compiled_model(args.model_exe, len(originals))
    mismatches = []
    model_output = []
    for original, (numbers, state) in zip(originals, model_rows):
        model_output.append({"numbers": numbers, "state_hex": state.hex()})
        mismatches.extend(compare_row(original, numbers, state))
        if original["eip"] != RETURN_SENTINEL or original["esp"] != EXPECTED_ESP:
            mismatches.append("original return sentinel or stack mismatch")
    proof = {
        "pe": args.pe,
        "pe_sha256": pe_hash,
        "spec": str(spec_path),
        "spec_sha256": hashlib.sha256(spec_bytes).hexdigest(),
        "scope": "composed keyboard/mouse dispatcher and window consumer; valid callback tables; shared async stub",
        "sequences": len(spec["sequences"]),
        "cases": len(originals),
        "all_match": not mismatches,
        "mismatches": mismatches,
        "original": originals,
        "model": model_output,
    }
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(proof, indent=2, sort_keys=True) + "\n")
    print(json.dumps({
        "sequences": len(spec["sequences"]),
        "cases": len(originals),
        "all_match": not mismatches,
        "mismatches": len(mismatches),
    }, sort_keys=True))
    if mismatches:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
