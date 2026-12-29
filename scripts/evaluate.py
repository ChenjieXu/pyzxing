"""Compare warmed decoders on the same grayscale frames or local labelled images.

Run from a checkout with python -m scripts.evaluate. Comparators are opt-in
developer tools. No label, prediction, or local filename is saved for field data.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import math
import platform
import statistics
import time
from collections import Counter, defaultdict
from importlib import import_module
from importlib.metadata import version
from pathlib import Path
from typing import Callable

import numpy as np

from pyzxing import BarCodeReader
from pyzxing.config import Config
from pyzxing.utils import sha256

ROOT = Path(__file__).resolve().parents[1]


def small_qr():
    reports = ROOT / "reports"
    historical = json.loads((reports / "issue-38-zxing-comparison.json").read_bytes())
    values = historical["corpus"]["values"]
    with gzip.open(reports / "issue-38-gray8.gz") as stream:
        pixels = np.frombuffer(stream.read(), dtype=np.uint8).reshape(
            len(values), 88, 88
        )
    for value, frame in zip(values, pixels):
        yield "small_qr", str(value), frame, [str(value)]


def contrast_cases():
    """Hold out the four inputs used for developing the perturbation examples."""
    for index, (_, name, frame, labels) in enumerate(small_qr()):
        if index % 48 == 0:
            continue
        scaled = np.repeat(np.repeat(frame, 2, axis=0), 2, axis=1).astype(np.uint16)
        for low, high in ((30, 84), (117, 162), (186, 246)):
            gray = low + scaled * (high - low) // 255
            yield "contrast", f"{name}/{low}-{high}", gray.astype(np.uint8), labels


def field_cases(manifest, read):
    entries = json.loads(manifest.read_text(encoding="utf-8"))
    if not isinstance(entries, list) or not entries:
        raise ValueError("Supply a non-empty list of labelled images")
    for number, entry in enumerate(entries, 1):
        if not (
            isinstance(entry, dict)
            and isinstance(entry.get("path"), str)
            and entry["path"]
            and isinstance(entry.get("expected"), list)
            and all(isinstance(item, str) for item in entry["expected"])
        ):
            raise ValueError(
                f"Invalid path or list of expected strings at row {number}"
            )
        yield (
            "field",
            str(number),
            read(manifest.parent / entry["path"]),
            entry["expected"],
        )


def variations(frame, cv2):
    """Keep borders white and use the same fixed perturbations for every source."""
    height, width = frame.shape
    yield "clean", frame
    yield "blur", cv2.GaussianBlur(frame, (9, 9), 2)
    yield "contrast", 105 + frame // 6
    # Pad before rotating so the change in angle does not remove symbol edges.
    margin = math.ceil(max(frame.shape) * 0.16)
    padded = np.pad(frame, margin, constant_values=255)
    rotation = cv2.getRotationMatrix2D((width / 2 + margin, height / 2 + margin), 13, 1)
    yield "tilt", cv2.warpAffine(padded, rotation, padded.shape[::-1], borderValue=255)
    y, x = np.ogrid[:height, :width]
    glare = np.clip(1.3 - abs(x / width - 0.35 - 0.3 * y / height) * 9, 0, 1)
    yield "glare", (frame + (255 - frame) * glare).astype(np.uint8)
    damaged = frame.copy()
    damaged[height * 2 // 5 : height * 3 // 5, width * 2 // 5 : width * 3 // 5] = 255
    yield "occluded", damaged


def corpus(read, cv2):
    """Stratify small QR, simulated changes, one labelled photo, and controls."""
    resources = ROOT / "src/resources"
    matrix = ROOT / "tests/resources/data-matrix"
    for index, case in enumerate(small_qr()):
        yield case
        if index % 48 == 0:
            _, name, frame, labels = case
            scaled = np.repeat(np.repeat(frame, 3, axis=0), 3, axis=1)
            for kind, image in variations(scaled, cv2):
                yield "qr_variants", f"{name}/{kind}", image, labels
    for name, group in (
        ("qrcode", "qr_variants"),
        ("code39", "linear"),
        ("code128", "linear"),
        ("pdf417", "other"),
        ("basic", "other"),
    ):
        if name == "basic":
            expected = json.loads((matrix / "metadata.json").read_bytes())["payload"]
            source = matrix
        else:
            expected = (resources / f"{name}.txt").read_text(encoding="utf-8").strip()
            source = resources
        for kind, image in variations(read(source / f"{name}.png"), cv2):
            yield group, f"{name}/{kind}", image, [expected]
    labels = (resources / "multibarcodes.txt").read_text(encoding="utf-8").splitlines()
    yield "photo", "code39-sheet", read(resources / "multibarcodes.jpg"), labels
    for value in (0, 128, 255):
        yield "negative", f"flat-{value}", np.full((256, 256), value, np.uint8), []
    yield (
        "negative",
        "noise",
        np.random.default_rng(7).integers(256, size=(256, 256), dtype=np.uint8),
        [],
    )
    yield (
        "negative",
        "stripes",
        np.tile(np.repeat([0, 255], 4), (256, 32)).astype(np.uint8),
        [],
    )


def score(expected, actual):
    """Count omitted and extra payloads, including duplicate occurrences."""
    labels, predictions = Counter(expected), Counter(actual)
    return sum((labels - predictions).values()), sum((predictions - labels).values())


def measure(cases, decoders, repeats):
    samples = []
    timings = defaultdict(list)
    summary: dict[str, dict[str, dict[str, float]]] = {}
    warmed = set()
    inputs = {}
    for index, (group, name, frame, expected) in enumerate(cases):
        if group != "field":
            inputs[f"{group}/{name}"] = hashlib.sha256(frame).hexdigest()
        engines = list(decoders[group].items())
        offset = index % len(engines)
        for engine, decode in engines[offset:] + engines[:offset]:
            key = (group, engine)
            if key not in warmed:
                for _ in range(3):
                    decode(frame)
                warmed.add(key)
            ms = []
            previous = None
            for _ in range(repeats):
                start = time.perf_counter_ns()
                actual = decode(frame)
                ms.append(round((time.perf_counter_ns() - start) / 1e6, 5))
                result = sorted(actual)
                if previous is not None and previous != result:
                    raise ValueError(
                        f"Unstable predictions for {group}/{name} using {engine}"
                    )
                previous = result
            missed, extra = score(expected, actual)
            counts = summary.setdefault(group, {}).setdefault(
                engine, {"images": 0, "exact": 0, "missed": 0, "extra": 0}
            )
            counts["images"] += 1
            counts["exact"] += int(not (missed or extra))
            counts["missed"] += missed
            counts["extra"] += extra
            timings[key].extend(ms)
            samples.append(
                {
                    "group": group,
                    "case": name,
                    "engine": engine,
                    "ms": ms,
                    "missed": missed,
                    "extra": extra,
                }
            )
    for (group, engine), ms in timings.items():
        summary[group][engine].update(
            median_ms=round(statistics.median(ms), 4),
            p95_ms=sorted(ms)[math.ceil(0.95 * len(ms)) - 1],
        )
    return {"summary": summary, "samples": samples, "input_sha256": inputs}


def adapters(stream, cv2, compare, versions):
    def decode(frame, **hints):
        return [
            row["text"] for row in stream.decode_array(frame, **hints) if "text" in row
        ]

    qr = {
        "pyzxing": lambda a: decode(a, multi=False, possible_formats="QR_CODE"),
        "pyzxing_retry": lambda a: decode(
            a, multi=False, possible_formats="QR_CODE", auto_retry=True
        ),
    }
    multi: dict[str, Callable] = {"pyzxing": decode}
    if compare:
        import zxingcpp
        from pyzbar.pyzbar import ZBarSymbol
        from pyzbar.pyzbar import decode as zbar

        versions.update({pkg: version(pkg) for pkg in ("pyzbar", "zxing-cpp")})
        detector = cv2.QRCodeDetector()

        def opencv(frame):
            text, _, _ = detector.detectAndDecode(frame)
            return [text] if text else []

        def cpp(frame):
            code = zxingcpp.read_barcode(frame, formats=zxingcpp.BarcodeFormat.QRCode)
            return [code.text] if code else []

        qr.update(
            zxingcpp=cpp,
            opencv=opencv,
            pyzbar=lambda a: [
                x.data.decode() for x in zbar(a, symbols=[ZBarSymbol.QRCODE])
            ],
        )
        multi.update(
            zxingcpp=lambda a: [x.text for x in zxingcpp.read_barcodes(a)],
            pyzbar=lambda a: [x.data.decode() for x in zbar(a)],
        )
    return {
        "small_qr": qr,
        "contrast": qr,
        "qr_variants": qr,
        "linear": {
            **multi,
            "pyzxing_filtered": lambda a: decode(
                a, possible_formats="CODE_39,CODE_128"
            ),
        },
        "photo": multi,
        "negative": {**multi, "pyzxing_retry": lambda a: decode(a, auto_retry=True)},
        "field": multi,
        "other": {k: v for k, v in multi.items() if k != "pyzbar"},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jar-path", type=Path)
    parser.add_argument(
        "--output", required=True, type=Path, help="New report JSON file"
    )
    source = parser.add_mutually_exclusive_group()
    source.add_argument(
        "--contrast", action="store_true", help="Use 564 separate low-contrast frames"
    )
    source.add_argument(
        "--manifest", type=Path, help="Local UTF-8 labels in place of built-in cases"
    )
    parser.add_argument(
        "--compare",
        action="store_true",
        help="Also use zxing-cpp, pyzbar and OpenCV QR",
    )
    parser.add_argument("--repeats", type=int, default=3)
    args = parser.parse_args()
    if args.repeats < 1 or args.output.exists():
        parser.error("Use at least one repeat and an unused output filename")
    cv2 = None
    if not args.contrast or args.compare:
        try:
            cv2 = import_module("cv2")
        except ImportError:
            parser.error("The evaluation script needs OpenCV to load test frames")

    def read(path):
        assert cv2 is not None
        frame = cv2.imdecode(np.fromfile(path, dtype=np.uint8), cv2.IMREAD_GRAYSCALE)
        if frame is None:
            raise ValueError(f"Cannot read image: {path}")
        return frame

    if args.contrast:
        cases = contrast_cases()
    elif args.manifest:
        cases = field_cases(args.manifest, read)
    else:
        cases = corpus(read, cv2)
    versions = {
        "python": platform.python_version(),
        "system": platform.system(),
        "machine": platform.machine(),
        "pyzxing": Config.VERSION,
        "numpy": np.__version__,
        "opencv": cv2.__version__ if cv2 else None,
    }
    reader = BarCodeReader(jar_path=args.jar_path)
    with reader.session() as stream:
        try:
            decoders = adapters(stream, cv2, args.compare, versions)
        except ImportError as exc:
            parser.error(f"Optional comparator missing: {exc}")
        report = measure(cases, decoders, args.repeats)
    report.update(
        versions=versions,
        repeats=args.repeats,
        warmups_per_group=3,
        jar_sha256=sha256(reader.lib_path),
    )
    with args.output.open("x", encoding="utf-8") as output:
        json.dump(report, output, indent=2)
        output.write("\n")
    print(json.dumps(report["summary"], indent=2))


if __name__ == "__main__":
    main()
