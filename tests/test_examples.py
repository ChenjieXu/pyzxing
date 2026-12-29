"""Run the public quick starts against the same JAR as the integration suite."""

import re
import runpy
from pathlib import Path

import pytest


@pytest.mark.parametrize("name", ["README.md", "README_CN.md"])
def test_readme_examples(name, session_jar, monkeypatch, capsys, tmp_path):
    root = Path(__file__).resolve().parents[1]
    monkeypatch.chdir(root)
    monkeypatch.setattr("pyzxing.reader.build_jar_dir", str(session_jar.parent))
    monkeypatch.setattr("pyzxing.reader.preset_jar_filename", session_jar.name)
    source = (root / name).read_text(encoding="utf-8")
    snippets = re.findall(r"^```python\n(.*?)^```", source, re.MULTILINE | re.DOTALL)
    assert len(snippets) >= 2
    for index, snippet in enumerate(snippets):
        script = tmp_path / f"example_{index}.py"
        script.write_text(snippet, encoding="utf-8")
        runpy.run_path(str(script))
    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == "CODE_39 TEST-SHEET"
    assert "code39.png TEST-SHEET" in lines
    assert "code128.png 8101054321120021123456" in lines
