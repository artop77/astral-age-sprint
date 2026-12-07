#!/usr/bin/env python3
"""Astral Age Sprint entrypoint.

Copies the pre-rendered 8-still sheet (keyframes.jpg) next to this file to
the make.fun output slot and prints the destination path. Standard library
only; no network, no video tools at run time.
"""
import os
import shutil
import sys


def sheet_path():
    """Absolute path of the sheet shipped beside this entrypoint."""
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(here, "keyframes.jpg")


def output_path():
    """Destination honoring MAKEFUN_OUTPUT_DIR, defaulting to /output."""
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    return os.path.join(out_dir, "entry.png")


def check_sheet(path):
    """Small guard: the sheet must exist, be a JPEG, and fit the gate caps."""
    if not os.path.isfile(path):
        raise SystemExit("missing keyframes.jpg next to main.py")
    size = os.path.getsize(path)
    if size == 0 or size > 1048576:
        raise SystemExit("keyframes.jpg size %d bytes is outside the gate caps" % size)
    with open(path, "rb") as fh:
        head = fh.read(3)
    if head[:2] != b"\xff\xd8":
        raise SystemExit("keyframes.jpg is not a JPEG")
    return size


def main():
    src = sheet_path()
    check_sheet(src)
    dst = output_path()
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copyfile(src, dst)
    if os.path.getsize(dst) != os.path.getsize(src):
        raise SystemExit("copy to %s came out short" % dst)
    print(dst)
    return 0


if __name__ == "__main__":
    sys.exit(main())
