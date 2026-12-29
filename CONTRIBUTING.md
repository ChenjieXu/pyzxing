# Contributing to pyzxing

A small test case is often the fastest way to improve a decoder. You can also
help by correcting an example, documenting an installation problem, or
checking a fix against a different platform.

## Report a problem

[Search existing issues](https://github.com/ChenjieXu/pyzxing/issues) first.
If you suspect a vulnerability, follow the [private reporting guide](SECURITY.md).

For a decoding issue, include the exact Python call or CLI command, the barcode
format, the expected value, and what you observed. A result with only
`filename` means no barcode was found. If an exception occurred, include its
class and `code` when available.

Prefer a synthetic image that still reproduces the problem. A visible barcode
can reveal its contents even when the printed text is covered. Use a test
payload and check that you can share the image. If the image must stay private,
describe its dimensions and the steps used to generate or resize it.

## Make a change

From the repository root, use a virtual environment and JDK 17. Build the
Runner from the same checkout before running integration tests.

```sh
python -m pip install -e ".[dev]"
./mvnw -f java-runner/pom.xml clean verify
python -m pyzxing doctor
python -m pyzxing decode src/resources/qrcode.png --format QR_CODE
```

In Windows PowerShell use `.\mvnw.cmd` in place of `./mvnw`.

Start with the smallest check that reproduces the issue.

| Change | Focused check |
| --- | --- |
| Reader options, errors or JSONL parsing | `python -m pytest -q tests/test_reader_runtime.py` |
| Repeated scans and session cleanup | `python -m pytest -q tests/test_session.py` |
| Image or metadata regression | `python -m pytest -q tests/test_issue_regressions.py` |
| Java decoding or session framing | Rebuild with the Maven command above and run the corresponding Python test |
| Documentation | Follow the [Sphinx build instructions](docs/development.rst#documentation) |

For a bug fix, show that the regression test fails before the fix and passes
afterward. For a speed improvement, report the fixture, hints, hardware and
sample count. Measure JVM startup separately from repeated scans.

## Open a pull request

Keep the change focused and describe what users will notice. Run the relevant
[development checks](docs/development.rst) and list any checks you could not
run. When the public API changes, update the English and Chinese examples
together. Keep release artifact changes separate from routine fixes. See
[RELEASING.md](RELEASING.md) for the publication process.
