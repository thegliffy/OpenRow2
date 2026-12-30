#!/usr/bin/env python3
"""Validate and generate the Wave 298 window-consumer C case table."""
import argparse
import json
import re
from pathlib import Path

MASK32 = 0xFFFFFFFF
REQUIRED = (
    "message", "wParam", "lParam", "hwnd", "immResult", "defResult",
    "asyncResult", "initialFocusFlag", "initial41cFlag",
)


def validate_spec(spec):
    if not isinstance(spec, dict) or not isinstance(spec.get("cases"), list):
        raise ValueError("spec must contain a cases list")
    if not spec["cases"]:
        raise ValueError("spec must contain at least one case")
    names = set()
    for index, case in enumerate(spec["cases"]):
        if not isinstance(case, dict) or not isinstance(case.get("name"), str):
            raise ValueError(f"case {index} needs a string name")
        if not case["name"] or case["name"] in names:
            raise ValueError(f"duplicate or empty case name: {case['name']!r}")
        if re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]*", case["name"]) is None:
            raise ValueError(f"case name is not safe for a C comment: {case['name']!r}")
        names.add(case["name"])
        for key in REQUIRED:
            value = case.get(key)
            if type(value) is not int:
                raise ValueError(f"case {case['name']}: {key} must be an integer")
            maximum = 255 if key.startswith("initial") else MASK32
            if not 0 <= value <= maximum:
                raise ValueError(f"case {case['name']}: {key} is out of range")
    return spec


def make_header(spec):
    validate_spec(spec)
    lines = [
        "#ifndef WAVE298_WINDOW_CONSUMER_CASES_GENERATED_H",
        "#define WAVE298_WINDOW_CONSUMER_CASES_GENERATED_H",
        "",
        "typedef struct {",
        "    uint32_t message;",
        "    uint32_t wparam;",
        "    uint32_t lparam;",
        "    uint32_t hwnd;",
        "    uint32_t imm_result;",
        "    uint32_t def_result;",
        "    uint32_t async_result;",
        "    uint32_t initial_focus_flag;",
        "    uint32_t initial_41c_flag;",
        "} wave298_consumer_case;",
        "",
        "static const wave298_consumer_case wave298_consumer_cases[] = {",
    ]
    for case in spec["cases"]:
        lines.append(
            "    {{ 0x{message:08x}u, 0x{wParam:08x}u, 0x{lParam:08x}u, "
            "0x{hwnd:08x}u, 0x{immResult:08x}u, 0x{defResult:08x}u, "
            "0x{asyncResult:08x}u, 0x{initialFocusFlag:02x}u, "
            "0x{initial41cFlag:02x}u }}, /* {name} */".format(**case)
        )
    lines += [
        "};",
        "",
        "#define WAVE298_CONSUMER_CASE_COUNT "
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
