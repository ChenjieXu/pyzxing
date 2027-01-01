"""Diagnosis must work on a disconnected machine without echoing the input."""

import json
from pathlib import Path

import pytest

from pyzxing import BarCodeReader
from pyzxing.__main__ import main
from pyzxing.config import Config


def diagnose(image, jar, *options):
    return main(["diagnose", str(image), "--jar-path", str(jar), *options])


def test_gs1_shape_without_payload_or_filename(session_jar, tmp_path, capsys):
    # Synthetic GS1 Data Matrix generated with zxing-cpp 3.2.3, gs1=True,
    # scale=5, input (01)09501101530003(10)ABC123(21)123456.
    image = tmp_path / "private[1].png"
    image.write_bytes(Path("tests/resources/data-matrix/gs1.png").read_bytes())
    assert diagnose(image, session_jar, "--format", "DATA_MATRIX", "--json") == 0
    out, err = capsys.readouterr()
    assert not err
    for secret in (
        "private",
        str(tmp_path),
        "095011",
        "ABC123",
        "123456",
        "raw",
        "points",
    ):
        assert secret not in out
    report = json.loads(out)
    assert [row["profile"] for row in report] == [
        "default",
        "filtered",
        "single",
        "pure",
    ]
    first = report[0]
    assert first["formats"] == {"DATA_MATRIX": 1}
    assert first["identifiers"] == {"]d2": 1}
    assert first["leading_gs"] == first["internal_gs"] == 1
    assert all(row["same_as_default"] for row in report)


def test_clean_qr_recovers_only_under_pure_hint(session_jar, capsys):
    assert diagnose("tests/resources/issue-38/4598.png", session_jar, "--json") == 0
    out, err = capsys.readouterr()
    assert not err and "4598" not in out
    default, single, pure = json.loads(out)
    assert not default["formats"] and not single["formats"]
    assert pure["formats"] == {"QR_CODE": 1}
    assert not pure["same_as_default"]


def test_no_read_and_multi_symbol_do_not_disclose_text(session_jar, capsys):
    assert diagnose("src/resources/ou.jpg", session_jar) == 3
    out, err = capsys.readouterr()
    assert not err and "default" in out and "pure" in out and "ou.jpg" not in out
    assert diagnose("src/resources/multibarcodes.jpg", session_jar, "--json") == 0
    default, single, _ = json.loads(capsys.readouterr().out)
    assert sum(default["formats"].values()) == 7
    assert not single["same_as_default"]


@pytest.mark.parametrize("image", ["sensitive.jpg", "*.jpg"])
def test_rejects_corrupt_image_or_glob_without_leaking_paths(
    image, tmp_path, capsys, session_jar
):
    (tmp_path / "sensitive.jpg").write_bytes(b"invalid")
    assert diagnose(tmp_path / image, session_jar, "--json") == 1
    out, err = capsys.readouterr()
    assert not out and err and str(tmp_path) not in err and "sensitive" not in err


@pytest.mark.parametrize("cached", [False, True])
def test_never_fetches_or_executes_unverified_cache(
    monkeypatch, tmp_path, capsys, cached
):
    if cached:
        (tmp_path / Config.JAR_FILENAME).write_bytes(b"wrong")
    monkeypatch.setattr(
        BarCodeReader,
        "_runner_candidate",
        lambda self: ("cache", str(tmp_path / Config.JAR_FILENAME)),
    )
    monkeypatch.setattr(
        "pyzxing.reader.get_file", lambda *a, **kw: pytest.fail("download")
    )
    monkeypatch.setattr("subprocess.Popen", lambda *a, **kw: pytest.fail("launch"))
    assert main(["diagnose", "src/resources/code39.png", "--json"]) == 1
    out, err = capsys.readouterr()
    assert not out and "doctor" in err and str(tmp_path) not in err


def test_mismatched_filter_does_not_hide_unfiltered_read(session_jar, capsys):
    assert (
        diagnose(
            "src/resources/code39.png", session_jar, "--format", "QR_CODE", "--json"
        )
        == 0
    )
    out, err = capsys.readouterr()
    assert not err and "TEST-SHEET" not in out
    first, *restricted = json.loads(out)
    assert first["formats"] == {"CODE_39": 1}
    assert all(not row["formats"] and not row["same_as_default"] for row in restricted)


def test_invalid_format_leaves_no_partial_report(session_jar, capsys):
    assert (
        diagnose(
            "src/resources/code39.png", session_jar, "--format", "SECRET", "--json"
        )
        == 1
    )
    out, err = capsys.readouterr()
    assert not out and "--format" in err and "SECRET" not in err


def test_report_compares_multisets_and_limits_metadata():
    from pyzxing.__main__ import _compare

    row = {
        "text": "a",
        "format": b"QR_CODE",
        "metadata": {"symbology_identifier": "PRIVATE"},
    }
    other = dict(row, text="b")
    results = iter(
        [[row, row, other], [other, row, row], [row, other], [other, other, row]]
    )

    class Stream:
        def decode_bytes(self, data, **hints):
            return next(results)

    report = _compare(Stream(), b"image", "QR_CODE")
    assert [item["same_as_default"] for item in report] == [True, True, False, False]
    assert all(item["identifiers"] == {} for item in report)
