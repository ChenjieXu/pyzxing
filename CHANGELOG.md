## 1.4.0

Use Java 17 or newer and the matching 1.4.0 Runner. ZXing remains at 3.6.0. Existing decode defaults are unchanged.

- Compare one local image across default, filtered, single and pure settings with `pyzxing diagnose`. The offline report shows format counts, symbology identifiers, group separator placement and differences from the default read without printing paths or decoded text.

- Identify session startup, in-memory requests and file positions in timeout errors without printing file paths. Reopen the session after a timeout.
- Reuse a verified Runner from a read-only cache. Downloads and replacements still use the writer lock.
- Add `doctor --require-release` to check an explicit or locally built Runner against the package's published digest without executing it.
- Prefer an existing literal filename over glob matching in the reader, session and CLI. Keep existing directory prefixes literal and skip directories when expanding patterns.

## 1.3.0 (29 December 2026)

Use Java 17 or newer. The first decode or session start fetches the matching
Runner and verifies its SHA-256. Offline installations can pass the JAR
from the [1.3.0 release](https://github.com/ChenjieXu/pyzxing/releases/tag/v1.3.0)
via `jar_path`. Existing one-shot calls continue to work.

### Added

- Reuse one JVM with `with reader.session() as stream`. Decode files, encoded images and uint8 arrays without temporary files inside a session.
- Use `python -m pyzxing doctor` for offline diagnostics and `pyzxing decode` for text or JSON output.
- Enable `auto_retry=True` to retry a miss once as an isolated QR code. Successful retries set `metadata["pure_qr_retry"]`.
- Compare payloads and latency on labelled images with `python -m scripts.evaluate`. Keep test images and labels local. The optional comparison runs in a separate development environment.
- Run the webcam demo with `--session` and select an explicit Runner with `--jar-path`.

### Changed

- Upgrade ZXing from 3.5.4 to 3.6.0. On the 192 reconstructed samples from issue #38, wrapper defaults recovered 178 symbols, up from 23. Opt-in retry recovered the other 14. These figures apply only to that corpus.
- Start Java in headless mode. Resolve the Runner once per batch and use bounded threads to wait for Java. Remove joblib and defer NumPy imports.
- Keep download diagnostics off stdout so CLI JSON remains machine-readable.

### Fixed

- Use a global threshold for the opt-in QR retry so faint symbols get a second pass with an independent threshold.
- Emit plain CLI text in UTF-8 even when a redirected stream uses a legacy Windows code page.
- Preserve overlapping third-party license and notice texts in the shaded JAR. Check that conda smoke tests load the installed Runner.
- Preserve Unicode line separators inside barcode text. Report malformed protocol fields as `DecodeError`.
- Allow a local Runner to work without a writable cache. A failed replacement download preserves the existing cache entry.

1.2.2 (17 July 2026)
- Restore automatic Runner downloads with newly versioned immutable release coordinates
- Rebuild the canonical ZXing 3.5.4 Runner and publish synchronized Python and conda metadata
- Reorganize the English and Chinese README files and add versioned Sphinx documentation for Read the Docs

1.2.1 (17 July 2026)
- Upgrade the bundled Jackson Databind runtime to 2.18.9 to address two high- and two medium-severity security advisories
- Add an OpenCV webcam demonstration that periodically samples frames through the existing one-shot `decode_array()` API

1.2.0 (16 July 2026)
- Replace ZXing's prose-oriented CLI with a versioned pyzxing JSONL Runner built on ZXing 3.5.4
- Preserve the existing byte-valued result fields while adding text, raw bytes, byte segments, metadata, numeric points, and orientation source
- Add `multi`, `try_harder`, `pure_barcode`, `character_set`, and `possible_formats` decode hints
- Preserve binary QR BYTE segments as Base64 across the Java/Python boundary instead of reconstructing them from decoded text
- Normalize public orientation to clockwise image rotation, preserve raw ZXing correction orientation in metadata, and derive QR orientation only from ordered finder points when reliable
- Fix URI handling for paths containing non-ASCII text, spaces, `%`, or `#`
- Invoke Java without a shell and add explicit timeout/runtime errors
- Publish a pyzxing-owned Runner JAR, checksum, and source commit before PyPI artifacts, and coordinate verified concurrent cache writes
- Return one flat barcode-result list for both single-file and glob decoding
- Isolate tests from user cache directories and add security/runtime regressions
- Document binary/orientation semantics, PyInstaller bundling, decode-only scope, and format-support boundaries
- Add synchronized package/Runner/ZXing/conda metadata gates and a provenance-first workflow that publishes only a verified draft Release
- Package the checksum-pinned canonical Runner in the conda recipe and require a real decode during conda testing
- Keep `decode_array()` as a one-shot API; a persistent JVM remains a separate performance optimization
- Modernize Python 3.8-3.14, PyPI Trusted Publishing, GitHub Release, and conda-forge workflows

dev (17 Jan 2022)
- Use navdeep-G/setup.py as template

1.0.2 (9 Jan 2022)
- Using poetry to manage project and change structure
- Support blank in path

1.0.1 (18 April 2021)
- Fix jar preparation and add test case

1.0.0 (12 April 2021)
- Better decoding performance

0.3.5 (6 March 2021)
- Support decoding qrcode with bytes format content
- Support passing array into BarCodeReader

0.3.4 (2 March 2021)
- add points information in result

0.3.3 (29 Nov 2020)
- Update result parser
- support using absolute path

0.3.1 (28 July 2020)
- Add command line runner
- Fix download link
- Optimize cache logic

0.3 (31 May 2020)
- Support read multiple barcodes in a picture
- Scan multiple files in parallel
- Fix Linux runtime error

0.2 (29 May 2020)
- Parse raw output into structured result
- Enable using pre-compiled jar file

0.1 (28 May 2020)
- Initial release
