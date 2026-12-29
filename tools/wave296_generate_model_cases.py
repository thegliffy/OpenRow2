#!/usr/bin/env python3
"""Generate the C fixture driver table from the Wave 296 JSON spec."""
import argparse
import json
from pathlib import Path
import struct

RECORD_BYTES = 24
UNRELATED_BYTES = 16
MASK32 = 0xFFFFFFFF
MASK64 = 0xFFFFFFFFFFFFFFFF


def normalize_initial(initial):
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
    unrelated = initial.get("unrelated_bytes")
    if unrelated is None:
        unrelated = [initial.get("unrelated_byte", 0)] * UNRELATED_BYTES
    if len(unrelated) != UNRELATED_BYTES:
        raise ValueError("unrelated_bytes must contain exactly 16 values")
    if any(type(value) is not int or not 0 <= value <= 255 for value in unrelated):
        raise ValueError("unrelated bytes must be integers in the 0..255 range")
    return bytes(packed[:RECORD_BYTES]), scalar, bytes(unrelated)


def normalize_event(event):
    normalized = {
        "message": event["message"],
        "wParam": event["wParam"],
        "lParam": event["lParam"],
        "qpcEnabled": event.get("qpcEnabled", 0),
        "qpc": event.get("qpc", 0),
        "baseline": event.get("baseline", 0),
        "divisor": event.get("divisor", 10),
    }
    for key in ("message", "wParam", "lParam", "qpcEnabled"):
        if type(normalized[key]) is not int or not 0 <= normalized[key] <= MASK32:
            raise ValueError(f"{key} must be an unsigned 32-bit integer")
    for key in ("qpc", "baseline", "divisor"):
        if type(normalized[key]) is not int or not 0 <= normalized[key] <= MASK64:
            raise ValueError(f"{key} must be an unsigned 64-bit integer")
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
        "/* Generated from wave296_callback1_persistent_cases.json; do not edit. */",
        "#ifndef WAVE296_CALLBACK1_PERSISTENT_CASES_GENERATED_H",
        "#define WAVE296_CALLBACK1_PERSISTENT_CASES_GENERATED_H",
        "",
    ]
    for sequence_index, sequence in enumerate(sequences):
        lines.append(f"static const test_event wave296_events_{sequence_index}[] = {{")
        for event in sequence["events"]:
            lines.append(
                "    {0x%(message)08xu, 0x%(wParam)08xu, 0x%(lParam)08xu, "
                "0x%(qpcEnabled)08xu, 0x%(qpc)016xull, 0x%(baseline)016xull, "
                "0x%(divisor)016xull}," % event
            )
        lines.append("};")
        lines.append("")
    lines.append("static const test_sequence wave296_sequences[] = {")
    for sequence_index, sequence in enumerate(sequences):
        records, scalar, unrelated = normalize_initial(sequence["initial"])
        records_c = ", ".join(f"0x{value:02x}u" for value in records)
        unrelated_c = ", ".join(f"0x{value:02x}u" for value in unrelated)
        lines.append(
            "    {{%(records)s}, 0x%(scalar)08xu, {%(unrelated)s}, "
            "%(count)du, wave296_events_%(index)d},"
            % {
                "records": records_c,
                "scalar": scalar,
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
