#!/usr/bin/env python3
"""Unit tests for the shared PE differential helpers (stdlib only)."""
import importlib
import importlib.util
import hashlib
import struct
import tempfile
import unittest
from unittest import mock


class SharedPEDifferentialTest(unittest.TestCase):
    def load_common(self):
        spec = importlib.util.find_spec("pe_differential_common")
        self.assertIsNotNone(spec, "pe_differential_common module is missing")
        return importlib.import_module("pe_differential_common")

    def make_pe(self):
        data = bytearray(0x300)
        struct.pack_into("<I", data, 0x3C, 0x80)
        data[0x80:0x84] = b"PE\0\0"
        struct.pack_into("<I", data, 0x80 + 24 + 32, 0x1000)
        struct.pack_into("<I", data, 0x80 + 24 + 36, 0x200)
        struct.pack_into("<H", data, 0x80 + 24, 0x10B)
        struct.pack_into("<I", data, 0x80 + 24 + 28, 0x400000)
        struct.pack_into("<H", data, 0x80 + 6, 1)
        struct.pack_into("<H", data, 0x80 + 20, 0xE0)
        section = 0x80 + 24 + 0xE0
        data[section:section + 8] = b".text\0\0\0"
        struct.pack_into("<IIII", data, section + 8, 0x80, 0x1000, 0x100, 0x200)
        data[0x200:0x204] = b"\x78\x56\x34\x12"
        return bytes(data)

    def test_pe_layout_and_file_backed_read(self):
        common = self.load_common()
        data = self.make_pe()
        image_base, sections = common.pe_layout(data)
        self.assertEqual(image_base, 0x400000)
        self.assertEqual(
            common.read_virtual(data, image_base, sections, 0x401000, 4),
            b"\x78\x56\x34\x12",
        )
        with self.assertRaises(ValueError):
            common.read_virtual(data, image_base, sections, 0x402000, 4)

    def test_map_pe_uses_preferred_address_and_aligned_size(self):
        common = self.load_common()
        data = self.make_pe()
        image_base, sections = common.pe_layout(data)

        class FakeUc:
            def __init__(self):
                self.calls = []

            def mem_map(self, address, size, protection):
                self.calls.append(("map", address, size, protection))

            def mem_write(self, address, value):
                self.calls.append(("write", address, value))

        uc = FakeUc()
        common.map_pe(uc, data, image_base, sections, 7)
        self.assertEqual(uc.calls[0], ("map", 0x401000, 0x1000, 7))
        self.assertEqual(uc.calls[1][0:2], ("write", 0x401000))
        self.assertEqual(uc.calls[1][2], data[0x200:0x300])

    def test_parse_hex_rows_rejects_malformed_nonempty_rows(self):
        common = self.load_common()
        with self.assertRaises(RuntimeError):
            common.parse_hex_rows("not-a-row\n", columns=2)
        self.assertEqual(common.parse_hex_rows("01 02\n", columns=2), [[1, 2]])

    def test_parse_hex_rows_rejects_non_hex_numeric_forms(self):
        common = self.load_common()
        for row in ("0x10 02\n", "-1 02\n", "1_0 02\n"):
            with self.subTest(row=row), self.assertRaises(RuntimeError):
                common.parse_hex_rows(row, columns=2)

    def test_rejects_truncated_pe(self):
        common = self.load_common()
        with self.assertRaises(ValueError):
            common.pe_layout(b"\0" * 0x40)

    def test_rejects_raw_section_outside_file(self):
        common = self.load_common()
        data = bytearray(self.make_pe())
        section = 0x80 + 24 + 0xE0
        struct.pack_into("<I", data, section + 20, len(data) + 1)
        with self.assertRaises(ValueError):
            common.pe_layout(bytes(data))

    def test_rejects_short_pe32_optional_header(self):
        common = self.load_common()
        data = bytearray(self.make_pe())
        struct.pack_into("<H", data, 0x80 + 20, 30)
        with self.assertRaises(ValueError):
            common.pe_layout(bytes(data))

    def test_rejects_image_base_rva_overflow(self):
        common = self.load_common()
        data = bytearray(self.make_pe())
        struct.pack_into("<I", data, 0x80 + 24 + 28, 0xFFFFF000)
        with self.assertRaises(ValueError):
            common.pe_layout(bytes(data))

    def test_verified_reader_rejects_wrong_hash(self):
        common = self.load_common()
        with tempfile.NamedTemporaryFile() as file:
            file.write(self.make_pe())
            file.flush()
            with self.assertRaises(RuntimeError):
                common.read_verified_pe(file.name, expected="0" * 64)

    def test_hash_and_use_share_one_buffer(self):
        common = self.load_common()
        with tempfile.NamedTemporaryFile() as file:
            expected = hashlib.sha256(self.make_pe()).hexdigest()
            with mock.patch.object(
                common.Path, "read_bytes", side_effect=[self.make_pe(), b"replacement"]
            ) as read_bytes:
                data = common.read_verified_pe(file.name, expected)
                actual = common.verify_pe_sha256(file.name, expected)
            self.assertEqual(read_bytes.call_count, 1)
            self.assertEqual(data, self.make_pe())
            self.assertEqual(actual, expected)


if __name__ == "__main__":
    unittest.main()
