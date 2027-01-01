"""Single-JVM transport for repeated barcode decoding."""

from __future__ import annotations

import json
import struct
import subprocess
import threading
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeout
from contextlib import contextmanager, suppress
from pathlib import Path

from .config import Config
from .platform_utils import PlatformUtils
from .reader import (
    DecodeError,
    DecodeTimeoutError,
    FileTooLargeError,
    _hint_args,
    _input_files,
    _parse_jsonl_process,
)

_READY = b"PYZXING/1\n"
_MEMORY_URI = "memory:///image"
_MAX_HEADER = 64 * 1024
_MAX_BODY = 50 * 1024 * 1024
_MAX_RESPONSE = 16 * 1024 * 1024


@contextmanager
def open_session(reader):
    command = [
        reader.java_command,
        "-Djava.awt.headless=true",
        "-jar",
        reader._ensure_jar(),
        "--session",
    ]
    try:
        process = subprocess.Popen(
            command,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            env=PlatformUtils.get_process_environment(),
        )
    except OSError as exc:
        raise DecodeError(f"Failed to start Java session: {exc}") from exc

    # Run blocking pipe I/O off the caller's thread. A timeout must interrupt
    # even a large frame write to a stalled JVM, including on Windows.
    with ThreadPoolExecutor(max_workers=1) as worker:
        session = DecodeSession(process, worker, reader.timeout)
        try:
            session._start()
            yield session
        finally:
            session._close()


class DecodeSession:
    """A serialized decoder owned by a :meth:`BarCodeReader.session` context."""

    def __init__(self, process, worker, timeout):
        self._process = process
        self._worker = worker
        self._timeout = timeout
        self._lock = threading.Lock()
        self._closed = False

    def _start(self):
        if self._io(self._process.stdout.read, len(_READY), phase="startup") != _READY:
            raise DecodeError(
                "Runner did not acknowledge --session. Build the current Java Runner "
                "and pass its JAR via jar_path. The v1.2.2 release only supports one-shot decoding."
            )

    def _close(self):
        with self._lock:
            self._closed = True
            process = self._process
            with suppress(OSError):
                process.stdin.close()
            try:
                process.wait(timeout=1)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
            finally:
                process.stdout.close()

    def _io(self, function, *args, phase):
        try:
            return self._worker.submit(function, *args).result(timeout=self._timeout)
        except BaseException as exc:
            # Stop the child before closing pipes: the worker may still hold a
            # buffered stream lock, including when the caller interrupted us.
            self._abort()
            if isinstance(exc, FutureTimeout):
                raise DecodeTimeoutError(
                    f"ZXing session exceeded the {self._timeout}s timeout during "
                    f"{phase}. Open a new session before retrying."
                ) from exc
            if isinstance(exc, OSError):
                raise DecodeError(f"Java session I/O failed: {exc}") from exc
            raise

    def _abort(self):
        self._closed = True
        self._process.kill()
        self._process.wait()

    def _exchange(self, header, body):
        process = self._process
        process.stdin.write(struct.pack(">I", len(header)))
        process.stdin.write(header)
        if body:
            process.stdin.write(body)
        process.stdin.flush()
        prefix = process.stdout.read(8)
        if len(prefix) != 8:
            raise DecodeError("Runner session ended before the response header")
        code, length = struct.unpack(">II", prefix)
        if code not in (0, 2, 3, 4) or not 0 < length <= _MAX_RESPONSE:
            raise DecodeError("Invalid Runner session response header")
        data = process.stdout.read(length)
        if len(data) != length:
            raise DecodeError("Truncated Runner session response")
        return subprocess.CompletedProcess(process.args, code, data, b"")

    def _request(
        self, uri, args, body: bytes | memoryview = b"", *, phase="request", **dimensions
    ):
        header = json.dumps(
            {"args": [uri, *args], "size": len(body), **dimensions},
            separators=(",", ":"),
        ).encode("utf-8")
        if len(header) > _MAX_HEADER:
            raise ValueError("Session request header exceeds 64 KiB")
        with self._lock:
            if self._closed:
                raise DecodeError("Decode session is closed")
            result = self._io(self._exchange, header, body, phase=phase)
            try:
                return _parse_jsonl_process(result, uri)
            except DecodeError as exc:
                if exc.code is None:
                    self._abort()
                raise

    def decode(self, filename_pattern, **hints):
        """Decode files in sorted path order using the standard decode hints."""
        args = _hint_args(**hints)
        paths = _input_files(filename_pattern)
        rows = []
        for index, path in enumerate(paths, 1):
            uri = Path(path).resolve().as_uri()
            rows.extend(self._request(uri, args, phase=f"file {index} of {len(paths)}"))
        return rows

    def decode_bytes(self, data, **hints):
        """Decode a PNG, JPEG or other ImageIO image from a bytes-like object."""
        args = _hint_args(**hints)
        view = memoryview(data)
        _check_size(view.nbytes)
        return self._request(
            _MEMORY_URI, args, view.cast("B") if view.c_contiguous else view.tobytes()
        )

    def decode_array(self, array, **hints):
        """Send uint8 grayscale (H, W) or RGB (H, W, 3) pixels directly to Java."""
        import numpy as np

        args = _hint_args(**hints)
        if not isinstance(array, np.ndarray) or array.dtype != np.uint8:
            raise TypeError("Expected a uint8 NumPy array")
        if array.ndim != 2 and not (array.ndim == 3 and array.shape[2] == 3):
            raise ValueError("Expected a grayscale (H, W) or RGB (H, W, 3) array")
        _check_size(array.nbytes)
        height, width = array.shape[:2]
        body = memoryview(np.ascontiguousarray(array)).cast("B")
        return self._request(
            _MEMORY_URI,
            args,
            body,
            width=width,
            height=height,
            channels=1 if array.ndim == 2 else 3,
        )


def _check_size(size):
    if not size:
        raise ValueError("Image input cannot be empty")
    limit = min(Config.MAX_FILE_SIZE, _MAX_BODY)
    if size > limit:
        raise FileTooLargeError(f"Image exceeds {limit} bytes ({size} bytes)")
