#!/usr/bin/env python3
"""Generate composed callback-0/callback-1 dispatcher fixtures and C tables."""
import argparse
import json
from pathlib import Path
import struct

MASK32 = 0xFFFFFFFF
MASK64 = 0xFFFFFFFFFFFFFFFF
RECORD_BYTES = 24
UNRELATED_BYTES = 16
INPUT_STATE_SIZE = 537
CALLBACK1_STATE_SIZE = 44


def mouse_unrelated(initial):
    unrelated = initial.get("unrelated_bytes")
    if unrelated is None:
        unrelated = [initial.get("unrelated_byte", 0)] * UNRELATED_BYTES
    if len(unrelated) != UNRELATED_BYTES or any(
        type(value) is not int or not 0 <= value <= 255 for value in unrelated
    ):
        raise ValueError("unrelated bytes must contain exactly 16 values in 0..255")
    return bytes(unrelated)


def pack_mouse(initial):
    records = initial["records"]
    if len(records) != 3:
        raise ValueError("callback-1 state requires exactly three records")
    packed = bytearray()
    for record in records:
        for key in ("last", "state"):
            value = record[key]
            if type(value) is not int or not 0 <= value <= MASK32:
                raise ValueError(f"record {key} must be an unsigned 32-bit integer")
            packed += struct.pack("<I", value)
    scalar = initial["scalar"]
    if type(scalar) is not int or not 0 <= scalar <= MASK32:
        raise ValueError("scalar must be an unsigned 32-bit integer")
    packed += struct.pack("<I", scalar)
    packed += mouse_unrelated(initial)
    if len(packed) != CALLBACK1_STATE_SIZE:
        raise ValueError("callback-1 initial state has the wrong size")
    return bytes(packed)


def pack_keyboard(initial, shared_unrelated):
    down_counter = initial["down_counter"]
    up_counter = initial["up_counter"]
    if type(down_counter) is not int or not 0 <= down_counter <= MASK32:
        raise ValueError("down_counter must be an unsigned 32-bit integer")
    if type(up_counter) is not int or not 0 <= up_counter <= MASK32:
        raise ValueError("up_counter must be an unsigned 32-bit integer")
    guard = initial.get("guard", 1)
    down_record = initial.get("down_record_byte", initial["record_byte"])
    up_record = initial.get("up_record_byte", initial["record_byte"])
    if any(type(value) is not int or not 0 <= value <= 255 for value in (guard, down_record, up_record)):
        raise ValueError("keyboard byte values must be in 0..255")
    return b"".join([
        struct.pack("<I", down_counter),
        struct.pack("<I", up_counter),
        bytes([guard]),
        bytes([down_record]) * 256,
        bytes([up_record]) * 256,
        shared_unrelated,
    ])


def normalize_event(event, keyboard=False):
    normalized = {
        "message": event["message"],
        "wParam": event["wParam"],
        "lParam": event["lParam"],
        "negativeKeyState": event.get("negativeKeyState", 0) if keyboard else 0,
        "qpcEnabled": event.get("qpcEnabled", 0),
        "qpc": event.get("qpc", 0),
        "baseline": event.get("baseline", 0),
        "divisor": event.get("divisor", 10),
    }
    for key in ("message", "wParam", "lParam", "negativeKeyState", "qpcEnabled"):
        if type(normalized[key]) is not int or not 0 <= normalized[key] <= MASK32:
            raise ValueError(f"{key} must be an unsigned 32-bit integer")
    for key in ("qpc", "baseline", "divisor"):
        if type(normalized[key]) is not int or not 0 <= normalized[key] <= MASK64:
            raise ValueError(f"{key} must be an unsigned 64-bit integer")
    return normalized


def validate_callbacks(callbacks):
    if not isinstance(callbacks, list) or len(callbacks) > 2:
        raise ValueError("composed dispatcher supports at most two callbacks")
    if any(type(callback) is not int or callback not in (0, 1) for callback in callbacks):
        raise ValueError("callback values must be integer keyboard=0 or mouse=1")
    if len(set(callbacks)) != len(callbacks):
        raise ValueError("duplicate callbacks are not valid composed fixtures")
    return callbacks


def make_sequence(name, keyboard_initial, mouse_initial, callbacks, events):
    validate_callbacks(callbacks)
    shared = mouse_unrelated(mouse_initial)
    keyboard_initial = dict(keyboard_initial)
    keyboard_initial["unrelated_bytes"] = list(shared)
    return {
        "name": name,
        "callbacks": callbacks,
        "initial": {"keyboard": keyboard_initial, "mouse": mouse_initial},
        "events": events,
    }


def build_composed():
    keyboard_spec = json.loads(Path(__file__).with_name("wave291_callback0_persistent_cases.json").read_text())
    mouse_spec = json.loads(Path(__file__).with_name("wave296_callback1_persistent_cases.json").read_text())
    keyboard_sequences = keyboard_spec["sequences"]
    mouse_sequences = mouse_spec["sequences"]
    sequences = []
    for index, mouse_sequence in enumerate(mouse_sequences):
        keyboard_sequence = keyboard_sequences[index] if index < len(keyboard_sequences) else keyboard_sequences[0]
        keyboard_events = [normalize_event(event, keyboard=True) for event in keyboard_sequence["events"]]
        mouse_events = [normalize_event(event) for event in mouse_sequence["events"]]
        sequences.append(make_sequence(
            "dispatch_" + mouse_sequence["name"],
            keyboard_sequence["initial"],
            mouse_sequence["initial"],
            [0, 1] if index % 2 == 0 else [1, 0],
            keyboard_events + mouse_events,
        ))
    first_keyboard = keyboard_sequences[0]
    first_mouse = mouse_sequences[0]
    boundary_event = normalize_event({
        "message": 0x100,
        "wParam": 0,
        "lParam": 0x001D0000,
        "negativeKeyState": 0,
    }, keyboard=True)
    sequences.append(make_sequence(
        "dispatch_count_zero", first_keyboard["initial"], first_mouse["initial"], [], [boundary_event]
    ))
    sequences.append(make_sequence(
        "dispatch_count_one_keyboard",
        first_keyboard["initial"],
        first_mouse["initial"],
        [0],
        [boundary_event, normalize_event(first_mouse["events"][0])],
    ))
    sequences.append(make_sequence(
        "dispatch_count_one_mouse",
        first_keyboard["initial"],
        first_mouse["initial"],
        [1],
        [normalize_event(first_mouse["events"][0])],
    ))
    return {"sequences": sequences}


def byte_array(lines, name, data):
    lines.append(f"static const uint8_t {name}[] = {{")
    for offset in range(0, len(data), 16):
        chunk = data[offset:offset + 16]
        lines.append("    " + ", ".join(f"0x{value:02x}u" for value in chunk) + ",")
    lines.append("};")
    lines.append("")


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
        names.add(name)
        validate_callbacks(sequence.get("callbacks"))
        initial = sequence.get("initial")
        if not isinstance(initial, dict) or not isinstance(initial.get("keyboard"), dict) \
                or not isinstance(initial.get("mouse"), dict):
            raise ValueError(f"sequence {name} needs keyboard and mouse initial state")
        try:
            shared = mouse_unrelated(initial["mouse"])
            pack_keyboard(initial["keyboard"], shared)
            pack_mouse(initial["mouse"])
        except (KeyError, TypeError) as error:
            raise ValueError(f"sequence {name} has invalid initial state") from error
        events = sequence.get("events")
        if not isinstance(events, list) or not events:
            raise ValueError(f"sequence {name} must contain at least one event")
        for event in events:
            if not isinstance(event, dict):
                raise ValueError(f"sequence {name} contains a non-object event")
            try:
                normalize_event(event, keyboard=True)
            except (KeyError, TypeError) as error:
                raise ValueError(f"sequence {name} contains an invalid event") from error
    return spec


def make_header(spec):
    initial = bytearray()
    callbacks = bytearray()
    events = []
    descriptors = []
    for sequence in spec["sequences"]:
        validate_callbacks(sequence["callbacks"])
        keyboard_offset = len(initial)
        initial += pack_keyboard(sequence["initial"]["keyboard"], mouse_unrelated(sequence["initial"]["mouse"]))
        mouse_offset = len(initial)
        initial += pack_mouse(sequence["initial"]["mouse"])
        callbacks_offset = len(callbacks)
        callbacks += bytes(sequence["callbacks"])
        event_offset = len(events)
        events.extend(normalize_event(event, keyboard=True) for event in sequence["events"])
        descriptors.append({
            "keyboard_offset": keyboard_offset,
            "mouse_offset": mouse_offset,
            "callbacks_offset": callbacks_offset,
            "event_offset": event_offset,
            "callback_count": len(sequence["callbacks"]),
            "event_count": len(sequence["events"]),
        })
    lines = [
        "/* Generated from wave296_callback1_dispatch_cases.json; do not edit. */",
        "#ifndef WAVE296_CALLBACK1_DISPATCH_CASES_GENERATED_H",
        "#define WAVE296_CALLBACK1_DISPATCH_CASES_GENERATED_H",
        "",
    ]
    byte_array(lines, "wave296_dispatch_initial_bytes", bytes(initial))
    byte_array(lines, "wave296_dispatch_callbacks", bytes(callbacks))
    lines.append("static const test_dispatch_event wave296_dispatch_events[] = {")
    for event in events:
        lines.append(
            "    {0x%(message)08xu, 0x%(wParam)08xu, 0x%(lParam)08xu, "
            "0x%(negativeKeyState)08xu, 0x%(qpcEnabled)08xu, 0x%(qpc)016xull, "
            "0x%(baseline)016xull, 0x%(divisor)016xull}," % event
        )
    lines.extend(["};", "", "static const test_dispatch_sequence wave296_dispatch_sequences[] = {"])
    for descriptor in descriptors:
        lines.append(
            "    {%(keyboard_offset)du, %(mouse_offset)du, %(callbacks_offset)du, "
            "%(event_offset)du, %(callback_count)du, %(event_count)du}," % descriptor
        )
    lines.extend(["};", "", "#endif", ""])
    return "\n".join(lines), len(descriptors), len(events)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--spec")
    parser.add_argument("--output-spec")
    parser.add_argument("--output-header")
    args = parser.parse_args()
    if not args.output_spec and not args.output_header:
        parser.error("choose --output-spec or --output-header")
    spec = json.loads(Path(args.spec).read_text()) if args.spec else build_composed()
    validate_spec(spec)
    header = None
    if args.output_header:
        header, sequence_count, event_count = make_header(spec)
    if args.output_spec:
        Path(args.output_spec).write_text(json.dumps(spec, indent=2) + "\n")
        print(json.dumps({"output": args.output_spec, "sequences": len(spec["sequences"])}))
    if header is not None:
        Path(args.output_header).write_text(header)
        print(json.dumps({
            "output": args.output_header,
            "sequences": sequence_count,
            "events": event_count,
        }))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
