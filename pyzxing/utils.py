import hashlib
import os
import sys
import tempfile
import time
from contextlib import contextmanager, suppress
from urllib.error import URLError
from urllib.request import urlopen


def get_file(fname, origin, cache_dir=None, expected_sha256=None, timeout=30):
    """Return a verified cache entry, replacing it only after a successful download."""
    cache_dir = os.path.expanduser(cache_dir if cache_dir is not None else "~/.local")
    fpath = os.path.join(cache_dir, fname)
    # Writers publish by atomic replacement. A verified hit needs no write
    # access, including on a pre-provisioned, read-only deployment.
    if expected_sha256 is not None and os.path.isfile(fpath) and sha256(fpath) == expected_sha256:
        return fpath

    # Check again after acquiring the lock in case another writer finished.
    os.makedirs(cache_dir, exist_ok=True)
    with _file_lock(fpath + ".lock", timeout=max(timeout * 4, 120)):
        if os.path.isfile(fpath) and (
            expected_sha256 is None or sha256(fpath) == expected_sha256
        ):
            return fpath

        temp_path = None
        try:
            with urlopen(origin, timeout=timeout) as response:
                digest = hashlib.sha256()
                with tempfile.NamedTemporaryFile(dir=cache_dir, delete=False) as output:
                    temp_path = output.name
                    for chunk in iter(lambda: response.read(1024 * 1024), b""):
                        output.write(chunk)
                        digest.update(chunk)
            if expected_sha256 is not None and digest.hexdigest() != expected_sha256:
                raise ValueError(
                    f"SHA-256 mismatch for {origin}: expected "
                    f"{expected_sha256}, got {digest.hexdigest()}"
                )
            os.replace(temp_path, fpath)
            temp_path = None
        except URLError as exc:
            raise OSError(f"Could not download {origin}: {exc}") from exc
        finally:
            if temp_path is not None:
                with suppress(FileNotFoundError):
                    os.remove(temp_path)
    return fpath


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


@contextmanager
def _file_lock(lock_path, timeout):
    """Coordinate cache writes across threads and processes."""
    deadline = time.monotonic() + timeout
    while True:
        try:
            descriptor = os.open(lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.close(descriptor)
            break
        except FileExistsError:
            try:
                stale = time.time() - os.path.getmtime(lock_path) > timeout
                if stale:
                    os.remove(lock_path)
                    continue
            except FileNotFoundError:
                continue
            if time.monotonic() >= deadline:
                raise TimeoutError(f"Timed out waiting for cache lock: {lock_path}")
            time.sleep(0.05)
    try:
        yield
    finally:
        try:
            os.remove(lock_path)
        except FileNotFoundError:
            pass


class Progbar:
    """Compatibility progress display for callers that use pyzxing.utils."""

    def __init__(
        self,
        target,
        width=30,
        verbose=1,
        interval=0.05,
        stateful_metrics=None,
        unit_name="step",
    ):
        self.target = target
        self.width = width
        self.verbose = verbose
        self.interval = interval
        self.unit_name = unit_name
        self.stateful_metrics = set(stateful_metrics or ())
        self._values = {}
        self._seen_so_far = 0
        self._start = time.monotonic()
        self._last_update = 0.0
        self._total_width = 0

    def _counter(self, current):
        if self.target is None:
            return f"{current:7d}/Unknown"
        counter = f"{current:{len(str(self.target))}d}/{self.target}"
        if self.verbose == 2:
            return counter
        filled = min(self.width, int(self.width * current / max(1, self.target)))
        bar = "=" * filled
        if filled and current < self.target:
            bar = bar[:-1] + ">"
        return f"{counter} [{bar.ljust(self.width, '.')}]"

    def _timing(self, current, elapsed, finalize):
        per_unit = elapsed / current if current else 0
        if self.target is not None and not finalize:
            seconds = int(per_unit * (self.target - current))
            if seconds > 3600:
                return f"ETA: {seconds // 3600}:{seconds // 60 % 60:02d}:{seconds % 60:02d}"
            if seconds > 60:
                return f"ETA: {seconds // 60}:{seconds % 60:02d}"
            return f"ETA: {seconds}s"
        if not per_unit or per_unit >= 1:
            return f"{per_unit:.0f}s/{self.unit_name}"
        if per_unit >= 0.001:
            return f"{per_unit * 1000:.0f}ms/{self.unit_name}"
        return f"{per_unit * 1e6:.0f}us/{self.unit_name}"

    def update(self, current, values=None, finalize=None):
        """Accumulate weighted metrics and optionally display the current step."""
        if finalize is None:
            finalize = self.target is not None and current >= self.target
        weight = max(current - self._seen_so_far, 1)
        for name, value in values or ():
            if name in self.stateful_metrics:
                self._values[name] = (value, 1)
            else:
                total, count = self._values.get(name, (0, 0))
                self._values[name] = (total + value * weight, count + weight)
        self._seen_so_far = current

        now = time.monotonic()
        if self.verbose not in (1, 2) or (
            not finalize
            and (self.verbose == 2 or now - self._last_update < self.interval)
        ):
            return
        elapsed = now - self._start
        fields = [self._counter(current)]
        if self.verbose == 2 or self.target is None or finalize:
            fields.append(f"{elapsed:.0f}s")
        if self.verbose == 1:
            fields.append(self._timing(current, elapsed, finalize))
        if self._values:
            import numpy as np

            for name, (total, count) in self._values.items():
                average = np.mean(total / count)
                metric = f"{average:.4f}" if abs(average) > 1e-3 else f"{average:.4e}"
                fields.append(f"{name}: {metric}")
        line = " - ".join(fields)
        if self.verbose == 1 and getattr(sys.stdout, "isatty", lambda: False)():
            sys.stdout.write("\r" + line.ljust(self._total_width))
            self._total_width = len(line)
            if finalize:
                sys.stdout.write("\n")
        else:
            sys.stdout.write(line + "\n")
        sys.stdout.flush()
        self._last_update = now

    def add(self, n, values=None):
        self.update(self._seen_so_far + n, values)
