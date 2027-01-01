"""Print a hash-pinned wheel URL only when PyPI matches the release artifact."""

import argparse
import hashlib
import json
import re
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import urlopen


def wheel_url(folder, version, files):
    wheel = f"pyzxing-{version}-py3-none-any.whl"
    expected = {wheel, f"pyzxing-{version}.tar.gz"}
    if len(files) != 2 or {item["filename"] for item in files} != expected:
        raise ValueError("Expected one wheel and one sdist for the release version")
    for item in files:
        name = item["filename"]
        digest = hashlib.sha256((folder / name).read_bytes()).hexdigest()
        if item.get("yanked") or item["digests"]["sha256"] != digest:
            raise ValueError(f"Yanked or mismatched PyPI distribution: {name}")
    record = next(item for item in files if item["filename"] == wheel)
    url = urlsplit(record["url"])
    if (url.scheme != "https" or url.netloc != "files.pythonhosted.org"
            or url.fragment or url.query or not url.path.endswith("/" + wheel)):
        raise ValueError("Invalid PyPI wheel URL")
    return record["url"] + "#sha256=" + record["digests"]["sha256"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tag")
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    if not re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+", args.tag):
        parser.error("Expected a release tag such as v1.3.0")
    version = args.tag[1:]
    with urlopen(f"https://pypi.org/pypi/pyzxing/{version}/json", timeout=15) as response:
        print(wheel_url(args.folder, version, json.load(response)["urls"]))
