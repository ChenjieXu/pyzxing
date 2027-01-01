"""Regression tests for the optional single-JVM decoder."""

import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pytest

from pyzxing import BarCodeReader, DecodeError, DecodeTimeoutError, FileTooLargeError
from pyzxing.config import Config


@pytest.fixture(scope="module")
def qr():
    return Path("src/resources/qrcode.png")


def test_file_glob_and_bytes_parity(session_reader, barcode_reader, qr, tmp_path):
    for name in ("中文 #100%.png", "other.png"):
        (tmp_path / name).write_bytes(qr.read_bytes())
    pattern = tmp_path / "*.png"
    expected = barcode_reader.decode(pattern)
    multi = Path("src/resources/multibarcodes.jpg")
    with session_reader.session() as stream:
        assert stream.decode(pattern) == expected
        for path in (qr, multi, Path("src/resources/ou.jpg")):
            records = barcode_reader.decode(path)
            for record in records:
                record["filename"] = b"memory:///image"
            assert stream.decode_bytes(path.read_bytes()) == records
    with pytest.raises(DecodeError, match="closed"):
        stream.decode(qr)


def test_error_and_hints_do_not_poison_session(session_reader, qr):
    with session_reader.session() as stream:
        with pytest.raises(DecodeError) as error:
            stream.decode_bytes(b"invalid image")
        assert error.value.code == "INVALID_IMAGE"
        with pytest.raises(DecodeError) as error:
            stream.decode(qr, possible_formats="INVALID")
        assert error.value.code == "INVALID_FORMAT"
        assert "text" not in stream.decode(qr, possible_formats="CODE_128")[0]
        assert stream.decode(qr, multi=False, possible_formats=["QR_CODE"])[0]["text"]


def test_frame_without_opencv_or_temp_files(session_reader, tmp_path, monkeypatch):
    monkeypatch.setitem(sys.modules, "cv2", None)
    monkeypatch.setattr(Config, "TEMP_DIR", str(tmp_path))
    gray = np.full((120, 192), 255, dtype=np.uint8)
    with session_reader.session() as stream:
        for frame in (gray, gray[:, ::2], np.repeat(gray[:, :, None], 3, axis=2)):
            assert stream.decode_array(frame) == [{"filename": b"memory:///image"}]
    assert not list(tmp_path.iterdir())


def test_malformed_inputs_never_reach_runner(session_reader, monkeypatch):
    with session_reader.session() as stream:
        with pytest.raises(ValueError):
            stream.decode_bytes(b"")
        with pytest.raises(TypeError):
            stream.decode_bytes("not bytes")
        with pytest.raises(TypeError):
            stream.decode_array(np.zeros((2, 2), dtype=np.float32))
        for shape in ((0, 1), (2,), (2, 2, 4)):
            with pytest.raises(ValueError):
                stream.decode_array(np.zeros(shape, dtype=np.uint8))
        with pytest.raises(TypeError):
            stream.decode_bytes(b"x", multi=1)
        with pytest.raises(ValueError):
            stream.decode_bytes(b"x", character_set="x" * 65536)
        monkeypatch.setattr(Config, "MAX_FILE_SIZE", 3)
        with pytest.raises(FileTooLargeError):
            stream.decode_bytes(b"1234")
        with pytest.raises(FileTooLargeError):
            stream.decode_array(np.zeros((2, 2), dtype=np.uint8))


def test_concurrent_calls_share_one_jvm(session_reader, monkeypatch, qr):
    started = []
    popen = subprocess.Popen

    def observe(*args, **kwargs):
        process = popen(*args, **kwargs)
        started.append(process)
        return process

    monkeypatch.setattr(subprocess, "Popen", observe)
    files = [qr, Path("src/resources/code128.png")] * 5
    with session_reader.session() as stream, ThreadPoolExecutor(4) as pool:
        results = list(pool.map(stream.decode, files))
        assert [rows[0]["filename"] for rows in results] == [
            path.resolve().as_uri().encode() for path in files
        ]
        assert len(started) == 1
        assert started[0].poll() is None
    assert started[0].poll() == 0


@pytest.fixture
def fake_java(monkeypatch, tmp_path):
    jar = tmp_path / "stub.jar"
    jar.touch()
    popen = subprocess.Popen
    processes = []

    def launch(script, timeout=3):
        def start(command, **kwargs):
            assert command[-1] == "--session"
            process = popen([sys.executable, "-u", "-c", script], **kwargs)
            processes.append(process)
            return process

        monkeypatch.setattr(subprocess, "Popen", start)
        return BarCodeReader(jar_path=jar, java_command="java", timeout=timeout)

    yield launch
    assert processes and all(process.poll() is not None for process in processes)


def test_legacy_jar_reports_actionable_error(fake_java):
    reader = fake_java('print("old CLI")')
    with pytest.raises(DecodeError, match="--session"), reader.session():
        pytest.fail("unexpected handshake")


# This is a binary protocol. Text-mode print adds a CR on Windows.
_READY_SCRIPT = r'import sys; sys.stdout.buffer.write(b"PYZXING/1\n"); '


@pytest.mark.parametrize("handshake", [False, True])
def test_timeout_covers_startup_and_blocked_write(fake_java, handshake):
    script = _READY_SCRIPT if handshake else ""
    start = time.monotonic()
    reader = fake_java(script + "import time; time.sleep(15)", timeout=0.5)
    with pytest.raises(DecodeTimeoutError) as exc, reader.session() as stream:
        stream.decode_bytes(b"x" * (4 * 1024 * 1024))
    phase = "request" if handshake else "startup"
    assert phase in str(exc.value) and "new session" in str(exc.value)
    assert time.monotonic() - start < 5


@pytest.mark.parametrize(
    "frame", [b"", b"cut", b"\x00" * 4 + b"\xff" * 4, b"\x00" * 7 + b"\x04{}"]
)
def test_bad_frame_closes_session(fake_java, frame):
    script = (
        _READY_SCRIPT + f"sys.stdin.buffer.read(4); sys.stdout.buffer.write({frame!r})"
    )
    with fake_java(script).session() as stream:
        with pytest.raises(DecodeError):
            stream.decode_bytes(b"x")
        with pytest.raises(DecodeError, match="closed"):
            stream.decode_bytes(b"x")


def test_binary_segments_and_charset_are_per_request(session_reader):
    image = Path(
        "java-runner/src/test/resources/fixtures/gb18030/gb18030-byte-no-eci.png"
    )
    data = image.read_bytes()
    with session_reader.session() as stream:
        first = stream.decode_bytes(
            bytearray(data),
            character_set="GB18030",
            multi=False,
            possible_formats="QR_CODE",
        )[0]
        second = stream.decode_bytes(memoryview(data), multi=False)[0]
    assert first["text"] == "生产许可证号：测试-123"
    assert second["text"] != first["text"]
    assert (
        first["byte_segments"]
        == second["byte_segments"]
        == [first["text"].encode("gb18030")]
    )
    assert "character_set" not in second["metadata"]


def test_can_open_a_fresh_session_after_user_error(session_reader, qr):
    expected = None
    with pytest.raises(
        RuntimeError, match="application error"
    ), session_reader.session() as first:
        expected = first.decode(qr)
        raise RuntimeError("application error")
    with session_reader.session() as second:
        assert second.decode(qr) == expected
    with pytest.raises(DecodeError, match="closed"):
        first.decode(qr)


def test_decode_from_exception_handler(session_reader, qr):
    # A caller can initiate decoding from an except block.
    try:
        raise ValueError("retry")
    except ValueError:
        with session_reader.session() as stream:
            assert stream.decode(qr)[0]["text"]


def test_timeout_identifies_batch_position_without_paths(fake_java, tmp_path):
    # No response after the handshake. The batch must stop at the first input.
    reader = fake_java(_READY_SCRIPT + "import time; time.sleep(15)")
    for name in ("private-one.png", "private-two.png"):
        (tmp_path / name).touch()
    with reader.session() as stream:
        # Let the child start normally. Only the stalled frame has a short deadline.
        stream._timeout = 0.5
        with pytest.raises(DecodeTimeoutError) as exc:
            stream.decode(tmp_path / "*.png")
        message = str(exc.value)
        assert "file 1 of 2" in message and "new session" in message
        assert "private-one" not in message and str(tmp_path) not in message
        with pytest.raises(DecodeError, match="closed"):
            stream.decode(tmp_path / "*.png")
