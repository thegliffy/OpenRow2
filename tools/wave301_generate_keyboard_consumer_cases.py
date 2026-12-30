#!/usr/bin/env python3
"""Validate and generate bounded Wave 301 keyboard-consumer fixtures."""
import argparse
import json
import re
from pathlib import Path

RECORD_COUNT = 32
MASK32 = 0xFFFFFFFF
FIELDS = (
    "downRead", "downCounter", "upRead", "upCounter", "clearFlag",
    "heldByte", "downRecordByte", "upRecordByte", "unrelatedByte",
)


def _byte(value, name):
    if type(value) is not int or not 0 <= value <= 0xFF:
        raise ValueError(f"{name} must be an unsigned byte")
    return value


def _index(value, name):
    if type(value) is not int or not 0 <= value <= 31:
        raise ValueError(f"{name} must be in the 0..31 record domain")
    return value


def normalize_case(case):
    if not isinstance(case, dict) or not isinstance(case.get("name"), str):
        raise ValueError("each case needs a string name")
    if not case["name"] or re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]*", case["name"]) is None:
        raise ValueError(f"unsafe or empty case name: {case['name']!r}")
    normalized = {"name": case["name"]}
    for field in FIELDS:
        if field not in case:
            raise ValueError(f"case {case['name']} is missing {field}")
        normalized[field] = case[field]
    for field in ("downRead", "downCounter", "upRead", "upCounter"):
        _index(normalized[field], field)
    for field in ("clearFlag", "heldByte", "downRecordByte", "upRecordByte", "unrelatedByte"):
        _byte(normalized[field], field)
    if normalized["upRead"] != normalized["upCounter"]:
        raise ValueError("bounded differential requires upRead == upCounter")
    if "keys" in case or "flags" in case:
        if not isinstance(case.get("keys"), list) or not isinstance(case.get("flags"), list):
            raise ValueError("normalized cases need keys and flags lists")
        if len(case["keys"]) != RECORD_COUNT or len(case["flags"]) != RECORD_COUNT:
            raise ValueError("keys and flags must contain exactly 32 entries")
        normalized["keys"] = list(case["keys"])
        normalized["flags"] = list(case["flags"])
        for key in normalized["keys"]:
            if type(key) is not int or not 0 <= key <= MASK32:
                raise ValueError("keys must be unsigned 32-bit integers")
        for flag in normalized["flags"]:
            _byte(flag, "flag")
        return normalized
    keys = [(0x40 + index) & 0xFF for index in range(RECORD_COUNT)]
    flags = [index & 1 for index in range(RECORD_COUNT)]
    records = case.get("records", [])
    if not isinstance(records, list):
        raise ValueError("records must be a list")
    seen = set()
    for record in records:
        if not isinstance(record, dict):
            raise ValueError("each record must be an object")
        index = _index(record.get("index"), "record index")
        if index in seen:
            raise ValueError(f"duplicate record index: {index}")
        seen.add(index)
        key = record.get("key")
        flag = record.get("flag")
        if type(key) is not int or not 0 <= key <= MASK32:
            raise ValueError("record key must be an unsigned 32-bit integer")
        _byte(flag, "record flag")
        keys[index] = key
        flags[index] = flag
    normalized["keys"] = keys
    normalized["flags"] = flags
    return normalized


def validate_spec(spec):
    if not isinstance(spec, dict) or not isinstance(spec.get("cases"), list):
        raise ValueError("spec must contain a cases list")
    if not spec["cases"]:
        raise ValueError("spec must contain at least one case")
    names = set()
    cases = [normalize_case(case) for case in spec["cases"]]
    for case in cases:
        if case["name"] in names:
            raise ValueError(f"duplicate case name: {case['name']}")
        names.add(case["name"])
    return {"cases": cases}


def make_header(spec):
    spec = validate_spec(spec)
    lines = [
        "/* Generated from the bounded Wave 301 fixture; do not edit. */",
        "#ifndef WAVE301_KEYBOARD_CONSUMER_CASES_GENERATED_H",
        "#define WAVE301_KEYBOARD_CONSUMER_CASES_GENERATED_H",
        "",
        "typedef struct {",
        "    uint32_t down_read;",
        "    uint32_t down_counter;",
        "    uint32_t up_read;",
        "    uint32_t up_counter;",
        "    uint32_t clear_flag;",
        "    uint32_t held_byte;",
        "    uint32_t down_record_byte;",
        "    uint32_t up_record_byte;",
        "    uint32_t unrelated_byte;",
        "    uint32_t keys[32];",
        "    uint32_t flags[32];",
        "} wave301_case;",
        "",
        "static const wave301_case wave301_cases[] = {",
    ]
    for case in spec["cases"]:
        keys = ", ".join(f"0x{value:08x}u" for value in case["keys"])
        flags = ", ".join(f"0x{value:08x}u" for value in case["flags"])
        lines.append(
            f"    {{0x{case['downRead']:08x}u, 0x{case['downCounter']:08x}u, "
            f"0x{case['upRead']:08x}u, 0x{case['upCounter']:08x}u, "
            f"0x{case['clearFlag']:02x}u, 0x{case['heldByte']:02x}u, "
            f"0x{case['downRecordByte']:02x}u, 0x{case['upRecordByte']:02x}u, "
            f"0x{case['unrelatedByte']:02x}u, "
            f"{{{keys}}}, {{{flags}}}}},"
        )
    lines += [
        "};",
        "",
        "#define WAVE301_CASE_COUNT "
        f"{len(spec['cases'])}u",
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
    source = Path(__file__).with_name("wave301_keyboard_consumer_cases.json")
    spec = validate_spec(json.loads(source.read_text()))
    spec_name = args.output_spec or args.spec
    if not spec_name:
        parser.error("an output spec path is required")
    spec_output = Path(spec_name)
    header_output = Path(args.output_header)
    spec_output.parent.mkdir(parents=True, exist_ok=True)
    header_output.parent.mkdir(parents=True, exist_ok=True)
    spec_output.write_text(json.dumps(spec, indent=2, sort_keys=True) + "\n")
    header_output.write_text(make_header(spec))
    print(json.dumps({"cases": len(spec["cases"]), "spec": str(spec_output),
                      "header": str(header_output)}, sort_keys=True))


if __name__ == "__main__":
    main()
