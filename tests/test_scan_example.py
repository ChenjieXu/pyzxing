"""Ensure the documentation graphic shows real results on the unmodified photo."""

import base64
import xml.etree.ElementTree as ET
from pathlib import Path


def test_scan_example(session_reader):
    root = Path(__file__).resolve().parents[1]
    photo = root / "src/resources/multibarcodes.jpg"
    rows = session_reader.decode(photo)
    assert len(rows) == 7 and all(row["format"] == b"CODE_39" for row in rows)

    svg = ET.parse(root / "docs/_static/scan-example.svg")
    ns = {"s": "http://www.w3.org/2000/svg"}
    source = svg.find(".//s:image", ns).get("{http://www.w3.org/1999/xlink}href")
    assert base64.b64decode(source.split(",", 1)[1]) == photo.read_bytes()

    labels = svg.findall(".//s:line/..", ns)
    assert len(labels) == len(rows)
    for label, row in zip(labels, sorted(rows, key=lambda item: item["points"][0][1])):
        line = label.find("s:line", ns)
        points = [(float(line.get(f"x{i}")), float(line.get(f"y{i}"))) for i in (1, 2)]
        assert points == row["points"]
        assert label.findtext("s:text", namespaces=ns) == row["text"]
