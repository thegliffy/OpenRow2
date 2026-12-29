#!/usr/bin/env python3
"""Generate the C fixture driver table from the shared Wave 291 JSON spec."""
import argparse
import json
from pathlib import Path

UNRELATED_BYTES = 16
MASK32 = 0xFFFFFFFF


def normalize_initial(initial):
    down_counter = initial["down_counter"]
    up_counter = initial["up_counter"]
    if type(down_counter) is not int or not 0 <= down_counter <= MASK32:
        raise ValueError("down_counter must be an unsigned 32-bit integer")
    if type(up_counter) is not int or not 0 <= up_counter <= MASK32:
        raise ValueError("up_counter must be an unsigned 32-bit integer")
    record_byte = initial["record_byte"]
    guard = initial.get("guard", 1)
    down_record = initial.get("down_record_byte", record_byte)
    up_record = initial.get("up_record_byte", record_byte)
    unrelated = initial.get("unrelated_bytes")
    if unrelated is None:
        unrelated = [initial["unrelated_byte"]] * UNRELATED_BYTES
    if len(unrelated) != UNRELATED_BYTES:
        raise ValueError("unrelated_bytes must contain exactly 16 values")
    values = [guard, down_record, up_record, *unrelated]
    if any(type(value) is not int or not 0 <= value <= 255 for value in values):
        raise ValueError("fixture bytes must be integers in the 0..255 range")
    return guard, down_record, up_record, unrelated


def normalize_event(event):
    normalized = {
        "message": event["message"],
        "wParam": event["wParam"],
        "lParam": event["lParam"],
        "negativeKeyState": event.get("negativeKeyState", 0),
    }
    for key, value in normalized.items():
        if type(value) is not int or not 0 <= value <= MASK32:
            raise ValueError(f"{key} must be an unsigned 32-bit integer")
    return normalized


def validate_spec(spec):
    if not isinstance(spec, dict) or not isinstance(spec.get("sequences"), list):
        raise ValueError("spec must contain a sequences list")
    if not spec["sequences"]:
        raise ValueError("spec must contain at least one sequence")
    for sequence in spec["sequences"]:
        if not isinstance(sequence, dict) or not isinstance(sequence.get("initial"), dict):
            raise ValueError("each sequence needs an initial-state object")
        try:
            normalize_initial(sequence["initial"])
        except (KeyError, TypeError) as error:
            raise ValueError("sequence has invalid initial state") from error
        events = sequence.get("events")
        if not isinstance(events, list) or not events:
            raise ValueError("each sequence needs at least one event")
        for event in events:
            if not isinstance(event, dict):
                raise ValueError("sequence contains a non-object event")
            try:
                normalize_event(event)
            except (KeyError, TypeError) as error:
                raise ValueError("sequence contains an invalid event") from error
    return spec


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--spec", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    spec = validate_spec(json.loads(Path(args.spec).read_text()))
    sequences = spec["sequences"]
    lines = [
        "/* Generated from wave291_callback0_persistent_cases.json; do not edit. */",
        "#ifndef WAVE291_CALLBACK0_PERSISTENT_CASES_GENERATED_H",
        "#define WAVE291_CALLBACK0_PERSISTENT_CASES_GENERATED_H",
        "",
    ]
    for sequence_index, sequence in enumerate(sequences):
        lines.append(f"static const test_event wave291_events_{sequence_index}[] = {{")
        for event in sequence["events"]:
            lines.append(
                "    {0x%(message)08xu, 0x%(wParam)08xu, 0x%(lParam)08xu, 0x%(negativeKeyState)08xu},"
                % event
            )
        lines.append("};")
        lines.append("")
    lines.append("static const test_sequence wave291_sequences[] = {")
    for sequence_index, sequence in enumerate(sequences):
        initial = sequence["initial"]
        guard, down_record, up_record, unrelated = normalize_initial(initial)
        unrelated_c = ", ".join(f"0x{value:02x}u" for value in unrelated)
        lines.append(
            "    {0x%(down_counter)08xu, 0x%(up_counter)08xu, 0x%(guard)02xu, "
            "0x%(down_record)02xu, 0x%(up_record)02xu, {%(unrelated)s}, "
            "%(count)du, wave291_events_%(index)d},"
            % {
                "down_counter": initial["down_counter"],
                "up_counter": initial["up_counter"],
                "guard": guard,
                "down_record": down_record,
                "up_record": up_record,
                "unrelated": unrelated_c,
                "count": len(sequence["events"]),
                "index": sequence_index,
            }
        )
    lines.extend(["};", "", "#endif", ""])
    Path(args.output).write_text("\n".join(lines))
    print(json.dumps({"output": args.output, "sequences": len(sequences)}))


if __name__ == "__main__":
    main()
