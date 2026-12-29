"""Time a known single QR fixture and verify every decoded field."""

from __future__ import annotations

import argparse
import json
import math
import platform
import statistics
import time
from pathlib import Path

from pyzxing import BarCodeReader
from pyzxing.config import Config
from pyzxing.utils import sha256


def measure(call, count, expected):
    samples = []
    for _ in range(count):
        start = time.perf_counter_ns()
        result = call()
        samples.append((time.perf_counter_ns() - start) / 1e6)
        if result != expected:
            raise ValueError("Result differs from the reference decode")
    return {
        "count": count,
        "median_ms": round(statistics.median(samples), 3),
        "p95_ms": round(sorted(samples)[math.ceil(0.95 * count) - 1], 3),
        "samples_ms": [round(value, 3) for value in samples],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jar-path", type=Path)
    parser.add_argument(
        "--runs", type=int, default=100, help="Warm calls for each session input"
    )
    parser.add_argument(
        "--starts", type=int, default=10, help="Fresh JVMs for each startup test"
    )
    args = parser.parse_args()
    if min(args.runs, args.starts) < 1:
        parser.error("sample counts must be positive")

    image = Path(__file__).resolve().parents[1] / "src/resources/qrcode.png"
    reader = BarCodeReader(jar_path=args.jar_path)
    payload = image.read_bytes()
    hints = {"multi": False, "possible_formats": ["QR_CODE"]}
    expected = reader.decode(image, **hints)
    if (
        len(expected) != 1
        or expected[0].get("raw") != image.with_suffix(".txt").read_bytes().strip()
    ):
        raise ValueError("Check the reference fixture and Runner")
    memory = [dict(expected[0], filename=b"memory:///image")]

    def fresh_session():
        with reader.session() as stream:
            return stream.decode(image, **hints)

    report = {
        "python": platform.python_version(),
        "system": platform.system(),
        "machine": platform.machine(),
        "pyzxing": Config.VERSION,
        "jar_sha256": sha256(reader.lib_path),
        "image_sha256": sha256(image),
        "hints": hints,
        "warmups_per_input": 5,
        "one_shot_file": measure(
            lambda: reader.decode(image, **hints), args.starts, expected
        ),
        "session_open_file_close": measure(fresh_session, args.starts, expected),
    }
    with reader.session() as stream:

        def file_call():
            return stream.decode(image, **hints)

        def bytes_call():
            return stream.decode_bytes(payload, **hints)

        measure(file_call, 5, expected)
        measure(bytes_call, 5, memory)
        report["session_file"] = measure(file_call, args.runs, expected)
        report["session_bytes"] = measure(bytes_call, args.runs, memory)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
