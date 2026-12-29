"""Opt-in recovery for clean, tightly sampled QR symbols."""

from pathlib import Path

import pytest

from pyzxing import DecodeError

MISS = Path("tests/resources/issue-38/4598.png")


def test_retry_preserves_default_and_marks_only_recovered_codes(session_reader):
    assert session_reader.decode(MISS) == [
        {"filename": MISS.resolve().as_uri().encode()}
    ]
    result = session_reader.decode(MISS, auto_retry=True)[0]
    assert result["text"] == "4598"
    assert result["format"] == b"QR_CODE"
    assert result["metadata"]["pure_qr_retry"] is True
    with session_reader.session() as stream:
        assert stream.decode(MISS, auto_retry=True)[0] == result
        assert (
            stream.decode_bytes(
                MISS.read_bytes(),
                auto_retry=True,
                multi=False,
                possible_formats=["qr_code"],
            )[0]["text"]
            == "4598"
        )
        assert (
            "pure_qr_retry" not in stream.decode(MISS, pure_barcode=True)[0]["metadata"]
        )
        assert "text" not in stream.decode(MISS)[0]


def test_retry_keeps_first_pass_results_and_errors(session_reader, corrupted_file):
    with session_reader.session() as stream:
        for image in ("multibarcodes.jpg", "ou.jpg", "code128.png", "qrcode.png"):
            path = Path("src/resources") / image
            assert stream.decode(path, auto_retry=True) == stream.decode(path)
        with pytest.raises(DecodeError) as error:
            stream.decode(corrupted_file, auto_retry=True)
        assert error.value.code == "INVALID_IMAGE"


@pytest.mark.parametrize(
    "kwargs,error",
    [
        ({"auto_retry": 1}, TypeError),
        ({"auto_retry": True, "pure_barcode": True}, ValueError),
        ({"auto_retry": True, "possible_formats": "DATA_MATRIX"}, ValueError),
    ],
)
def test_conflicting_hints_fail_before_launch(session_reader, kwargs, error):
    with pytest.raises(error, match="auto_retry"):
        session_reader.decode(MISS, **kwargs)


def test_retry_recovers_a_low_contrast_symbol_and_rejects_flat_images(session_reader):
    import numpy as np

    from scripts.evaluate import small_qr

    _, _, pixels, expected = next(small_qr())
    gray = 105 + np.repeat(np.repeat(pixels, 3, axis=0), 3, axis=1) // 6
    with session_reader.session() as stream:
        assert "text" not in stream.decode_array(gray)[0]
        (row,) = stream.decode_array(gray, auto_retry=True)
        assert row.get("text") == expected[0]
        assert row["metadata"]["pure_qr_retry"]
        for level in (0, 128, 255):
            blank = np.full_like(gray, level)
            assert "text" not in stream.decode_array(blank, auto_retry=True)[0]
