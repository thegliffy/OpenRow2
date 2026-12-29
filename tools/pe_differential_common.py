#!/usr/bin/env python3
"""Shared, stdlib-only helpers for bounded PE differential harnesses."""
import hashlib
import os
from pathlib import Path
import struct
import subprocess


MAIN_PE_SHA256 = "a30f44419b81284b049120648730528da18ca10fe57e39c910c2061856cf69b0"


def align_page(value):
    return (value + 0xFFF) & ~0xFFF


def pe_layout(data):
    if len(data) < 0x40:
        raise ValueError("truncated DOS header")
    pe = struct.unpack_from("<I", data, 0x3C)[0]
    if pe < 0 or pe + 24 > len(data) or data[pe:pe + 4] != b"PE\0\0":
        raise ValueError("invalid or truncated PE header")
    opt = pe + 24
    optional_size = struct.unpack_from("<H", data, pe + 20)[0]
    if optional_size < 224 or opt + optional_size > len(data):
        raise ValueError("invalid or incomplete PE32 optional header")
    magic = struct.unpack_from("<H", data, opt)[0]
    if magic != 0x10B:
        raise ValueError(f"expected PE32, got optional-header magic {magic:#x}")
    image_base = struct.unpack_from("<I", data, opt + 28)[0]
    section_alignment = struct.unpack_from("<I", data, opt + 32)[0]
    file_alignment = struct.unpack_from("<I", data, opt + 36)[0]
    if (not section_alignment or section_alignment & (section_alignment - 1) or
            not file_alignment or file_alignment & (file_alignment - 1)):
        raise ValueError("invalid PE section/file alignment")
    count = struct.unpack_from("<H", data, pe + 6)[0]
    table = opt + optional_size
    if table + 40 * count > len(data):
        raise ValueError("truncated section table")
    sections = []
    for index in range(count):
        offset = table + 40 * index
        name = data[offset:offset + 8].rstrip(b"\0")
        virtual_size, rva, raw_size, raw_offset = struct.unpack_from(
            "<IIII", data, offset + 8
        )
        if raw_offset % file_alignment or rva % section_alignment:
            raise ValueError(f"section {name!r} has unaligned raw/RVA mapping")
        if raw_offset + raw_size > len(data):
            raise ValueError(f"section {name!r} raw data is outside the file")
        if image_base + rva + max(virtual_size, raw_size) > 0x100000000:
            raise ValueError(f"section {name!r} exceeds the 32-bit address space")
        sections.append((name, rva, virtual_size, raw_offset, raw_size))
    return image_base, sections


def read_virtual(data, image_base, sections, address, size):
    for _, rva, _, raw_offset, raw_size in sections:
        preferred = image_base + rva
        if preferred <= address and address + size <= preferred + raw_size:
            offset = raw_offset + address - preferred
            return data[offset:offset + size]
    raise ValueError(f"virtual address {address:#x} is not file-backed")


def map_pe(uc, data, image_base, sections, protection):
    for _, rva, virtual_size, raw_offset, raw_size in sections:
        preferred = image_base + rva
        uc.mem_map(preferred, align_page(max(virtual_size, raw_size)), protection)
        uc.mem_write(preferred, data[raw_offset:raw_offset + raw_size])


_VERIFIED_PE_CACHE = {}


def read_verified_pe(pe_path, expected=MAIN_PE_SHA256):
    key = (str(Path(pe_path)), expected)
    if key not in _VERIFIED_PE_CACHE:
        data = Path(pe_path).read_bytes()
        actual = hashlib.sha256(data).hexdigest()
        if actual != expected:
            raise RuntimeError(f"unexpected PE SHA-256: {actual}")
        _VERIFIED_PE_CACHE[key] = data
    return _VERIFIED_PE_CACHE[key]


def verify_pe_sha256(pe_path, expected):
    data = read_verified_pe(pe_path, expected)
    return hashlib.sha256(data).hexdigest()


def run_wine(executable, timeout=120):
    env = dict(os.environ)
    env["WINEDEBUG"] = "-all"
    return subprocess.run(
        ["wine", str(executable)],
        capture_output=True,
        text=True,
        env=env,
        timeout=timeout,
    )


def parse_hex_rows(output, columns, state_bytes=None):
    """Parse strict hex rows; optionally return (numeric fields, state bytes)."""
    hex_digits = frozenset("0123456789abcdefABCDEF")
    rows = []
    for line in output.splitlines():
        if not line.strip():
            continue
        fields = line.split()
        if len(fields) != columns:
            raise RuntimeError(f"malformed model row: {line!r}")
        numeric_count = columns - 1 if state_bytes is not None else columns
        numeric_fields = fields[:numeric_count]
        if any(not field or any(char not in hex_digits for char in field) for field in numeric_fields):
            raise RuntimeError(f"malformed model row: {line!r}")
        if state_bytes is not None:
            state_hex = fields[-1]
            if (len(state_hex) % 2 or not state_hex or
                    any(char not in hex_digits for char in state_hex)):
                raise RuntimeError(f"malformed model row: {line!r}")
        try:
            numbers = [int(field, 16) for field in numeric_fields]
            if state_bytes is not None:
                state = bytes.fromhex(state_hex)
                if len(state) != state_bytes:
                    raise RuntimeError(
                        f"model state has {len(state)} bytes, expected {state_bytes}"
                    )
                rows.append((numbers, state))
            else:
                rows.append(numbers)
        except ValueError as error:
            raise RuntimeError(f"malformed model row: {line!r}") from error
    return rows
