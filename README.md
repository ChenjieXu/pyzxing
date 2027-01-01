# ![pyzxing](https://raw.githubusercontent.com/ChenjieXu/pyzxing/v1.3.0/docs/_static/pyzxing.svg)

[English](https://github.com/ChenjieXu/pyzxing) | [简体中文](https://github.com/ChenjieXu/pyzxing/blob/master/README_CN.md)

[![CI](https://github.com/ChenjieXu/pyzxing/actions/workflows/ci-cd.yml/badge.svg?branch=master)](https://github.com/ChenjieXu/pyzxing/actions/workflows/ci-cd.yml)
[![Documentation](https://readthedocs.org/projects/pyzxing/badge/?version=latest)](https://pyzxing.xiaolaohu.space/en/latest/)
[![PyPI](https://img.shields.io/pypi/v/pyzxing)](https://pypi.org/project/pyzxing/)
[![Python](https://img.shields.io/pypi/pyversions/pyzxing)](https://pypi.org/project/pyzxing/)
[![Conda-forge](https://img.shields.io/conda/vn/conda-forge/pyzxing)](https://anaconda.org/conda-forge/pyzxing)
[![Coverage](https://codecov.io/gh/ChenjieXu/pyzxing/graph/badge.svg?branch=master)](https://codecov.io/gh/ChenjieXu/pyzxing)
[![Downloads](https://img.shields.io/pypi/dm/pyzxing)](https://pypistats.org/packages/pyzxing)
[![License](https://img.shields.io/github/license/ChenjieXu/pyzxing)](https://github.com/ChenjieXu/pyzxing/blob/master/LICENSE)

Read barcodes and QR codes in Python with [ZXing](https://github.com/zxing/zxing).
Decode a shipping label, scan a folder of images or process camera frames.
Results include text, binary segments, points and orientation.

[**pyzxing 1.3.0**](https://github.com/ChenjieXu/pyzxing/releases/tag/v1.3.0)
uses ZXing 3.6.0 and adds a command line, reusable Java sessions and an
optional retry for isolated QR codes.

With pyzxing **1.4 or later**, compare read settings offline without printing label text.
[See the diagnostic example](#compare-read-settings-offline).

## Read your first barcode

For the published package, use Python 3.8–3.14 and Java 17+ on Linux, macOS or Windows.

```bash
java -version
python -m pip install pyzxing==1.3.0
```

On the first decode or session start, pyzxing automatically downloads the
matching Java Runner and verifies its SHA-256 before caching it. No build
is required. `python -m pyzxing doctor` checks local files only, so it may
report a missing Runner before the first use.

For a separate conda environment, run
`conda create -n barcode -c conda-forge python=3.12 pyzxing=1.3.0` and
`conda activate barcode`. The [conda-forge build](https://anaconda.org/conda-forge/pyzxing/files)
requires Python 3.10+ and pulls in OpenJDK 17 or newer. Use pip for Python 3.8 or 3.9.
The conda-forge 1.3.0 package includes the Runner and a QR sample.
After activation, `python -m pyzxing doctor --json` should show `"source": "installed"`.

Save [code39.png](https://raw.githubusercontent.com/ChenjieXu/pyzxing/v1.3.0/src/resources/code39.png)
in your working directory. From the repository root, the example uses the included copy.

```python
from pathlib import Path
from pyzxing import BarCodeReader

reader = BarCodeReader()
sample = Path("src/resources/code39.png")
for item in reader.decode(sample if sample.exists() else "code39.png"):
    if "text" in item:
        print(item["format"].decode("ascii"), item["text"])
    else:
        print("No barcode found")
```

Expected output is `CODE_39 TEST-SHEET`. An image with no readable barcode
contributes a dictionary containing only `filename`, so check for `"text"`
before reading it. A path or glob with no matches raises `FileNotFoundError`.

The current source reads an existing file such as `scan[1].png` literally. Globs preserve existing directory names in the path prefix, so `batch[1]/*.png` searches that folder. Directory matches are skipped. On 1.3.0, use `glob.escape(str(path))` to escape brackets in filenames.

## Choose an input

| Input | Call | Details |
| --- | --- | --- |
| One image | `reader.decode("label.png")` | Searches for multiple codes by default. |
| Folder | `reader.decode("images/*.png")` | Returns a flat list in sorted path order. |
| NumPy image | `reader.decode_array(frame)` | Requires OpenCV and writes a temporary PNG. |
| PNG or JPEG bytes | `stream.decode_bytes(data)` | 1.3 session, in memory. |
| Camera frames | `stream.decode_array(frame)` | 1.3 session, uint8 grayscale or RGB. |

Restrict the search with `possible_formats=["QR_CODE", "DATA_MATRIX"]`
when you know the formats. For QR byte-mode data, read `byte_segments`.
The legacy `raw` field holds the UTF-8 encoding of `text`.

For a folder, `reader.decode("images/*.png")` can run up to four JVMs
at once by default. Use `stream.decode("images/*.png")` inside one
session to share a single JVM. To keep partial results if a later file
fails, call `stream.decode(path)` in a loop and save each result as it arrives.

## Try the examples

Run the following examples from the [v1.3.0 source directory](https://github.com/ChenjieXu/pyzxing/archive/refs/tags/v1.3.0.zip)
to use the included images. The pip installation above can run them directly.
For offline use, pass a verified Runner to `BarCodeReader(jar_path=...)` or
use `--jar-path` on the command line. The [offline deployment guide](https://pyzxing.xiaolaohu.space/en/latest/deployment.html#offline-use)
covers wheel collection, Runner verification and a test without network
access. On 1.3.0 use an explicit JAR when the cache is read-only.

### Read seven labels in one photo

```bash
python -m pyzxing decode src/resources/multibarcodes.jpg --json
```

Each line joins the two `points` returned for a Code 39 label.
The seven values are shown from top to bottom, regardless of decode order.

![Seven Code 39 labels with their decoded values](https://raw.githubusercontent.com/ChenjieXu/pyzxing/v1.3.0/docs/_static/scan-example.svg)

### Compare read settings offline

Use the **1.4** source tree and build its Runner with `./mvnw -f java-runner/pom.xml clean verify`,
or use an installed 1.4 package with its matching Runner already cached.
The 1.3.0 package does not include this command or the GS1 example.

```bash
python -m pyzxing diagnose tests/resources/data-matrix/gs1.png --format DATA_MATRIX --json
python -m pyzxing diagnose tests/resources/issue-38/4598.png --format QR_CODE
```

The first sample reports `]d2` with a leading and an internal group separator.
The second reads only with the pure setting. Compare any result with a known
label before changing your settings. The report omits paths and decoded text.
See the [CLI guide](https://pyzxing.xiaolaohu.space/en/latest/cli.html#diagnose)
for profile settings and exit codes.

### Scan repeatedly with one JVM

```python
from pathlib import Path
from pyzxing import BarCodeReader

with BarCodeReader(timeout=5).session() as stream:
    for image in sorted(Path("src/resources").glob("code*.png")):
        for item in stream.decode_bytes(image.read_bytes()):
            print(image.name, item.get("text", "No barcode found"))
```

Keep the context open across frames. The session processes one request at a
time and closes on exit. Raw frames bypass OpenCV and temporary files.
After a timeout, open a new session.

### Read a clean, isolated QR code

```bash
python -m pyzxing decode tests/resources/issue-38/4598.png --format QR_CODE --auto-retry
```

The sample prints `4598`. In Python, `auto_retry=True` tries a single pure QR
decode with a global threshold after a miss. It can recover faint, evenly lit
symbols with a clear white margin.
A successful retry sets `item["metadata"]["pure_qr_retry"]` to `True`.
Leave retry off for general camera scenes.

## Examples and documentation

Use the [stable manual](https://pyzxing.xiaolaohu.space/en/stable/) for the published package. The links below follow the [development version](https://pyzxing.xiaolaohu.space/en/latest/). For the legacy GUI and related tools, see the [project directory](https://docs.xiaolaohu.space/en/).

- [Measure recognition and latency](https://pyzxing.xiaolaohu.space/en/latest/benchmarks.html) on the sample set or your own labelled images.
- [Installation](https://pyzxing.xiaolaohu.space/en/latest/installation.html) · [Usage and hints](https://pyzxing.xiaolaohu.space/en/latest/usage.html) · [Result fields](https://pyzxing.xiaolaohu.space/en/latest/results.html)
- [API reference](https://pyzxing.xiaolaohu.space/en/latest/api.html) · [Deployment](https://pyzxing.xiaolaohu.space/en/latest/deployment.html) · [Troubleshooting](https://pyzxing.xiaolaohu.space/en/latest/troubleshooting.html)
- For a live preview, install `opencv-python` and run `python -m scripts.webcam_demo --session --interval 0` from the source root. Press `q` or Esc to quit.

## Contribute

To build from source, install JDK 17 and run these commands from the
repository root. On Windows use `.\mvnw.cmd` in place of `./mvnw`.

```bash
python -m pip install -e ".[dev]"
./mvnw -f java-runner/pom.xml clean verify
python -m pytest tests/
```

See the [contributing guide](https://github.com/ChenjieXu/pyzxing/blob/master/CONTRIBUTING.md)
and [development docs](https://pyzxing.xiaolaohu.space/en/latest/development.html).

[Issue tracker](https://github.com/ChenjieXu/pyzxing/issues) · [Security reports](https://github.com/ChenjieXu/pyzxing/blob/master/SECURITY.md) · [Changelog](https://github.com/ChenjieXu/pyzxing/blob/master/CHANGELOG.md) · [Releases](https://github.com/ChenjieXu/pyzxing/releases) · [MIT license](https://github.com/ChenjieXu/pyzxing/blob/master/LICENSE)
