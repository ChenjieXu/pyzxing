"""Command-line decoding and offline environment diagnostics."""

from __future__ import annotations

import argparse
import base64
import json
import platform
import re
import shutil
import subprocess
import sys
from collections import Counter
from contextlib import nullcontext
from pathlib import Path
from zipfile import BadZipFile, ZipFile

from . import BarCodeReader, PyZXingError
from .config import Config
from .platform_utils import PlatformUtils
from .utils import sha256

_PACKAGE = "io/github/chenjiexu/pyzxing/"


def _java_version(java):
    version = subprocess.run(
        [java, "-version"], capture_output=True, timeout=5, check=False
    )
    output = PlatformUtils.decode_output(version.stderr + version.stdout)
    match = re.search(r'version "(?:1\.)?(\d+)', output)
    return int(match[1]) if not version.returncode and match else None


def _version(jar, artifact):
    with jar.open(f"META-INF/maven/{artifact}/pom.properties") as fp:
        for line in fp.read(4096).decode("ascii").splitlines():
            if line.startswith("version="):
                return line.partition("=")[2]
    raise ValueError("Missing version")


def _doctor(path, *, require_release=False):
    """Check local files only. Never launch a JAR or print user-specific paths."""
    java = shutil.which(PlatformUtils.get_java_command())
    reader = BarCodeReader(jar_path=path, java_command=java or "java")
    source, jar = reader._runner_candidate()
    report = {
        "pyzxing": Config.VERSION,
        "python": platform.python_version(),
        "os": platform.system(),
        "java": None,
        "source": source,
        "runner": None,
        "zxing": None,
        "session": False,
    }
    problems = []
    if java:
        try:
            report["java"] = _java_version(java)
        except (OSError, subprocess.TimeoutExpired):
            pass
    if not report["java"] or report["java"] < 17:
        problems.append("Install Java 17 or newer and check PATH.")
    try:
        if require_release and Config.JAR_SHA256 == "0" * 64:
            problems.append("This development build has no published Runner checksum.")
        elif (
            require_release or source in ("cache", "installed")
        ) and sha256(jar) != Config.JAR_SHA256:
            problems.append(
                f"Runner checksum mismatch. Use {Config.JAR_FILENAME} from the "
                f"v{Config.RUNNER_VERSION} release."
            )
        else:
            with ZipFile(jar) as archive:
                archive.getinfo(_PACKAGE + "PyzxingRunner.class")
                archive.getinfo("com/google/zxing/MultiFormatReader.class")
                archive.getinfo(
                    "com/google/zxing/client/j2se/BufferedImageLuminanceSource.class"
                )
                archive.getinfo("com/fasterxml/jackson/databind/ObjectMapper.class")
                report["runner"] = _version(
                    archive, "io.github.chenjiexu/pyzxing-runner"
                )
                report["zxing"] = _version(archive, "com.google.zxing/core")
                report["session"] = (
                    _PACKAGE + "RunnerSession.class" in archive.namelist()
                )
    except FileNotFoundError:
        if source == "cache" and Config.JAR_SHA256 != "0" * 64:
            problems.append(
                "Runner not cached. The first decode downloads and verifies the "
                "matching JAR. For offline use, pass --jar-path."
            )
        else:
            problems.append(
                "Runner not found. Build with ./mvnw -f java-runner/pom.xml clean verify or use --jar-path."
            )
    except (OSError, ValueError, KeyError, BadZipFile, RuntimeError):
        problems.append("Invalid or unreadable Runner. Check --jar-path.")
    return dict(report, ready=not problems, problems=problems)


def _json_record(record):
    data = {"filename": record["filename"].decode(), "status": "not_found"}
    if "text" not in record:
        return data
    data.update(
        status="ok", format=record["format"].decode(), type=record["type"].decode()
    )
    for field in (
        "text",
        "parsed_text",
        "points",
        "orientation",
        "orientation_source",
        "metadata",
        "num_bits",
    ):
        data[field] = record[field]
    raw = record["raw_bytes"]
    data["raw_bytes_base64"] = None if raw is None else base64.b64encode(raw).decode()
    data["byte_segments_base64"] = [
        base64.b64encode(b).decode() for b in record["byte_segments"]
    ]
    return data


def _compare(stream, data, formats):
    """Compare decoded text and symbology, never return identifying fields."""
    hints = {"possible_formats": formats}
    profiles = {"default": {}}
    if formats is not None:
        profiles["filtered"] = hints
    profiles["single"] = dict(hints, multi=False)
    profiles["pure"] = dict(hints, multi=False, pure_barcode=True)
    report = []
    baseline = None
    for profile, options in profiles.items():
        rows = [r for r in stream.decode_bytes(data, **options) if "text" in r]
        found = Counter((r["format"], r["text"]) for r in rows)
        if baseline is None:
            baseline = found
        identifiers = (r["metadata"].get("symbology_identifier", "") for r in rows)
        report.append(
            {
                "profile": profile,
                "formats": Counter(r["format"].decode() for r in rows),
                "identifiers": Counter(
                    i for i in identifiers if re.fullmatch(r"\][A-Za-z][0-9A-Za-z]", i)
                ),
                "leading_gs": sum(r["text"].startswith("\x1d") for r in rows),
                "internal_gs": sum("\x1d" in r["text"][1:] for r in rows),
                "same_as_default": found == baseline,
            }
        )
    return report


def _diagnose(args):
    # Use one bounded snapshot even if the file changes during the comparison.
    # Never echo exception details: OS and Runner errors can include user input.
    problem = "Supply one non-empty local image up to 50 MiB."
    try:
        path = Path(args.image).expanduser()
        if not path.is_file():
            raise ValueError
        with path.open("rb") as source:
            data = source.read(Config.MAX_FILE_SIZE + 1)
        if not data or len(data) > Config.MAX_FILE_SIZE:
            raise ValueError
        problem = (
            "Check Java and the local Runner with pyzxing doctor or pass --jar-path."
        )
        reader = BarCodeReader(jar_path=args.jar_path)
        reader._ensure_jar(allow_download=False)
        with reader.session() as stream:
            problem = "Check the image and --format. The comparison did not finish."
            report = _compare(stream, data, args.format)
    except (OSError, ValueError, RuntimeError):
        print(f"pyzxing: {problem}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(report))
    else:
        for row in report:
            counts = ", ".join(f"{name} x{n}" for name, n in row["formats"].items())
            print(f"{row['profile']}: {counts or 'no read'}")
            if counts:
                ids = ", ".join(row["identifiers"]) or "unknown"
                print(
                    f"  identifiers: {ids}, leading GS: {row['leading_gs']}, "
                    f"internal GS: {row['internal_gs']}"
                )
            if not row["same_as_default"]:
                print("  Output differs from default. Check against a known label.")
    return 0 if any(row["formats"] for row in report) else 3


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="pyzxing", description="Decode barcodes with ZXing."
    )
    parser.add_argument(
        "--version", action="version", version=f"pyzxing {Config.VERSION}"
    )
    commands = parser.add_subparsers(dest="command", required=True)
    doctor = commands.add_parser(
        "doctor", help="Inspect Java and local Runner files offline"
    )
    doctor.add_argument(
        "--require-release",
        action="store_true",
        help="Require the published Runner SHA-256 even for explicit and local builds",
    )
    decode = commands.add_parser("decode", help="Read one image or a quoted glob")
    diagnose = commands.add_parser(
        "diagnose", help="Compare read settings offline without printing decoded text"
    )
    diagnose.add_argument("image", help="One local image, no globs")
    for command in (doctor, decode, diagnose):
        command.add_argument("--jar-path", help="Path to a pyzxing Runner JAR")
        command.add_argument(
            "--json", action="store_true", help="Print machine-readable JSON"
        )
    decode.add_argument("image", help="File path or quoted glob")
    for command in (decode, diagnose):
        command.add_argument(
            "--format", help="Comma-separated formats, e.g. QR_CODE,CODE_128"
        )
    decode.add_argument(
        "--single", action="store_true", help="At most one code per file"
    )
    decode.add_argument(
        "--session", action="store_true", help="Use a single JVM for all files"
    )
    decode.add_argument(
        "--character-set", help="Charset for codes without an explicit encoding"
    )
    decode.add_argument(
        "--no-try-harder", action="store_true", help="Disable extra search effort"
    )
    mode = decode.add_mutually_exclusive_group()
    mode.add_argument(
        "--pure-barcode", action="store_true", help="Assume a clean isolated barcode"
    )
    mode.add_argument(
        "--auto-retry", action="store_true", help="Retry a miss as one pure QR code"
    )
    args = parser.parse_args(argv)
    if args.command == "diagnose":
        return _diagnose(args)
    if args.command == "doctor":
        report = _doctor(args.jar_path, require_release=args.require_release)
        if args.json:
            print(json.dumps(report))
        else:
            for key, value in report.items():
                if key != "problems":
                    print(f"{key}: {value}")
            for problem in report["problems"]:
                print(problem, file=sys.stderr)
        return 0 if report["ready"] else 1

    try:
        reader = BarCodeReader(jar_path=args.jar_path)
        with reader.session() if args.session else nullcontext(reader) as stream:
            rows = stream.decode(
                args.image,
                multi=not args.single,
                possible_formats=args.format,
                character_set=args.character_set,
                try_harder=not args.no_try_harder,
                pure_barcode=args.pure_barcode,
                auto_retry=args.auto_retry,
            )
    except (PyZXingError, OSError, ValueError) as exc:
        print(f"pyzxing: {exc}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps([_json_record(row) for row in rows]))
    else:
        # Redirected stdout on Windows may use a legacy code page. The reader
        # already has UTF-8 bytes. Text-only streams such as StringIO accept str.
        output = getattr(sys.stdout, "buffer", None)
        for row in rows:
            if "parsed_text" not in row:
                continue
            if output is None:
                print(row["parsed_text"])
            else:
                output.write(row["parsed"] + b"\n")
    return 0 if any("text" in row for row in rows) else 3


if __name__ == "__main__":
    sys.exit(main())
