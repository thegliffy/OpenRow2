#!/usr/bin/env python3
"""Validate and generate the Wave 300 helper PostMessageW C case table."""
import argparse
import json
import re
from pathlib import Path

MASK32 = 0xFFFFFFFF


def validate_spec(spec):
    if not isinstance(spec, dict) or not isinstance(spec.get("cases"), list):
        raise ValueError("spec must contain a cases list")
    if not spec["cases"]:
        raise ValueError("spec must contain at least one case")
    names = set()
    for index, case in enumerate(spec["cases"]):
        if not isinstance(case, dict) or not isinstance(case.get("name"), str):
            raise ValueError(f"case {index} needs a string name")
        name = case["name"]
        if not name or name in names:
            raise ValueError(f"duplicate or empty case name: {name!r}")
        if re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]*", name) is None:
            raise ValueError(f"case name is not safe for a C comment: {name!r}")
        names.add(name)
        for key in ("globalValue", "postMessageResult"):
            value = case.get(key)
            if type(value) is not int or not 0 <= value <= MASK32:
                raise ValueError(f"case {name}: {key} must be an unsigned 32-bit integer")
    return spec


def make_header(spec):
    validate_spec(spec)
    lines = [
        "/* Generated from wave300_helper20_cases.json; do not edit. */",
        "#ifndef WAVE300_HELPER20_CASES_GENERATED_H",
        "#define WAVE300_HELPER20_CASES_GENERATED_H",
        "",
        "typedef struct {",
        "    uint32_t global_value;",
        "    uint32_t post_message_result;",
        "} helper20_case;",
        "",
        "static const helper20_case helper20_cases[] = {",
    ]
    for case in spec["cases"]:
        lines.append(
            "    {{ 0x{globalValue:08x}u, 0x{postMessageResult:08x}u }}, /* {name} */".format(**case)
        )
    lines += [
        "};",
        "",
        "#define HELPER20_CASE_COUNT "
        f"{len(spec['cases'])}u",
        "#endif",
        "",
    ]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--spec", required=True)
    parser.add_argument("--output-header", required=True)
    args = parser.parse_args()
    spec_bytes = Path(args.spec).read_bytes()
    spec = validate_spec(json.loads(spec_bytes))
    header = make_header(spec)
    output = Path(args.output_header)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(header)
    print(json.dumps({"cases": len(spec["cases"]), "output": str(output)}))


if __name__ == "__main__":
    main()
