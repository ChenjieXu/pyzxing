import os
import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

project = "pyzxing"
author = "Chenjie Xu"
copyright = "2026, Chenjie Xu"
release = runpy.run_path(ROOT / "pyzxing" / "__version__.py")["__version__"]

extensions = [
    "sphinx.ext.autodoc",
    "sphinx.ext.intersphinx",
    "sphinx.ext.napoleon",
]

autodoc_member_order = "bysource"
autodoc_typehints = "description"
intersphinx_mapping = {
    "python": ("https://docs.python.org/3", None),
}

html_baseurl = os.environ.get("READTHEDOCS_CANONICAL_URL", "")
html_theme = "sphinx_rtd_theme"
html_title = f"pyzxing {release}"
html_logo = "_static/pyzxing.svg"
html_favicon = "_static/pyzxing-icon.svg"
html_theme_options = {
    "logo_only": True,
    "navigation_depth": 3,
    "collapse_navigation": False,
}

exclude_patterns = ["_build", "Thumbs.db", ".DS_Store"]

html_static_path = ["_static"]
html_css_files = ["pyzxing.css"]
