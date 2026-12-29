#!/usr/bin/env python3
"""Generate bounded composed input fixtures from existing dispatch/consumer specs."""
import argparse
import json
import re
from pathlib import Path

from wave296_generate_dispatch_cases import (
    normalize_event,
    pack_keyboard,
    pack_mouse,
    mouse_unrelated,
    validate_callbacks,
)

MASK32 = 0xFFFFFFFF
MASK64 = 0xFFFFFFFFFFFFFFFF
INPUT_STATE_SIZE = 537
CALLBACK1_STATE_SIZE = 44
DEFAULT_HWND = 0x12345678


def normalize_consumer_event(event):
    normalized = normalize_event(event, keyboard=True)
    normalized.update({
        "hwnd": event["hwnd"],
        "immResult": event["immResult"],
        "defResult": event["defResult"],
        "asyncResult": event["asyncResult"],
    })
    for key in ("hwnd", "immResult", "defResult", "asyncResult"):
        value = normalized[key]
        if type(value) is not int or not 0 <= value <= MASK32:
            raise ValueError(f"{key} must be an unsigned 32-bit integer")
    if normalized["asyncResult"] not in (0, 0x8000):
        raise ValueError("asyncResult is outside the controlled 0/0x8000 domain")
    if bool(normalized["asyncResult"] & 0x8000) != bool(normalized["negativeKeyState"]):
        raise ValueError("negativeKeyState and asyncResult disagree")
    return normalized


def make_sequence(name, callbacks, keyboard_initial, mouse_initial,
                  consumer_initial, events):
    validate_callbacks(callbacks)
    shared = mouse_unrelated(mouse_initial)
    keyboard_initial = dict(keyboard_initial)
    keyboard_initial["unrelated_bytes"] = list(shared)
    return {
        "name": name,
        "callbacks": callbacks,
        "initial": {
            "keyboard": keyboard_initial,
            "mouse": mouse_initial,
            "consumer": consumer_initial,
        },
        "events": events,
    }


def default_consumer_event(event):
    normalized = normalize_event(event, keyboard=True)
    normalized.update({
        "hwnd": DEFAULT_HWND,
        "immResult": 0,
        "defResult": 0,
        "asyncResult": 0x8000 if normalized["negativeKeyState"] else 0,
    })
    return normalized


def build_composed():
    dispatch_spec = json.loads(Path(__file__).with_name(
        "wave296_callback1_dispatch_cases.json").read_text())
    consumer_spec = json.loads(Path(__file__).with_name(
        "wave298_window_consumer_cases.json").read_text())
    dispatch_sequences = dispatch_spec["sequences"]
    first = dispatch_sequences[0]
    sequences = []
    for sequence in dispatch_sequences:
        events = [default_consumer_event(event) for event in sequence["events"]]
        sequences.append(make_sequence(
            "composed_" + sequence["name"],
            sequence["callbacks"],
            sequence["initial"]["keyboard"],
            sequence["initial"]["mouse"],
            {"initialFocusFlag": 0, "initial41cFlag": 0},
            events,
        ))
    for case in consumer_spec["cases"]:
        event = dict(case)
        event["negativeKeyState"] = 1 if case["asyncResult"] & 0x8000 else 0
        event["qpcEnabled"] = 0
        event["qpc"] = 0
        event["baseline"] = 0
        event["divisor"] = 10
        sequences.append(make_sequence(
            "consumer_" + case["name"],
            [],
            first["initial"]["keyboard"],
            first["initial"]["mouse"],
            {"initialFocusFlag": case["initialFocusFlag"],
             "initial41cFlag": case["initial41cFlag"]},
            [normalize_consumer_event(event)],
        ))
    by_name = {case["name"]: case for case in consumer_spec["cases"]}
    for name, callbacks, case_name in (
        ("composed_keyboard_consumer_104", [0], "msg104_async_neg"),
        ("composed_mouse_consumer_104", [1], "msg104_async_neg"),
        ("composed_both_consumer_6", [0, 1], "msg6_low1"),
    ):
        case = by_name[case_name]
        event = dict(case)
        event["negativeKeyState"] = 1 if case["asyncResult"] & 0x8000 else 0
        event["qpcEnabled"] = 0
        event["qpc"] = 0
        event["baseline"] = 0
        event["divisor"] = 10
        sequences.append(make_sequence(
            name,
            callbacks,
            first["initial"]["keyboard"],
            first["initial"]["mouse"],
            {"initialFocusFlag": case["initialFocusFlag"],
             "initial41cFlag": case["initial41cFlag"]},
            [normalize_consumer_event(event)],
        ))
    return {"sequences": sequences}


def validate_spec(spec):
    if not isinstance(spec, dict) or not isinstance(spec.get("sequences"), list):
        raise ValueError("spec must contain a sequences list")
    if not spec["sequences"]:
        raise ValueError("spec must contain at least one sequence")
    names = set()
    for sequence in spec["sequences"]:
        if not isinstance(sequence, dict) or not isinstance(sequence.get("name"), str):
            raise ValueError("each sequence needs a string name")
        name = sequence["name"]
        if not name or name in names:
            raise ValueError(f"duplicate or empty sequence name: {name!r}")
        if re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]*", name) is None:
            raise ValueError(f"sequence name is not safe for a C comment: {name!r}")
        names.add(name)
        validate_callbacks(sequence.get("callbacks"))
        initial = sequence.get("initial")
        if not isinstance(initial, dict) or not isinstance(initial.get("keyboard"), dict) \
                or not isinstance(initial.get("mouse"), dict) \
                or not isinstance(initial.get("consumer"), dict):
            raise ValueError(f"sequence {name} needs keyboard, mouse, and consumer initial state")
        try:
            shared = mouse_unrelated(initial["mouse"])
            pack_keyboard(initial["keyboard"], shared)
            pack_mouse(initial["mouse"])
            for key in ("initialFocusFlag", "initial41cFlag"):
                value = initial["consumer"][key]
                if type(value) is not int or not 0 <= value <= 255:
                    raise ValueError(f"{key} must be a byte")
        except (KeyError, TypeError) as error:
            raise ValueError(f"sequence {name} has invalid initial state") from error
        events = sequence.get("events")
        if not isinstance(events, list) or not events:
            raise ValueError(f"sequence {name} must contain at least one event")
        for event in events:
            if not isinstance(event, dict):
                raise ValueError(f"sequence {name} contains a non-object event")
            try:
                normalize_consumer_event(event)
            except (KeyError, TypeError) as error:
                raise ValueError(f"sequence {name} contains an invalid event") from error
    return spec


def byte_array(lines, name, data):
    lines.append(f"static const uint8_t {name}[] = {{")
    for offset in range(0, len(data), 16):
        chunk = data[offset:offset + 16]
        lines.append("    " + ", ".join(f"0x{value:02x}u" for value in chunk) + ",")
    lines.append("};")
    lines.append("")


def make_header(spec):
    validate_spec(spec)
    initial = bytearray()
    callbacks = bytearray()
    events = []
    descriptors = []
    for sequence in spec["sequences"]:
        keyboard_offset = len(initial)
        initial += pack_keyboard(
            sequence["initial"]["keyboard"],
            mouse_unrelated(sequence["initial"]["mouse"]),
        )
        mouse_offset = len(initial)
        initial += pack_mouse(sequence["initial"]["mouse"])
        callbacks_offset = len(callbacks)
        callbacks += bytes(sequence["callbacks"])
        event_offset = len(events)
        events.extend(normalize_consumer_event(event) for event in sequence["events"])
        descriptors.append({
            "keyboard_offset": keyboard_offset,
            "mouse_offset": mouse_offset,
            "callbacks_offset": callbacks_offset,
            "event_offset": event_offset,
            "callback_count": len(sequence["callbacks"]),
            "event_count": len(sequence["events"]),
            "initialFocusFlag": sequence["initial"]["consumer"]["initialFocusFlag"],
            "initial41cFlag": sequence["initial"]["consumer"]["initial41cFlag"],
        })
    lines = [
        "/* Generated from existing dispatch and consumer fixtures; do not edit. */",
        "#ifndef WAVE299_COMPOSED_INPUT_CASES_GENERATED_H",
        "#define WAVE299_COMPOSED_INPUT_CASES_GENERATED_H",
        "",
        "typedef struct {",
        "    uint32_t message;",
        "    uint32_t wparam;",
        "    uint32_t lparam;",
        "    uint32_t negative;",
        "    uint32_t qpc_enabled;",
        "    uint64_t qpc;",
        "    uint64_t baseline;",
        "    uint64_t divisor;",
        "    uint32_t hwnd;",
        "    uint32_t imm_result;",
        "    uint32_t def_result;",
        "    uint32_t async_result;",
        "} test_composed_event;",
        "",
        "typedef struct {",
        "    uint32_t keyboard_offset;",
        "    uint32_t mouse_offset;",
        "    uint32_t callbacks_offset;",
        "    uint32_t event_offset;",
        "    uint32_t callback_count;",
        "    uint32_t event_count;",
        "    uint32_t initial_focus_flag;",
        "    uint32_t initial_41c_flag;",
        "} test_composed_sequence;",
        "",
    ]
    byte_array(lines, "wave299_composed_initial_bytes", bytes(initial))
    byte_array(lines, "wave299_composed_callbacks", bytes(callbacks))
    lines.append("static const test_composed_event wave299_composed_events[] = {")
    for event in events:
        lines.append(
            "    {0x%(message)08xu, 0x%(wParam)08xu, 0x%(lParam)08xu, "
            "0x%(negativeKeyState)08xu, 0x%(qpcEnabled)08xu, "
            "0x%(qpc)016xull, 0x%(baseline)016xull, 0x%(divisor)016xull, "
            "0x%(hwnd)08xu, 0x%(immResult)08xu, 0x%(defResult)08xu, "
            "0x%(asyncResult)08xu}," % event
        )
    lines += ["};", "", "static const test_composed_sequence wave299_composed_sequences[] = {"]
    for descriptor in descriptors:
        lines.append(
            "    {0x%(keyboard_offset)08xu, 0x%(mouse_offset)08xu, "
            "0x%(callbacks_offset)08xu, 0x%(event_offset)08xu, "
            "0x%(callback_count)08xu, 0x%(event_count)08xu, "
            "0x%(initialFocusFlag)02xu, 0x%(initial41cFlag)02xu}," % descriptor
        )
    lines += [
        "};",
        "",
        "#define WAVE299_COMPOSED_SEQUENCE_COUNT "
        f"{len(descriptors)}u",
        "#define WAVE299_COMPOSED_EVENT_COUNT "
        f"{len(events)}u",
        "#endif",
        "",
    ]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--spec", help="output spec path (regression-compatible alias)")
    parser.add_argument("--output-spec")
    parser.add_argument("--output-header", required=True)
    args = parser.parse_args()
    spec = validate_spec(build_composed())
    header = make_header(spec)
    spec_name = args.output_spec or args.spec
    if not spec_name:
        parser.error("an output spec path is required")
    spec_output = Path(spec_name)
    header_output = Path(args.output_header)
    spec_output.parent.mkdir(parents=True, exist_ok=True)
    header_output.parent.mkdir(parents=True, exist_ok=True)
    spec_output.write_text(json.dumps(spec, indent=2, sort_keys=True) + "\n")
    header_output.write_text(header)
    print(json.dumps({
        "sequences": len(spec["sequences"]),
        "events": sum(len(sequence["events"]) for sequence in spec["sequences"]),
        "spec": str(spec_output),
        "header": str(header_output),
    }, sort_keys=True))


if __name__ == "__main__":
    main()
