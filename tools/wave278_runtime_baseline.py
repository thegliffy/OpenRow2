#!/usr/bin/env python3
"""Deterministic bounded runtime baseline for the recovered main PE.

Run on glifftop; no game files, names, seeds, or system packages are changed.
The verifier is intentionally bounded and does not claim a complete function
census, source-level symbol identity, or behavioural equivalence.
"""
import hashlib
import json
import struct
import sys
from pathlib import Path

ROOT = Path('/home/gliffy/.cache/zword-crosscheck-full')
DISK = ROOT / 'main-pe-full-disk.exe'
DUMP = ROOT / 'dump-main-pe-full.bin'
EXPECTED_DISK_SHA256 = 'a30f44419b81284b049120648730528da18ca10fe57e39c910c2061856cf69b0'
EXPECTED_DUMP_SHA256 = '963781dced3df2a860eea2603648c2fdf1d373ee9144e8e213f4bda16d7e5e98'
BASE = 0x00400000
COUNT_VA = 0x0252a420
TABLE_VA = 0x02346d18
EXPECTED_COUNT = 2
EXPECTED_POINTERS = (0x00c10cd0, 0x00c1eff0)


def u16(data, offset):
    return struct.unpack_from('<H', data, offset)[0]


def u32(data, offset):
    return struct.unpack_from('<I', data, offset)[0]


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def main():
    disk = DISK.read_bytes()
    dump = DUMP.read_bytes()
    assert sha256(disk) == EXPECTED_DISK_SHA256, 'disk PE hash mismatch'
    assert sha256(dump) == EXPECTED_DUMP_SHA256, 'runtime dump hash mismatch'
    assert disk[:2] == b'MZ', 'disk PE MZ signature missing'
    pe = u32(disk, 0x3c)
    assert disk[pe:pe + 4] == b'PE\0\0', 'PE signature missing'
    coff = pe + 4
    section_count = u16(disk, coff + 2)
    optional_size = u16(disk, coff + 16)
    optional = coff + 20
    assert u16(disk, optional) == 0x10b, 'not PE32'
    machine = u16(disk, coff)
    assert machine == 0x14c, 'not i386'
    image_base = u32(disk, optional + 28)
    entry_rva = u32(disk, optional + 16)
    assert image_base == BASE, 'unexpected image base'
    assert entry_rva == 0x0089e22e, 'unexpected entry RVA'

    sections = []
    section_table = optional + optional_size
    for index in range(section_count):
        offset = section_table + index * 40
        name = disk[offset:offset + 8].rstrip(b'\0').decode('latin-1')
        virtual_size, virtual_address, raw_size, raw_offset = struct.unpack_from(
            '<IIII', disk, offset + 8)
        sections.append({
            'name': name,
            'rva': virtual_address,
            'virtual_size': virtual_size,
            'raw_size': raw_size,
            'raw_offset': raw_offset,
            'preferred_va': image_base + virtual_address,
        })

    # Runtime dump offset is runtime VA - image base. Disk raw offsets are
    # deliberately not used for virtual-only .data bytes.
    def dump_bytes(address, length):
        offset = address - image_base
        assert 0 <= offset and offset + length <= len(dump), (
            f'runtime address {address:#x} outside dump')
        return dump[offset:offset + length]

    count = u32(dump_bytes(COUNT_VA, 4), 0)
    assert count == EXPECTED_COUNT, f'callback count {count} != 2'
    pointers = [u32(dump_bytes(TABLE_VA + i * 4, 4), 0)
                for i in range(count)]
    assert tuple(pointers) == EXPECTED_POINTERS, 'callback pointers mismatch'

    # Read the entry stub from the disk PE using .text RVA/raw mapping.
    entry_va = image_base + entry_rva
    text = next(s for s in sections if s['name'] == '.text')
    assert text['rva'] <= entry_rva < text['rva'] + text['virtual_size']
    disk_offset = text['raw_offset'] + (entry_rva - text['rva'])
    entry_bytes = disk[disk_offset:disk_offset + 16]
    assert len(entry_bytes) == 16, 'entry stub truncated'

    result = {
        'wave': 278,
        'scope': 'bounded deterministic runtime baseline; no naming/seed changes',
        'disk_pe': {
            'path': str(DISK), 'sha256': sha256(disk), 'size': len(disk),
            'format': 'PE32', 'machine': 'i386', 'image_base': hex(image_base),
            'entry_rva': hex(entry_rva), 'entry_preferred_va': hex(entry_va),
            'entry_stub_bytes': entry_bytes.hex(),
        },
        'runtime_dump': {
            'path': str(DUMP), 'sha256': sha256(dump), 'size': len(dump),
            'mapping_base': hex(image_base),
            'offset_rule': 'runtime_VA - image_base',
        },
        'sections': sections,
        'callback_table': {
            'count_va': hex(COUNT_VA), 'count': count,
            'table_va': hex(TABLE_VA),
            'entries': [
                {'index': i, 'table_va': hex(TABLE_VA + i * 4),
                 'pointer': hex(pointer), 'rva': hex(pointer - image_base)}
                for i, pointer in enumerate(pointers)
            ],
        },
        'status': 'PASS',
        'limitations': [
            'Static bounded baseline only.',
            'No complete function census or exact source-level symbol identity.',
            'No original Windows release comparison or behavioural test.',
        ],
    }
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == '__main__':
    sys.exit(main())
