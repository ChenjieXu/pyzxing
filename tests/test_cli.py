"""Exercise the installable CLI with real Runner output and a clean stdout."""

import io
import json
import shutil
import subprocess
import sys

import pytest

from pyzxing.__main__ import main


def cli(*args):
    return subprocess.run(
        [sys.executable, "-m", "pyzxing", *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=30,
        check=False,
    )


def test_doctor_inspects_jar_without_decoding(session_jar):
    run = cli("doctor", "--jar-path", session_jar, "--json")
    assert run.returncode == 0, run.stderr
    result = json.loads(run.stdout)
    assert result["ready"] and result["session"]
    assert result["zxing"] == "3.6.0"
    assert result["runner"] == "1.3.0"
    assert result["source"] == "explicit"
    assert str(session_jar.parent) not in run.stdout


def test_doctor_handles_invalid_jar(tmp_path, capsys):
    jar = tmp_path / "bad.jar"
    jar.write_bytes(b"not a zip")
    assert main(["doctor", "--jar-path", str(jar), "--json"]) == 1
    assert not json.loads(capsys.readouterr().out)["ready"]


@pytest.mark.parametrize("session", [[], ["--session"]])
def test_json_output_includes_retry_metadata(session_jar, session):
    run = cli(
        "decode",
        "tests/resources/issue-38/4598.png",
        "--format",
        "QR_CODE",
        "--auto-retry",
        "--json",
        "--jar-path",
        session_jar,
        *session,
    )
    assert run.returncode == 0, run.stderr
    (record,) = json.loads(run.stdout)
    assert record["text"] == "4598"
    assert record["metadata"]["pure_qr_retry"]
    assert record["status"] == "ok"
    assert record["raw_bytes_base64"]


@pytest.mark.parametrize("flags", [[], ["--session", "--json"]])
def test_cli_redirected_unicode_output(session_jar, monkeypatch, flags):
    # Simulate Python's legacy Windows code page when stdout goes to a pipe.
    monkeypatch.setenv("PYTHONIOENCODING", "cp1252")
    run = cli(
        "decode",
        "java-runner/src/test/resources/fixtures/gb18030/gb18030-byte-no-eci.png",
        "--character-set",
        "GB18030",
        "--jar-path",
        session_jar,
        *flags,
    )
    assert run.returncode == 0, run.stderr
    assert not run.stderr
    if "--json" in flags:
        assert json.loads(run.stdout)[0]["parsed_text"] == "生产许可证号：测试-123"
    else:
        assert run.stdout == "生产许可证号：测试-123\n"


def test_cli_supports_text_only_stdout(session_jar, monkeypatch):
    stream = io.StringIO()
    monkeypatch.setattr(sys, "stdout", stream)
    assert main(["decode", "src/resources/code39.png", "--jar-path", str(session_jar)]) == 0
    assert stream.getvalue() == "TEST-SHEET\n"


def test_cli_text_and_no_match(session_jar, capsys):
    jar = ["--jar-path", str(session_jar)]
    assert main(["decode", "src/resources/code39.png", *jar]) == 0
    assert capsys.readouterr().out.strip() == "TEST-SHEET"
    assert main(["decode", "src/resources/ou.jpg", *jar, "--json"]) == 3
    assert json.loads(capsys.readouterr().out)[0]["status"] == "not_found"


def test_cli_missing_input_never_emits_a_traceback():
    result = cli("decode", "does-not-exist.png", "--json")
    assert result.returncode == 1
    assert not result.stdout
    assert "No files found" in result.stderr
    assert "Traceback" not in result.stderr


def test_doctor_reports_both_missing_prerequisites(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(shutil, "which", lambda name: None)
    assert main(["doctor", "--jar-path", str(tmp_path / "absent.jar")]) == 1
    report = capsys.readouterr()
    assert "ready: False" in report.out
    assert "Java 17" in report.err and "Runner not found" in report.err
    assert str(tmp_path) not in report.out + report.err


def test_cli_mixed_batch_is_ordered_and_successful(tmp_path, session_jar, capsys):
    shutil.copyfile("src/resources/ou.jpg", tmp_path / "a.jpg")
    shutil.copyfile("src/resources/code39.png", tmp_path / "b.png")
    args = ["decode", str(tmp_path / "*"), "--json", "--session", "--jar-path", str(session_jar)]
    assert main(args) == 0
    output = capsys.readouterr()
    assert not output.err
    miss, hit = json.loads(output.out)
    assert miss["status"] == "not_found" and miss["filename"].endswith("/a.jpg")
    assert hit["status"] == "ok" and hit["text"] == "TEST-SHEET"


def test_cli_separates_syntax_and_runtime_errors(capsys):
    with pytest.raises(SystemExit) as exc:
        main(["decode", "unused", "--pure-barcode", "--auto-retry"])
    assert exc.value.code == 2
    assert not capsys.readouterr().out
    assert main(["decode", "missing-file.png", "--json"]) == 1
    output = capsys.readouterr()
    assert not output.out and "No files found" in output.err


def test_doctor_explains_a_cold_release_cache(tmp_path, monkeypatch, capsys):
    from pyzxing.config import Config

    monkeypatch.setattr(Config, "JAR_SHA256", "a" * 64)
    monkeypatch.setattr("pyzxing.reader.build_jar_dir", str(tmp_path))
    monkeypatch.setattr("pyzxing.reader.sys.prefix", str(tmp_path))
    monkeypatch.setattr(Config, "get_cache_dir", lambda: str(tmp_path))
    assert main(["doctor", "--json"]) == 1
    report = json.loads(capsys.readouterr().out)
    assert report["source"] == "cache"
    assert "first decode" in report["problems"][-1]
    assert not list(tmp_path.iterdir())


def test_doctor_can_require_an_exact_release_jar(session_jar, tmp_path, monkeypatch, capsys):
    from pyzxing.config import Config
    from pyzxing.utils import sha256

    jar = tmp_path / "runner.jar"
    shutil.copyfile(session_jar, jar)
    monkeypatch.setattr(Config, "JAR_SHA256", sha256(jar))
    args = ["doctor", "--json", "--jar-path", str(jar)]
    assert main(args + ["--require-release"]) == 0
    assert json.loads(capsys.readouterr().out)["ready"]

    # A repack can still contain all the expected classes and version metadata.
    with jar.open("ab") as stream:
        stream.write(b"repacked")
    assert main(args) == 0
    assert json.loads(capsys.readouterr().out)["ready"]
    assert main(args + ["--require-release"]) == 1
    output = capsys.readouterr()
    report = json.loads(output.out)
    assert not report["ready"] and "checksum" in report["problems"][0]
    assert str(tmp_path) not in output.out + output.err

    monkeypatch.setattr(Config, "JAR_SHA256", "0" * 64)
    assert main(args + ["--require-release"]) == 1
    assert "published" in json.loads(capsys.readouterr().out)["problems"][0]
