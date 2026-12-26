#!/usr/bin/env python3
"""Wordless Standoff: Robot Vacuum vs. One Stubborn Sock entry.

Writes the shipped picture to /output/entry.png. The gate allows a whole
PNG or JPEG of at most 1 MiB at 1024x1024; the shipped file is
JPEG-encoded so the detailed rug-level scene stays well under the cap.
The JPEG check also proves completeness (SOI, EOI, start-of-scan, and
in-bounds segment lengths), so a truncated picture cannot ship.
"""
import os
import struct
from pathlib import Path

MAX_BYTES = 1_048_576
SIZE = 1024


def jpeg_size(data):
    # Stricter completeness: a whole JPEG starts with SOI, ends with EOI,
    # carries a start-of-scan, and every header segment length must land
    # inside the file. A truncated or padded file is rejected, not sized.
    if len(data) < 4 or data[:2] != b"\xff\xd8" or data[-2:] != b"\xff\xd9":
        return None
    dims = None
    saw_scan = False
    i = 2
    while i + 4 <= len(data):
        if data[i] != 0xFF:
            return None  # header segments are contiguous until the scan
        marker = data[i + 1]
        if marker == 0xDA:  # start of scan: entropy data follows to EOI
            saw_scan = True
            break
        if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD9:
            i += 2
            continue
        length = struct.unpack(">H", data[i + 2:i + 4])[0]
        if length < 2 or i + 2 + length > len(data):
            return None
        if marker in (0xC0, 0xC1, 0xC2):
            if length < 7:
                return None
            height, width = struct.unpack(">HH", data[i + 5:i + 9])
            dims = (width, height)
        i += 2 + length
    return dims if saw_scan else None


def png_size(data):
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    return struct.unpack(">II", data[16:24])


def validate(data, label):
    assert data, f"{label}: empty file"
    assert len(data) <= MAX_BYTES, f"{label}: {len(data)} bytes over 1 MiB"
    dims = png_size(data) or jpeg_size(data)
    assert dims is not None, f"{label}: not a whole PNG or JPEG"
    assert dims == (SIZE, SIZE), f"{label}: dims {dims} != 1024x1024"
    return dims


def main():
    here = Path(__file__).resolve().parent
    data = (here / "entry.png").read_bytes()
    validate(data, "shipped entry.png")  # first pass: source file
    out_dir = Path(os.environ.get("OUTPUT_DIR", "/output"))
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / "entry.png"
    out.write_bytes(data)
    written = out.read_bytes()
    assert written == data, "written bytes differ from shipped bytes"
    validate(written, "/output/entry.png")  # second pass: written file
    print(f"OK {out} {len(written)} bytes 1024x1024")


if __name__ == "__main__":
    main()
