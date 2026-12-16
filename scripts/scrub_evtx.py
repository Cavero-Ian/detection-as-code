#!/usr/bin/env python3
"""Zero the unused space in EVTX chunks.

Windows can export .evtx files whose unused chunk space still holds leftovers
from other event logs. Event viewers do not show this data, but it is in the file.

Usage:
  python scripts/scrub_evtx.py FILE...          scrub files in place
  python scripts/scrub_evtx.py --check FILE...  exit 1 if any file has leftovers
"""
import argparse
import struct
import sys
from pathlib import Path

FILE_HEADER = 4096
CHUNK_SIZE = 65536
CHUNK_HEADER = 512
RECORD_MAGIC = b"\x2a\x2a\x00\x00"


def scrub(data: bytes) -> bytes:
    """Return data with every byte outside the event records zeroed."""
    if data[:8] != b"ElfFile\x00":
        raise ValueError("not an EVTX file")
    if len(data) < FILE_HEADER + CHUNK_SIZE or (len(data) - FILE_HEADER) % CHUNK_SIZE:
        raise ValueError("unexpected EVTX size")
    out = bytearray(data)
    for start in range(FILE_HEADER, len(out), CHUNK_SIZE):
        if out[start:start + 8] != b"ElfChnk\x00":
            out[start:start + CHUNK_SIZE] = bytes(CHUNK_SIZE)
            continue
        free = struct.unpack_from("<I", out, start + 48)[0]
        if not CHUNK_HEADER <= free <= CHUNK_SIZE:
            raise ValueError(f"invalid free-space offset in chunk at {start}")
        # The records must end exactly where the header says free space begins.
        pos = CHUNK_HEADER
        while pos < free:
            if out[start + pos:start + pos + 4] != RECORD_MAGIC:
                raise ValueError(f"invalid record at {start + pos}")
            size = struct.unpack_from("<I", out, start + pos + 4)[0]
            if size < 28 or pos + size > free:
                raise ValueError(f"invalid record size at {start + pos}")
            pos += size
        out[start + free:start + CHUNK_SIZE] = bytes(CHUNK_SIZE - free)
    return bytes(out)


def main() -> int:
    parser = argparse.ArgumentParser(description="Zero the unused space in EVTX chunks.")
    parser.add_argument("--check", action="store_true", help="report only, change nothing")
    parser.add_argument("files", nargs="+", type=Path)
    args = parser.parse_args()

    failed = False
    for path in args.files:
        try:
            data = path.read_bytes()
            clean = scrub(data)
        except (OSError, ValueError) as exc:
            print(f"[ERROR] {path}: {exc}")
            failed = True
            continue
        leftover = sum(a != b for a, b in zip(data, clean))
        if not leftover:
            print(f"[CLEAN] {path}")
        elif args.check:
            print(f"[DIRTY] {path}: {leftover} leftover bytes")
            failed = True
        else:
            path.write_bytes(clean)
            print(f"[SCRUBBED] {path}: {leftover} leftover bytes removed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
