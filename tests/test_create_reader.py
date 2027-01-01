import hashlib
from types import SimpleNamespace

import pytest

from pyzxing import BarCodeReader, DecodeError, JavaNotFoundError
from pyzxing.config import Config


def test_reader_initialization_is_lazy(monkeypatch, tmp_path):
    def unexpected_download(*args, **kwargs):
        raise AssertionError("initialization must not download the JAR")

    monkeypatch.setattr("pyzxing.reader.get_file", unexpected_download)
    reader = BarCodeReader(cache_dir=tmp_path, build_dir=tmp_path / "missing")
    assert reader.lib_path is None


def test_reader_uses_valid_cached_jar(monkeypatch, tmp_path):
    monkeypatch.delenv("PYZXING_TEST_JAR", raising=False)
    monkeypatch.delenv("CONDA_PREFIX", raising=False)
    monkeypatch.setattr(Config, "JAR_SHA256", "a" * 64)
    cached_jar = tmp_path / Config.JAR_FILENAME
    cached_jar.write_bytes(b"fixture jar")
    monkeypatch.setattr("pyzxing.utils.sha256", lambda path: Config.JAR_SHA256)

    reader = BarCodeReader(cache_dir=tmp_path, build_dir=tmp_path / "missing")
    assert reader._ensure_jar() == str(cached_jar)


def test_reader_downloads_into_isolated_cache(monkeypatch, tmp_path):
    monkeypatch.delenv("PYZXING_TEST_JAR", raising=False)
    monkeypatch.delenv("CONDA_PREFIX", raising=False)
    monkeypatch.setattr(Config, "JAR_SHA256", "a" * 64)
    expected = tmp_path / Config.JAR_FILENAME

    def fake_download(fname, origin, cache_dir, **kwargs):
        assert cache_dir == tmp_path
        assert kwargs["expected_sha256"] == Config.JAR_SHA256
        expected.write_bytes(b"test jar")
        return str(expected)

    monkeypatch.setattr("pyzxing.reader.get_file", fake_download)
    reader = BarCodeReader(cache_dir=tmp_path, build_dir=tmp_path / "missing")
    assert reader._ensure_jar() == str(expected)


def test_missing_java_has_actionable_error(monkeypatch, tmp_path):
    monkeypatch.setattr("pyzxing.reader.shutil.which", lambda command: None)
    with pytest.raises(JavaNotFoundError, match="Install JDK 17"):
        BarCodeReader(cache_dir=tmp_path)


def test_runner_release_coordinates_are_versioned():
    from pyzxing.__version__ import __version__

    assert Config.RUNNER_VERSION == __version__
    assert Config.DEFAULT_ZXING_VERSION == "3.6.0"
    name = f"pyzxing-runner-{__version__}-zxing-3.6.0.jar"
    assert Config.JAR_FILENAME == name
    assert Config.get_jar_url() == (
        f"https://github.com/ChenjieXu/pyzxing/releases/download/v{__version__}/{name}"
    )


def test_reader_uses_checksum_verified_interpreter_prefix_runner(
        monkeypatch, tmp_path):
    payload = b"interpreter prefix runner"
    expected_sha256 = hashlib.sha256(payload).hexdigest()
    installed_jar = (
        tmp_path / "share" / "pyzxing" / "runner" / Config.JAR_FILENAME
    )
    installed_jar.parent.mkdir(parents=True)
    installed_jar.write_bytes(payload)
    monkeypatch.delenv("CONDA_PREFIX", raising=False)
    monkeypatch.setattr(
        "pyzxing.reader.sys", SimpleNamespace(prefix=str(tmp_path))
    )
    monkeypatch.setattr(Config, "JAR_SHA256", expected_sha256)

    reader = BarCodeReader(
        cache_dir=tmp_path / "cache",
        build_dir=tmp_path / "missing",
        java_command="java",
    )
    assert reader._ensure_jar() == str(installed_jar)


def test_reader_prefers_interpreter_prefix_over_stale_conda_prefix(
        monkeypatch, tmp_path):
    active_prefix = tmp_path / "active"
    stale_prefix = tmp_path / "stale"
    installed_jar = (
        active_prefix / "share" / "pyzxing" / "runner" / Config.JAR_FILENAME
    )
    stale_jar = (
        stale_prefix / "share" / "pyzxing" / "runner" / Config.JAR_FILENAME
    )
    installed_jar.parent.mkdir(parents=True)
    stale_jar.parent.mkdir(parents=True)
    installed_jar.write_bytes(b"active runner")
    stale_jar.write_bytes(b"tampered stale runner")
    monkeypatch.setattr(
        "pyzxing.reader.sys", SimpleNamespace(prefix=str(active_prefix))
    )
    monkeypatch.setenv("CONDA_PREFIX", str(stale_prefix))
    monkeypatch.setattr(
        Config,
        "JAR_SHA256",
        hashlib.sha256(installed_jar.read_bytes()).hexdigest(),
    )

    reader = BarCodeReader(
        cache_dir=tmp_path / "cache",
        build_dir=tmp_path / "missing",
        java_command="java",
    )
    assert reader._ensure_jar() == str(installed_jar)


def test_reader_rejects_tampered_interpreter_prefix_runner(
        monkeypatch, tmp_path):
    active_prefix = tmp_path / "active"
    stale_prefix = tmp_path / "stale"
    installed_jar = (
        active_prefix / "share" / "pyzxing" / "runner" / Config.JAR_FILENAME
    )
    stale_jar = (
        stale_prefix / "share" / "pyzxing" / "runner" / Config.JAR_FILENAME
    )
    installed_jar.parent.mkdir(parents=True)
    stale_jar.parent.mkdir(parents=True)
    installed_jar.write_bytes(b"tampered active runner")
    stale_jar.write_bytes(b"otherwise valid runner")
    monkeypatch.setattr(
        "pyzxing.reader.sys", SimpleNamespace(prefix=str(active_prefix))
    )
    monkeypatch.setenv("CONDA_PREFIX", str(stale_prefix))
    monkeypatch.setattr(
        Config,
        "JAR_SHA256",
        hashlib.sha256(stale_jar.read_bytes()).hexdigest(),
    )

    reader = BarCodeReader(
        cache_dir=tmp_path / "cache",
        build_dir=tmp_path / "missing",
        java_command="java",
    )
    with pytest.raises(DecodeError, match="Installed Runner SHA-256 mismatch"):
        reader._ensure_jar()


def test_unpublished_reader_never_touches_the_network(tmp_path, monkeypatch):
    monkeypatch.setattr(Config, "JAR_SHA256", "0" * 64)
    monkeypatch.setattr("pyzxing.reader.get_file", lambda *a, **k: pytest.fail("download"))
    reader = BarCodeReader(cache_dir=tmp_path / "cache", build_dir=tmp_path, java_command="java")
    with pytest.raises(DecodeError, match="jar_path"):
        reader._ensure_jar()
    assert not (tmp_path / "cache").exists()


def test_verified_cache_hit_needs_no_writer_lock(tmp_path, monkeypatch):
    jar = tmp_path / Config.JAR_FILENAME
    jar.write_bytes(b"preloaded runner")
    monkeypatch.setattr("pyzxing.reader.sys", SimpleNamespace(prefix=str(tmp_path)))
    monkeypatch.setattr(Config, "JAR_SHA256", hashlib.sha256(jar.read_bytes()).hexdigest())

    def readonly(*args, **kwargs):
        raise PermissionError("read-only cache")

    monkeypatch.setattr("pyzxing.utils._file_lock", readonly)
    monkeypatch.setattr("pyzxing.utils.urlopen", lambda *a, **k: pytest.fail("download"))
    reader = BarCodeReader(cache_dir=tmp_path, build_dir=tmp_path / "missing",
                           java_command="java")
    assert reader._ensure_jar() == str(jar)

    # A preloaded file with different bytes still requires a verified replacement.
    jar.write_bytes(b"unexpected")
    other = BarCodeReader(cache_dir=tmp_path, build_dir=tmp_path / "missing",
                          java_command="java")
    with pytest.raises(PermissionError, match="read-only cache"):
        other._ensure_jar()
    assert jar.read_bytes() == b"unexpected"
