"""Check packaged notices after Maven Shade has combined the runtime JARs."""

from pathlib import Path
from zipfile import ZipFile


def test_runner_preserves_dependency_notices(session_jar):
    with ZipFile(session_jar) as jar:
        licenses = jar.read("META-INF/LICENSE")
        notices = jar.read("META-INF/NOTICE")
        # JAI and Jackson use identical resource names for different documents.
        assert b"Sun Microsystems" in licenses
        assert b"nuclear facility" in licenses
        assert b"Apache License" in licenses
        assert b"END OF TERMS AND CONDITIONS" in licenses
        assert b"Sun Microsystems" in notices
        assert b"Jackson JSON processor" in notices
        for name in ("FastDoubleParser", "FastDoubleParser-ThirdParty", "Schubfach"):
            filename = f"{name}-LICENSE"
            assert filename.encode("ascii") in notices
            assert jar.read(f"META-INF/{filename}").strip()

        attribution = jar.read("META-INF/ATTRIBUTIONS.md").decode("utf-8")
        license_path = Path(__file__).resolve().parents[1] / "LICENSE"
        project_license = license_path.read_text(encoding="utf-8").strip()
        assert project_license in attribution.replace("\r\n", "\n")
