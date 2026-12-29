"""Replay #34 and #38 offline. Issue #35 has no reporter-confirmed labels.

The gzip contains 192 consecutive 88x88 grayscale planes in ascending order
of the values in issue-38-zxing-comparison.json. They are the row-major
uint8 outputs of that report's resize operation, before PNG encoding.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from verify_release_evidence import (
    GRAY8_SHA256,
    REPLAY_HINTS,
    ROOT,
    gray_frames,
    load_json,
    read_python_constants,
    report_path,
    repository_path,
    require,
    sha256,
    verify_binding,
    verify_current,
    verify_historical,
)


def check_versions(jar, config):
    components = {
        "io.github.chenjiexu/pyzxing-runner": config["RUNNER_VERSION"],
        "com.google.zxing/core": config["DEFAULT_ZXING_VERSION"],
        "com.google.zxing/javase": config["DEFAULT_ZXING_VERSION"],
    }
    with ZipFile(jar) as archive:
        for component, version in components.items():
            data = archive.read(f"META-INF/maven/{component}/pom.properties")
            require(
                f"version={version}".encode() in data.splitlines(),
                f"JAR does not contain {component} {version}",
            )


def replay_charset(stream, fixture):
    data = repository_path(fixture["path"]).read_bytes()
    opts = {"multi": False, "possible_formats": "QR_CODE"}
    (default,) = stream.decode_bytes(data, **opts)
    (explicit,) = stream.decode_bytes(data, character_set="GB18030", **opts)
    (segment,) = default["byte_segments"]
    require(explicit["byte_segments"] == [segment], "#34 hint changed BYTE segments")
    require(
        explicit["metadata"].get("character_set") == "GB18030",
        "#34 missing hint metadata",
    )
    return {
        "default_text": default["text"],
        "explicit_text": explicit["text"],
        "byte_segment_hex": segment.hex(),
    }


def replay_qr(stream, values):
    pixels = np.frombuffer(gray_frames(), dtype=np.uint8).reshape(len(values), 88, 88)
    modes = {}
    recovered = []
    for name, hints in REPLAY_HINTS.items():
        misses = []
        for value, image in zip(values, pixels):
            (record,) = stream.decode_array(image, **hints)
            if "text" not in record:
                misses.append(value)
                continue
            require(
                record["format"] == b"QR_CODE" and record["text"] == str(value),
                f"#38 {name} decoded {value} incorrectly",
            )
            if record["metadata"].get("pure_qr_retry"):
                require(
                    name == "auto_retry", f"#38 {name} triggered an unexpected retry"
                )
                recovered.append(value)
        count = len(values) - len(misses)
        modes[name] = {"success_count": count, "remaining_failures": misses}
        print(f"#38 {name}: {count}/{len(values)}")
    return {
        "count": len(values),
        "gray8_sha256": GRAY8_SHA256,
        "modes": modes,
        "recovered_by_retry": recovered,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jar", required=True, type=Path)
    parser.add_argument(
        "--write", action="store_true", help="record verified candidate results"
    )
    args = parser.parse_args()

    sys.path.insert(0, str(ROOT))
    from pyzxing import BarCodeReader

    config = read_python_constants(ROOT / "pyzxing/config.py", "Config")
    old34, old38 = verify_historical()
    check_versions(args.jar, config)
    path = report_path(config)
    digest = sha256(args.jar)
    if args.write:
        verify_binding(digest, config["JAR_SHA256"], True, None)
    with BarCodeReader(jar_path=args.jar).session() as stream:
        report = {
            "schema_version": 1,
            "runner": {
                "runner_version": config["RUNNER_VERSION"],
                "zxing_version": config["DEFAULT_ZXING_VERSION"],
                "artifact": config["JAR_FILENAME"],
                "artifact_sha256": digest,
            },
            "issue_34": replay_charset(stream, old34["fixture"]),
            "issue_35": {"status": "needs_reproducer", "replayed": False},
            "issue_38": replay_qr(stream, old38["corpus"]["values"]),
        }
    verify_current(report, config, old34, old38)
    if args.write:
        path.write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    else:
        expected = load_json(path)
        verify_current(expected, config, old34, old38)
        # Local JDKs can produce different bytes. The release gate independently
        # validates the exact artifact using verify_release_evidence.py --jar.
        for key in ("issue_34", "issue_38"):
            require(
                report[key] == expected[key], f"{key} replay differs from {path.name}"
            )
    print(f"{path.name} replay passed with JAR sha256={digest}")


if __name__ == "__main__":
    main()
