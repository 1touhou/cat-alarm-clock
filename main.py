#!/usr/bin/env python3
"""World's Worst Alarm Clock: Wake the Cat.

Copies the bundled caption-free entry.png to $OUTPUT_DIR/entry.png
(default /output), validating the PNG structure before and after.
Standard library only.
"""

import os
import struct
import sys
from pathlib import Path

EXPECTED_WIDTH = 1024
EXPECTED_HEIGHT = 1024
MAX_BYTES = 1_048_576  # 1 MiB gate limit
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def validate_png(data: bytes, label: str) -> tuple[int, int]:
    """Check signature, IHDR dimensions, size cap, and IEND trailer."""
    if len(data) > MAX_BYTES:
        raise ValueError(
            f"{label}: {len(data)} bytes exceeds the 1 MiB gate limit "
            f"({MAX_BYTES} bytes)"
        )
    if len(data) < 8 + 25 + 12:
        raise ValueError(
            f"{label}: only {len(data)} bytes, too short to hold a PNG "
            "signature, IHDR, and IEND"
        )
    if data[:8] != PNG_SIGNATURE:
        raise ValueError(f"{label}: missing PNG signature")
    # First chunk must be IHDR: length(4) type(4) data(13) crc(4).
    ihdr_length = struct.unpack(">I", data[8:12])[0]
    if data[12:16] != b"IHDR" or ihdr_length != 13:
        raise ValueError(f"{label}: first chunk is not a 13-byte IHDR")
    width, height = struct.unpack(">II", data[16:24])
    if (width, height) != (EXPECTED_WIDTH, EXPECTED_HEIGHT):
        raise ValueError(
            f"{label}: dimensions are {width}x{height}, "
            f"expected {EXPECTED_WIDTH}x{EXPECTED_HEIGHT}"
        )
    # A whole PNG ends with the empty IEND chunk (length 0 + type + CRC).
    if data[-12:-8] != b"\x00\x00\x00\x00" or data[-8:-4] != b"IEND":
        raise ValueError(f"{label}: missing IEND trailer, file may be truncated")
    return width, height


def main() -> int:
    source = Path(__file__).resolve().parent / "entry.png"
    if not source.is_file():
        print(f"error: bundled image not found at {source}", file=sys.stderr)
        return 1

    data = source.read_bytes()
    try:
        width, height = validate_png(data, "entry.png")
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    output_dir = Path(os.environ.get("OUTPUT_DIR") or "/output")
    output_dir.mkdir(parents=True, exist_ok=True)
    destination = output_dir / "entry.png"
    destination.write_bytes(data)

    # Read the written file back and confirm it survived byte-for-byte.
    written = destination.read_bytes()
    try:
        validate_png(written, str(destination))
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    if written != data:
        print(
            "error: written file does not match the bundled entry.png",
            file=sys.stderr,
        )
        return 1

    print(
        f"entry.png: {width}x{height}, {len(written)} bytes "
        f"(limit {MAX_BYTES}), written to {destination}, bytes verified"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
