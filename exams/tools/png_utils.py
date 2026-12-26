"""Pure-stdlib PNG reader, writer, luminance analyzer, and cropper."""

from __future__ import annotations

import struct
import zlib
from dataclasses import dataclass
from pathlib import Path

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"

_CHANNELS_BY_COLOR_TYPE: dict[int, int] = {
    0: 1,  # Grayscale
    2: 3,  # RGB
    3: 1,  # Indexed palette
    4: 2,  # Grayscale + Alpha
    6: 4,  # RGBA
}

_ALLOWED_BIT_DEPTHS: dict[int, frozenset[int]] = {
    0: frozenset({1, 2, 4, 8, 16}),
    2: frozenset({8, 16}),
    3: frozenset({1, 2, 4, 8}),
    4: frozenset({8, 16}),
    6: frozenset({8, 16}),
}


@dataclass
class PngImage:
    width: int
    height: int
    bit_depth: int
    color_type: int
    rgba_rows: list[bytes]


def _make_chunk(chunk_type: bytes, data: bytes) -> bytes:
    crc = zlib.crc32(chunk_type + data) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + chunk_type + data + struct.pack(">I", crc)


def _unfilter_row(
    filter_type: int,
    row: memoryview,
    prev: bytes | bytearray,
    bpp: int,
) -> bytearray:
    row_len = len(row)
    if filter_type == 0:
        return bytearray(row)

    recon = bytearray(row_len)
    if filter_type == 1:  # Sub
        recon[:bpp] = row[:bpp]
        for i in range(bpp, row_len):
            recon[i] = (row[i] + recon[i - bpp]) & 0xFF
        return recon

    if filter_type == 2:  # Up
        for i in range(row_len):
            recon[i] = (row[i] + prev[i]) & 0xFF
        return recon

    if filter_type == 3:  # Average
        for i in range(min(bpp, row_len)):
            recon[i] = (row[i] + (prev[i] >> 1)) & 0xFF
        for i in range(bpp, row_len):
            recon[i] = (row[i] + ((recon[i - bpp] + prev[i]) >> 1)) & 0xFF
        return recon

    if filter_type == 4:  # Paeth
        for i in range(row_len):
            a = recon[i - bpp] if i >= bpp else 0
            b = prev[i]
            c = prev[i - bpp] if i >= bpp else 0
            p = a + b - c
            pa = abs(p - a)
            pb = abs(p - b)
            pc = abs(p - c)
            if pa <= pb and pa <= pc:
                pr = a
            elif pb <= pc:
                pr = b
            else:
                pr = c
            recon[i] = (row[i] + pr) & 0xFF
        return recon

    raise ValueError(f"Unsupported PNG filter type: {filter_type}")


def _unpack_samples(row: bytes | bytearray, width: int, bit_depth: int) -> list[int]:
    mask = (1 << bit_depth) - 1
    out: list[int] = []
    for byte in row:
        for shift in range(8 - bit_depth, -1, -bit_depth):
            out.append((byte >> shift) & mask)
            if len(out) == width:
                return out
    return out


def _convert_row_to_rgba(
    recon: bytearray,
    width: int,
    bit_depth: int,
    color_type: int,
    full_alpha: bytes,
    palette_rgba: list[bytes] | None,
    trns_gray: int | None,
    trns_rgb: tuple[int, int, int] | None,
) -> bytes:
    if color_type == 6:
        if bit_depth == 8:
            return bytes(recon)
        out = bytearray(width * 4)
        out[0::4] = recon[0::8]
        out[1::4] = recon[2::8]
        out[2::4] = recon[4::8]
        out[3::4] = recon[6::8]
        return bytes(out)

    if color_type == 2:
        if bit_depth == 8 and trns_rgb is None:
            out = bytearray(width * 4)
            out[0::4] = recon[0::3]
            out[1::4] = recon[1::3]
            out[2::4] = recon[2::3]
            out[3::4] = full_alpha
            return bytes(out)
        if bit_depth == 16 and trns_rgb is None:
            out = bytearray(width * 4)
            out[0::4] = recon[0::6]
            out[1::4] = recon[2::6]
            out[2::4] = recon[4::6]
            out[3::4] = full_alpha
            return bytes(out)
        out = bytearray(width * 4)
        if bit_depth == 8:
            for x in range(width):
                r, g, b = recon[x * 3], recon[x * 3 + 1], recon[x * 3 + 2]
                a = 0 if (r, g, b) == trns_rgb else 255
                o = x * 4
                out[o], out[o + 1], out[o + 2], out[o + 3] = r, g, b, a
        else:
            for x in range(width):
                s = x * 6
                r_hi, g_hi, b_hi = recon[s], recon[s + 2], recon[s + 4]
                r16 = (r_hi << 8) | recon[s + 1]
                g16 = (g_hi << 8) | recon[s + 3]
                b16 = (b_hi << 8) | recon[s + 5]
                a = 0 if (r16, g16, b16) == trns_rgb else 255
                o = x * 4
                out[o], out[o + 1], out[o + 2], out[o + 3] = r_hi, g_hi, b_hi, a
        return bytes(out)

    if color_type == 0:
        if bit_depth == 8 and trns_gray is None:
            out = bytearray(width * 4)
            out[0::4] = recon
            out[1::4] = recon
            out[2::4] = recon
            out[3::4] = full_alpha
            return bytes(out)
        if bit_depth == 16 and trns_gray is None:
            hi = recon[0::2]
            out = bytearray(width * 4)
            out[0::4] = hi
            out[1::4] = hi
            out[2::4] = hi
            out[3::4] = full_alpha
            return bytes(out)
        out = bytearray(width * 4)
        if bit_depth < 8:
            scale = 255 // ((1 << bit_depth) - 1)
            samples = _unpack_samples(recon, width, bit_depth)
            for x, sample in enumerate(samples):
                v = sample * scale
                a = 0 if (trns_gray is not None and sample == trns_gray) else 255
                o = x * 4
                out[o], out[o + 1], out[o + 2], out[o + 3] = v, v, v, a
        elif bit_depth == 8:
            for x, v in enumerate(recon):
                a = 0 if (trns_gray is not None and v == trns_gray) else 255
                o = x * 4
                out[o], out[o + 1], out[o + 2], out[o + 3] = v, v, v, a
        else:
            for x in range(width):
                s = x * 2
                hi = recon[s]
                raw16 = (hi << 8) | recon[s + 1]
                a = 0 if (trns_gray is not None and raw16 == trns_gray) else 255
                o = x * 4
                out[o], out[o + 1], out[o + 2], out[o + 3] = hi, hi, hi, a
        return bytes(out)

    if color_type == 4:
        out = bytearray(width * 4)
        if bit_depth == 8:
            g = recon[0::2]
            out[0::4] = g
            out[1::4] = g
            out[2::4] = g
            out[3::4] = recon[1::2]
        else:
            g = recon[0::4]
            out[0::4] = g
            out[1::4] = g
            out[2::4] = g
            out[3::4] = recon[2::4]
        return bytes(out)

    if color_type == 3:
        if palette_rgba is None:
            raise ValueError("Missing PLTE chunk for indexed PNG")
        indices = recon if bit_depth == 8 else _unpack_samples(recon, width, bit_depth)
        palette_len = len(palette_rgba)
        out_parts: list[bytes] = []
        for idx in indices:
            if idx >= palette_len:
                raise ValueError(f"Palette index out of range: {idx} >= {palette_len}")
            out_parts.append(palette_rgba[idx])
        return b"".join(out_parts)

    raise ValueError(f"Unsupported PNG color type: {color_type}")


def read_png(path: Path) -> PngImage:
    """Read a non-interlaced PNG file and decode it to 8-bit RGBA rows."""
    data = Path(path).read_bytes()
    if len(data) < 8 or data[:8] != PNG_SIGNATURE:
        raise ValueError("Invalid PNG signature")

    pos = 8
    seen_chunks = 0
    ihdr: tuple[int, int, int, int] | None = None
    palette: list[tuple[int, int, int]] | None = None
    trns: bytes | None = None
    idat_parts: list[bytes] = []
    saw_iend = False

    while pos < len(data):
        if pos + 8 > len(data):
            raise ValueError("Truncated PNG chunk header")
        length = struct.unpack_from(">I", data, pos)[0]
        chunk_type = data[pos + 4 : pos + 8]
        pos += 8
        if pos + length + 4 > len(data):
            raise ValueError(f"Truncated PNG chunk: {chunk_type.decode('ascii', errors='replace')}")
        chunk_data = data[pos : pos + length]
        expected_crc = struct.unpack_from(">I", data, pos + length)[0]
        pos += length + 4

        actual_crc = zlib.crc32(chunk_type + chunk_data) & 0xFFFFFFFF
        if actual_crc != expected_crc:
            raise ValueError(f"CRC mismatch in PNG chunk: {chunk_type.decode('ascii', errors='replace')}")

        if chunk_type == b"IHDR":
            if seen_chunks != 0 or ihdr is not None:
                raise ValueError("IHDR chunk must appear once and first")
            if length != 13:
                raise ValueError(f"Invalid IHDR chunk length: {length}")
            width, height, bit_depth, color_type, compression, filter_method, interlace = (
                struct.unpack(">IIBBBBB", chunk_data)
            )
            if width <= 0 or height <= 0:
                raise ValueError(f"Invalid PNG dimensions: {width}x{height}")
            if compression != 0:
                raise ValueError(f"Unsupported PNG compression method: {compression}")
            if filter_method != 0:
                raise ValueError(f"Unsupported PNG filter method: {filter_method}")
            if interlace != 0:
                raise ValueError("Unsupported interlaced PNG")
            if color_type not in _ALLOWED_BIT_DEPTHS:
                raise ValueError(f"Unsupported PNG color type: {color_type}")
            if bit_depth not in _ALLOWED_BIT_DEPTHS[color_type]:
                raise ValueError(f"Unsupported bit depth {bit_depth} for color type {color_type}")
            ihdr = (width, height, bit_depth, color_type)
        elif chunk_type == b"PLTE":
            if ihdr is None:
                raise ValueError("PLTE chunk encountered before IHDR")
            if length == 0 or length > 256 * 3 or length % 3 != 0:
                raise ValueError(f"Invalid PLTE chunk length: {length}")
            palette = [
                (chunk_data[i], chunk_data[i + 1], chunk_data[i + 2])
                for i in range(0, length, 3)
            ]
        elif chunk_type == b"tRNS":
            if ihdr is None:
                raise ValueError("tRNS chunk encountered before IHDR")
            color_type = ihdr[3]
            if color_type == 0 and length != 2:
                raise ValueError(f"Invalid tRNS length for grayscale PNG: {length}")
            if color_type == 2 and length != 6:
                raise ValueError(f"Invalid tRNS length for RGB PNG: {length}")
            if color_type == 3:
                if palette is None:
                    raise ValueError("tRNS chunk encountered before PLTE")
                if length > len(palette):
                    raise ValueError("tRNS chunk exceeds palette size")
            if color_type in (4, 6):
                raise ValueError(f"Invalid tRNS chunk for color type {color_type}")
            trns = chunk_data
        elif chunk_type == b"IDAT":
            if ihdr is None:
                raise ValueError("IDAT chunk encountered before IHDR")
            idat_parts.append(chunk_data)
        elif chunk_type == b"IEND":
            saw_iend = True
            seen_chunks += 1
            break

        seen_chunks += 1

    if ihdr is None:
        raise ValueError("Missing IHDR chunk")
    if not idat_parts:
        raise ValueError("Missing IDAT chunk")
    if not saw_iend:
        raise ValueError("Truncated PNG: missing IEND chunk")

    width, height, bit_depth, color_type = ihdr
    if color_type == 3 and palette is None:
        raise ValueError("Missing PLTE chunk for indexed PNG")

    try:
        raw_data = zlib.decompress(b"".join(idat_parts))
    except zlib.error as exc:
        raise ValueError(f"Corrupt PNG image data: {exc}") from exc

    bits_per_pixel = _CHANNELS_BY_COLOR_TYPE[color_type] * bit_depth
    raw_row_bytes = (bits_per_pixel * width + 7) // 8
    stride = 1 + raw_row_bytes
    expected_len = height * stride
    if len(raw_data) != expected_len:
        raise ValueError(
            f"Truncated or corrupt PNG scanlines: expected {expected_len} bytes, got {len(raw_data)}"
        )

    palette_rgba: list[bytes] | None = None
    if palette is not None:
        palette_rgba = [
            bytes((r, g, b, trns[i] if (trns is not None and i < len(trns)) else 255))
            for i, (r, g, b) in enumerate(palette)
        ]

    trns_gray: int | None = None
    trns_rgb: tuple[int, int, int] | None = None
    if trns is not None:
        if color_type == 0:
            trns_gray = struct.unpack(">H", trns)[0]
        elif color_type == 2:
            trns_rgb = struct.unpack(">HHH", trns)

    filter_bpp = max(1, (bits_per_pixel + 7) // 8)
    full_alpha = b"\xff" * width
    prev: bytes | bytearray = bytes(raw_row_bytes)
    raw_view = memoryview(raw_data)
    rgba_rows: list[bytes] = []

    for y in range(height):
        row_start = y * stride
        filter_type = raw_data[row_start]
        row_slice = raw_view[row_start + 1 : row_start + stride]
        recon = _unfilter_row(filter_type, row_slice, prev, filter_bpp)
        rgba_rows.append(
            _convert_row_to_rgba(
                recon,
                width,
                bit_depth,
                color_type,
                full_alpha,
                palette_rgba,
                trns_gray,
                trns_rgb,
            )
        )
        prev = recon

    return PngImage(
        width=width,
        height=height,
        bit_depth=bit_depth,
        color_type=color_type,
        rgba_rows=rgba_rows,
    )


def write_png(path: Path, width: int, height: int, rgba_rows: list[bytes]) -> None:
    """Write an 8-bit RGBA PNG file using scanline filter type 0."""
    if width <= 0 or height <= 0:
        raise ValueError(f"Invalid PNG dimensions: {width}x{height}")
    if len(rgba_rows) != height:
        raise ValueError(f"Expected {height} rows, got {len(rgba_rows)}")
    expected_row_len = width * 4
    for y, row in enumerate(rgba_rows):
        if len(row) != expected_row_len:
            raise ValueError(
                f"Row {y} has length {len(row)}, expected {expected_row_len}"
            )

    out_path = Path(path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    raw_scanlines = b"".join(b"\x00" + bytes(row) for row in rgba_rows)
    idat = zlib.compress(raw_scanlines)
    payload = (
        PNG_SIGNATURE
        + _make_chunk(b"IHDR", ihdr)
        + _make_chunk(b"IDAT", idat)
        + _make_chunk(b"IEND", b"")
    )
    out_path.write_bytes(payload)


def dark_pixel_ratio(img: PngImage, luminance_threshold: int = 230) -> float:
    """Return the fraction of pixels darker than luminance_threshold after white compositing."""
    if img.width <= 0 or img.height <= 0 or not img.rgba_rows:
        return 0.0
    if len(img.rgba_rows) != img.height:
        raise ValueError(f"Expected {img.height} rows, got {len(img.rgba_rows)}")

    expected_row_len = img.width * 4
    white_row = b"\xff" * expected_row_len
    dark_count = 0

    for y, row in enumerate(img.rgba_rows):
        if len(row) != expected_row_len:
            raise ValueError(
                f"Row {y} has length {len(row)}, expected {expected_row_len}"
            )
        if luminance_threshold <= 255 and row == white_row:
            continue
        for r, g, b, a in zip(row[0::4], row[1::4], row[2::4], row[3::4]):
            if a == 0:
                lum = 255.0
            elif a == 255:
                if r == 255 and g == 255 and b == 255:
                    lum = 255.0
                else:
                    lum = 0.299 * r + 0.587 * g + 0.114 * b
            else:
                alpha = a / 255.0
                inv = 1.0 - alpha
                rc = r * alpha + 255.0 * inv
                gc = g * alpha + 255.0 * inv
                bc = b * alpha + 255.0 * inv
                lum = 0.299 * rc + 0.587 * gc + 0.114 * bc
            if lum < luminance_threshold:
                dark_count += 1

    return dark_count / (img.width * img.height)


def is_blank_page(
    path: Path,
    luminance_threshold: int = 230,
    ratio_threshold: float = 0.002,
) -> bool:
    """Return True if the PNG page has fewer dark pixels than ratio_threshold."""
    return dark_pixel_ratio(read_png(path), luminance_threshold=luminance_threshold) < ratio_threshold


def crop_png(src: Path, dst: Path, box: tuple[int, int, int, int]) -> None:
    """Crop a rectangular box (left, top, right, bottom) from src PNG and write to dst."""
    img = read_png(src)
    left, top, right, bottom = box
    if not (0 <= left < right <= img.width and 0 <= top < bottom <= img.height):
        raise ValueError(
            f"Crop box {box} out of bounds for image size {img.width}x{img.height}"
        )

    byte_left = left * 4
    byte_right = right * 4
    cropped_rows = [row[byte_left:byte_right] for row in img.rgba_rows[top:bottom]]
    write_png(dst, right - left, bottom - top, cropped_rows)
