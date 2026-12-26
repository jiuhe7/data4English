"""Unit tests for pure-stdlib PNG utilities and render_pages CLI."""

from __future__ import annotations

import struct
import subprocess
import sys
import tempfile
import unittest
import zlib
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
TOOLS_DIR = REPO_ROOT / "exams" / "tools"
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from png_utils import (  # noqa: E402
    PngImage,
    crop_png,
    dark_pixel_ratio,
    is_blank_page,
    read_png,
    write_png,
)

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def _make_chunk(chunk_type: bytes, data: bytes) -> bytes:
    crc = zlib.crc32(chunk_type + data) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + chunk_type + data + struct.pack(">I", crc)


def _build_png(
    width: int,
    height: int,
    bit_depth: int,
    color_type: int,
    raw_scanlines: bytes,
    *,
    interlace: int = 0,
    plte: bytes | None = None,
    trns: bytes | None = None,
) -> bytes:
    ihdr = struct.pack(">IIBBBBB", width, height, bit_depth, color_type, 0, 0, interlace)
    parts = [PNG_SIGNATURE, _make_chunk(b"IHDR", ihdr)]
    if plte is not None:
        parts.append(_make_chunk(b"PLTE", plte))
    if trns is not None:
        parts.append(_make_chunk(b"tRNS", trns))
    parts.append(_make_chunk(b"IDAT", zlib.compress(raw_scanlines)))
    parts.append(_make_chunk(b"IEND", b""))
    return b"".join(parts)


def _solid_white_rows(width: int, height: int) -> list[bytes]:
    white_row = b"\xff\xff\xff\xff" * width
    return [white_row for _ in range(height)]


def _set_pixel(rows: list[bytes], x: int, y: int, rgba: tuple[int, int, int, int]) -> None:
    row = bytearray(rows[y])
    offset = x * 4
    row[offset : offset + 4] = bytes(rgba)
    rows[y] = bytes(row)


def _paeth_predictor(a: int, b: int, c: int) -> int:
    p = a + b - c
    pa = abs(p - a)
    pb = abs(p - b)
    pc = abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    if pb <= pc:
        return b
    return c


class TestPngUtils(unittest.TestCase):
    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmpdir.name)

    def tearDown(self) -> None:
        self._tmpdir.cleanup()

    def test_roundtrip_rgba_png(self) -> None:
        width, height = 20, 10
        rows: list[bytes] = []
        for y in range(height):
            row = bytearray()
            for x in range(width):
                r = (x * 13) % 256
                g = (y * 25) % 256
                b = (x * 7 + y * 11) % 256
                a = 255 if (x + y) % 3 else 128
                row.extend((r, g, b, a))
            rows.append(bytes(row))

        out = self.tmp / "nested" / "roundtrip.png"
        write_png(out, width, height, rows)

        img = read_png(out)
        self.assertEqual(img.width, width)
        self.assertEqual(img.height, height)
        self.assertEqual(img.bit_depth, 8)
        self.assertEqual(img.color_type, 6)
        self.assertEqual(img.rgba_rows, rows)

    def test_blank_page_with_faint_bleed_through(self) -> None:
        width, height = 200, 200
        rows = _solid_white_rows(width, height)
        for i in range(50):
            _set_pixel(rows, i % width, i // width, (180, 180, 180, 255))

        path = self.tmp / "blank.png"
        write_png(path, width, height, rows)
        self.assertAlmostEqual(dark_pixel_ratio(read_png(path)), 50 / 40000, places=8)
        self.assertTrue(is_blank_page(path))

    def test_non_blank_page_with_text_like_pixels(self) -> None:
        width, height = 200, 200
        rows = _solid_white_rows(width, height)
        for i in range(400):
            _set_pixel(rows, i % width, i // width, (20, 20, 20, 255))

        path = self.tmp / "text.png"
        write_png(path, width, height, rows)
        self.assertAlmostEqual(dark_pixel_ratio(read_png(path)), 400 / 40000, places=8)
        self.assertFalse(is_blank_page(path))

    def test_crop_png_and_bounds_error(self) -> None:
        width, height = 20, 12
        rows: list[bytes] = []
        for y in range(height):
            row = bytearray()
            for x in range(width):
                row.extend((x * 10, y * 20, (x + y) * 5, 255))
            rows.append(bytes(row))

        src = self.tmp / "src.png"
        dst = self.tmp / "sub" / "cropped.png"
        write_png(src, width, height, rows)

        crop_png(src, dst, (2, 3, 12, 8))
        cropped = read_png(dst)
        self.assertEqual((cropped.width, cropped.height), (10, 5))
        self.assertEqual(cropped.rgba_rows[0][:4], rows[3][2 * 4 : 3 * 4])
        for cy in range(5):
            self.assertEqual(cropped.rgba_rows[cy], rows[3 + cy][2 * 4 : 12 * 4])

        invalid_boxes = [
            (-1, 0, 5, 5),
            (0, -1, 5, 5),
            (5, 0, 5, 5),
            (6, 0, 5, 5),
            (0, 4, 5, 4),
            (0, 0, 21, 5),
            (0, 0, 5, 13),
        ]
        for box in invalid_boxes:
            with self.subTest(box=box):
                with self.assertRaises(ValueError):
                    crop_png(src, self.tmp / "bad.png", box)

    def test_invalid_png_and_interlaced_rejected(self) -> None:
        bad_sig = self.tmp / "not_a_png.bin"
        bad_sig.write_bytes(b"definitely not a png")
        with self.assertRaises(ValueError):
            read_png(bad_sig)

        interlaced = self.tmp / "interlaced.png"
        interlaced.write_bytes(_build_png(2, 2, 8, 6, b"\x00" * (2 * (1 + 8)), interlace=1))
        with self.assertRaisesRegex(ValueError, "interlaced"):
            read_png(interlaced)

        missing_ihdr = self.tmp / "no_ihdr.png"
        missing_ihdr.write_bytes(
            PNG_SIGNATURE + _make_chunk(b"IDAT", zlib.compress(b"\x00")) + _make_chunk(b"IEND", b"")
        )
        with self.assertRaises(ValueError):
            read_png(missing_ihdr)

        missing_idat = self.tmp / "no_idat.png"
        ihdr = struct.pack(">IIBBBBB", 2, 2, 8, 2, 0, 0, 0)
        missing_idat.write_bytes(
            PNG_SIGNATURE + _make_chunk(b"IHDR", ihdr) + _make_chunk(b"IEND", b"")
        )
        with self.assertRaises(ValueError):
            read_png(missing_idat)

        truncated = self.tmp / "truncated.png"
        truncated.write_bytes(_build_png(2, 2, 8, 6, b"\x00" * 5))
        with self.assertRaises(ValueError):
            read_png(truncated)

    def test_grayscale_and_rgb_and_palette_pngs_supported(self) -> None:
        # Grayscale (color_type=0): 4x1 -> [0, 100, 240, 255] => 2 dark (< 230)
        gray_raw = b"\x00" + bytes([0, 100, 240, 255])
        gray_path = self.tmp / "gray.png"
        gray_path.write_bytes(_build_png(4, 1, 8, 0, gray_raw))
        gray_img = read_png(gray_path)
        self.assertEqual(gray_img.color_type, 0)
        self.assertAlmostEqual(dark_pixel_ratio(gray_img), 0.5, places=8)

        # RGB (color_type=2): 4x1 -> dark, white, near-white (240), dark => 2/4
        rgb_raw = b"\x00" + bytes(
            [10, 10, 10, 255, 255, 255, 240, 240, 240, 0, 50, 100]
        )
        rgb_path = self.tmp / "rgb.png"
        rgb_path.write_bytes(_build_png(4, 1, 8, 2, rgb_raw))
        rgb_img = read_png(rgb_path)
        self.assertEqual(rgb_img.color_type, 2)
        self.assertAlmostEqual(dark_pixel_ratio(rgb_img), 0.5, places=8)

        # Indexed palette (color_type=3): 4x1 -> indices [0, 1, 2, 1]
        # 0: white (255,255,255), 1: black (0,0,0), 2: mid-gray (200,200,200) => 3/4 dark
        plte = bytes([255, 255, 255, 0, 0, 0, 200, 200, 200])
        pal_raw = b"\x00" + bytes([0, 1, 2, 1])
        pal_path = self.tmp / "palette.png"
        pal_path.write_bytes(_build_png(4, 1, 8, 3, pal_raw, plte=plte))
        pal_img = read_png(pal_path)
        self.assertEqual(pal_img.color_type, 3)
        self.assertAlmostEqual(dark_pixel_ratio(pal_img), 0.75, places=8)

    def test_all_five_scanline_filters_decoded(self) -> None:
        width, height = 4, 5
        rows = [
            bytes([10, 20, 30, 255, 50, 60, 70, 255, 90, 100, 110, 255, 130, 140, 150, 255]),
            bytes([15, 25, 35, 255, 45, 55, 65, 255, 85, 95, 105, 255, 125, 135, 145, 255]),
            bytes([20, 30, 40, 255, 40, 50, 60, 255, 80, 90, 100, 255, 120, 130, 140, 255]),
            bytes([25, 35, 45, 255, 35, 45, 55, 255, 75, 85, 95, 255, 115, 125, 135, 255]),
            bytes([30, 40, 50, 255, 30, 40, 50, 255, 70, 80, 90, 255, 110, 120, 130, 255]),
        ]
        bpp = 4
        encoded = bytearray()
        prev = bytes(width * bpp)
        for filter_type, row in enumerate(rows):
            encoded.append(filter_type)
            for i, val in enumerate(row):
                a = row[i - bpp] if i >= bpp else 0
                b = prev[i]
                c = prev[i - bpp] if i >= bpp else 0
                if filter_type == 0:
                    encoded.append(val)
                elif filter_type == 1:
                    encoded.append((val - a) & 0xFF)
                elif filter_type == 2:
                    encoded.append((val - b) & 0xFF)
                elif filter_type == 3:
                    encoded.append((val - ((a + b) >> 1)) & 0xFF)
                elif filter_type == 4:
                    encoded.append((val - _paeth_predictor(a, b, c)) & 0xFF)
            prev = row

        path = self.tmp / "filters.png"
        path.write_bytes(_build_png(width, height, 8, 6, bytes(encoded)))
        img = read_png(path)
        self.assertEqual(img.rgba_rows, rows)

    def test_additional_bit_depths_alpha_and_trns(self) -> None:
        # Empty image returns 0.0
        self.assertEqual(dark_pixel_ratio(PngImage(0, 0, 8, 6, [])), 0.0)

        # Alpha compositing: RGB(0,0,0) with alpha=0 treated as white; alpha=20 -> ~235 (>=230); alpha=100 -> ~155 (<230)
        alpha_img = PngImage(
            width=3,
            height=1,
            bit_depth=8,
            color_type=6,
            rgba_rows=[bytes([0, 0, 0, 0, 0, 0, 0, 20, 0, 0, 0, 100])],
        )
        self.assertAlmostEqual(dark_pixel_ratio(alpha_img), 1 / 3, places=8)

        # 1-bit grayscale with 4 pixels [0, 1, 0, 1] -> 0b0101_0000
        g1 = self.tmp / "g1.png"
        g1.write_bytes(_build_png(4, 1, 1, 0, b"\x00\x50"))
        self.assertAlmostEqual(dark_pixel_ratio(read_png(g1)), 0.5, places=8)

        # 4-bit palette with tRNS making index 1 fully transparent
        plte = bytes([255, 255, 255, 0, 0, 0, 10, 10, 10])
        trns = bytes([255, 0, 255])
        # pixels: [0, 1, 2, 0] -> bytes [0x01, 0x20]
        p4 = self.tmp / "p4.png"
        p4.write_bytes(_build_png(4, 1, 4, 3, b"\x00\x01\x20", plte=plte, trns=trns))
        p4_img = read_png(p4)
        self.assertEqual(p4_img.rgba_rows[0][4:8], bytes([0, 0, 0, 0]))
        self.assertAlmostEqual(dark_pixel_ratio(p4_img), 0.25, places=8)

        # Grayscale + Alpha (color_type=4), 8-bit: [0, 0] (white), [0, 255] (black)
        ga_path = self.tmp / "ga8.png"
        ga_path.write_bytes(_build_png(2, 1, 8, 4, b"\x00\x00\x00\x00\xff"))
        self.assertAlmostEqual(dark_pixel_ratio(read_png(ga_path)), 0.5, places=8)

        # 16-bit RGB (color_type=2): high bytes (0, 0, 0) and (255, 255, 255)
        rgb16_raw = b"\x00" + struct.pack(">HHHHHH", 0x0012, 0x0034, 0x0056, 0xFF00, 0xFF00, 0xFF00)
        rgb16_path = self.tmp / "rgb16.png"
        rgb16_path.write_bytes(_build_png(2, 1, 16, 2, rgb16_raw))
        rgb16_img = read_png(rgb16_path)
        self.assertEqual(rgb16_img.rgba_rows[0], bytes([0, 0, 0, 255, 255, 255, 255, 255]))

    def test_render_pages_cli_help_and_crop(self) -> None:
        script = TOOLS_DIR / "render_pages.py"
        help_res = subprocess.run(
            [sys.executable, str(script), "--help"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(help_res.returncode, 0, msg=help_res.stderr)
        self.assertIn("render", help_res.stdout)
        self.assertIn("crop", help_res.stdout)

        src = self.tmp / "cli_src.png"
        dst = self.tmp / "cli_dst.png"
        rows = _solid_white_rows(10, 8)
        _set_pixel(rows, 2, 3, (12, 34, 56, 255))
        write_png(src, 10, 8, rows)

        crop_res = subprocess.run(
            [sys.executable, str(script), "crop", "--src", str(src), "--dst", str(dst), "--box", "2,3,7,6"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(crop_res.returncode, 0, msg=crop_res.stderr)
        cropped = read_png(dst)
        self.assertEqual((cropped.width, cropped.height), (5, 3))
        self.assertEqual(cropped.rgba_rows[0][:4], bytes([12, 34, 56, 255]))


if __name__ == "__main__":
    unittest.main()
