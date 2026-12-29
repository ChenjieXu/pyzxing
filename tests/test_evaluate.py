"""Protect evaluation scores without requiring optional competing decoders."""

import json

import numpy as np
import pytest

from scripts.evaluate import field_cases, measure, score, small_qr


def test_scoring_is_order_independent_and_counts_missing_and_spurious_payloads():
    assert score(["a", "b"], ["b", "a"]) == (0, 0)
    assert score(["a", "a"], ["a"]) == (1, 0)
    assert score(["7"], ["07"]) == (1, 1)
    assert score([], ["a"]) == (0, 1)
    assert score([], []) == (0, 0)


def test_small_qr_inputs_keep_the_original_labels_and_dtype():
    cases = list(small_qr())
    assert len(cases) == 192
    assert cases[0][0:2] == ("small_qr", "1982")
    assert cases[5][3] == ["4598"]
    assert all(im.shape == (88, 88) and im.dtype == np.uint8 for _, _, im, _ in cases)


def test_field_cases_load_relative_paths_and_hide_filenames(tmp_path):
    manifest = tmp_path / "labels.json"
    manifest.write_text('[{"path":"serial.png","expected":["007","007"]}]')
    (result,) = field_cases(manifest, lambda path: path)
    assert result == ("field", "1", tmp_path / "serial.png", ["007", "007"])


@pytest.mark.parametrize(
    "data", [[], [{"expected": []}], [{"path": "1.png", "expected": [7]}]]
)
def test_reject_bad_labels_before_loading(tmp_path, data):
    manifest = tmp_path / "bad.json"
    manifest.write_text(json.dumps(data))
    with pytest.raises(ValueError):
        list(field_cases(manifest, lambda _: pytest.fail("unexpected read")))


def test_timings_include_misses_and_report_no_private_payloads():
    cases = [("field", "1", np.zeros((4, 4), np.uint8), ["private"])]
    report = measure(cases, {"field": {"test": lambda frame: []}}, 2)
    summary = report["summary"]["field"]["test"]
    assert (
        summary["images"],
        summary["exact"],
        summary["missed"],
        summary["extra"],
    ) == (1, 0, 1, 0)
    assert len(report["samples"][0]["ms"]) == 2
    assert "private" not in json.dumps(report)


def test_contrast_suite_uses_separate_sources():
    from scripts.evaluate import contrast_cases

    demo = {value for _, value, _, _ in list(small_qr())[::48]}
    count = 0
    for group, name, frame, labels in contrast_cases():
        assert group == "contrast" and labels[0] not in demo
        assert frame.shape == (176, 176)
        assert name.startswith(labels[0] + "/")
        count += 1
    assert count == 564
