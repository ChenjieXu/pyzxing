"""Ensure the current candidate is never confused with the historical artifact."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def evidence(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    import verify_release_evidence

    return verify_release_evidence


def test_historical_evidence_is_independent(evidence):
    old34, old38 = evidence.verify_historical()
    assert old34["decoder"]["runner_version"] == "1.2.2"
    assert (
        old38["decoders"]["zxing_3_5_4"]["modes"]["wrapper_defaults"]["success_count"]
        == 23
    )


def test_candidate_and_release_hash_gates(evidence, tmp_path):
    jar = tmp_path / "runner.jar"
    jar.write_bytes(b"candidate")
    digest = evidence.sha256(jar)
    unset = "0" * 64
    evidence.verify_binding(digest, unset, True, jar)
    evidence.verify_binding(digest, digest, False, jar)
    with pytest.raises(ValueError, match="placeholder"):
        evidence.verify_binding(digest, unset, False, jar)
    with pytest.raises(ValueError, match="Config"):
        evidence.verify_binding(digest, "1" * 64, True, jar)
    jar.write_bytes(b"wrong runner")
    with pytest.raises(ValueError, match="supplied JAR"):
        evidence.verify_binding(digest, unset, True, jar)


@pytest.mark.parametrize(
    "change",
    [
        "wrong_version",
        "false_fix",
        "wrong_total",
        "wrong_retries",
        "legacy_hash",
        "fractional_type",
    ],
)
def test_invalid_candidate_report_is_rejected(evidence, change):
    config = evidence.read_python_constants(ROOT / "pyzxing/config.py", "Config")
    report = json.loads(evidence.report_path(config).read_text(encoding="utf-8"))
    if change == "wrong_version":
        report["runner"]["zxing_version"] = "3.5.4"
    elif change == "legacy_hash":
        report["runner"]["artifact_sha256"] = evidence.HISTORICAL["JAR_SHA256"]
    elif change == "fractional_type":
        mode = report["issue_38"]["modes"]["default"]
        mode["success_count"] = float(mode["success_count"])
    elif change == "false_fix":
        report["issue_35"]["status"] = "resolved"
    elif change == "wrong_total":
        report["issue_38"]["modes"]["pure_barcode"]["success_count"] = 191
    else:
        report["issue_38"]["recovered_by_retry"] = []
    with pytest.raises(ValueError):
        evidence.verify_current(report, config, *evidence.verify_historical())


def test_replay_all_issue_38_cases(test_runner_jar, tmp_path):
    jar = (
        Path(os.getenv("PYZXING_SESSION_JAR", str(test_runner_jar)))
        .expanduser()
        .resolve()
    )
    subprocess.run(
        [sys.executable, str(ROOT / "scripts/replay_regressions.py"), "--jar", jar],
        cwd=tmp_path,
        check=True,
        timeout=60,
    )
