"""The published files must match both immutable release artifacts."""

from hashlib import sha256

import pytest


@pytest.fixture
def publication(tmp_path):
    files = []
    for name in ("pyzxing-1.3.0-py3-none-any.whl", "pyzxing-1.3.0.tar.gz"):
        (tmp_path / name).write_bytes(name.encode())
        files.append(dict(filename=name, digests={"sha256": sha256(name.encode()).hexdigest()},
                          url="https://files.pythonhosted.org/packages/" + name))
    return tmp_path, files


def test_install_url_pins_the_exact_verified_wheel(publication):
    from scripts.verify_pypi import wheel_url

    root, files = publication
    assert wheel_url(root, "1.3.0", files) == (
        files[0]["url"] + "#sha256=" + files[0]["digests"]["sha256"]
    )


@pytest.mark.parametrize("problem", ["missing", "duplicate", "different", "yanked", "host"])
def test_unexpected_index_state_is_rejected(publication, problem):
    from scripts.verify_pypi import wheel_url

    root, files = publication
    if problem == "missing":
        files.pop()
    elif problem == "duplicate":
        files.append(files[0])
    elif problem == "different":
        files[1]["digests"]["sha256"] = "f" * 64
    elif problem == "yanked":
        files[0]["yanked"] = True
    else:
        files[0]["url"] = "https://example.org/file.whl"
    with pytest.raises(ValueError):
        wheel_url(root, "1.3.0", files)
