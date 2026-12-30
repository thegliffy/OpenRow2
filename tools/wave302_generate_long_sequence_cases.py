#!/usr/bin/env python3
"""Build a deterministic long composed-input replay from existing fixtures."""
import argparse
import copy
import json
from pathlib import Path

from wave299_generate_composed_input_cases import make_header, validate_spec


EVENTS_PER_SEQUENCE = 1024


def build_spec(events_per_sequence=EVENTS_PER_SEQUENCE):
    base_path = Path(__file__).with_name("wave299_composed_input_cases.json")
    base = json.loads(base_path.read_text())
    validate_spec(base)
    dispatch_templates = [
        copy.deepcopy(base["sequences"][0]["events"]),
        copy.deepcopy(base["sequences"][5]["events"]),
    ]
    window_templates = [
        copy.deepcopy(next(
            event
            for sequence in base["sequences"][9:30]
            for event in sequence["events"]
            if event["message"] == message
        ))
        for message in (0x6, 0x1C, 0x104, 0x112, 0x30F)
    ]
    sequences = []
    for sequence_index, base_sequence in enumerate(
        (base["sequences"][0], base["sequences"][5])
    ):
        events = []
        for event_index in range(events_per_sequence):
            if event_index % 128 == 0:
                template = window_templates[
                    (event_index // 128 + sequence_index) % len(window_templates)
                ]
            else:
                template = dispatch_templates[sequence_index][
                    event_index % len(dispatch_templates[sequence_index])
                ]
            events.append(copy.deepcopy(template))
        sequences.append({
            "name": f"wave302_long_{sequence_index}",
            "callbacks": copy.deepcopy(base_sequence["callbacks"]),
            "initial": copy.deepcopy(base_sequence["initial"]),
            "events": events,
        })
    return validate_spec({"sequences": sequences})


def write_header(spec, output):
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(make_header(validate_spec(spec)))
    return spec


def write_spec(output, events_per_sequence=EVENTS_PER_SEQUENCE):
    spec = build_spec(events_per_sequence)
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(spec, indent=2) + "\n")
    return spec


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--spec", help="input spec for header generation")
    parser.add_argument("--output", help="output spec path")
    parser.add_argument("--output-header")
    parser.add_argument("--events-per-sequence", type=int, default=EVENTS_PER_SEQUENCE)
    args = parser.parse_args()
    if args.spec:
        spec = validate_spec(json.loads(Path(args.spec).read_text()))
        if not args.output_header:
            parser.error("--output-header is required with --spec")
        write_header(spec, args.output_header)
        print(json.dumps({
            "sequences": len(spec["sequences"]),
            "events": sum(len(sequence["events"]) for sequence in spec["sequences"]),
            "spec": args.spec,
            "header": args.output_header,
        }, sort_keys=True))
        return
    if not args.output:
        parser.error("--output is required when --spec is not supplied")
    spec = write_spec(args.output, args.events_per_sequence)
    if args.output_header:
        write_header(spec, args.output_header)
    print(json.dumps({
        "sequences": len(spec["sequences"]),
        "events": sum(len(sequence["events"]) for sequence in spec["sequences"]),
        "output": args.output,
    }, sort_keys=True))


if __name__ == "__main__":
    main()
