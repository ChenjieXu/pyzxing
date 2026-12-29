# Reporting a vulnerability

Keep suspected vulnerabilities out of public issues, pull requests and
discussions. This includes unexpected command execution, a bypass of Runner
verification, or a crafted input that can disrupt a service.

1. Open the repository's [Security tab](https://github.com/ChenjieXu/pyzxing/security).
   If **Report a vulnerability** is available, submit a private report there.
2. Otherwise, email the address in the `authors` field of the `[project]`
   table in [pyproject.toml](pyproject.toml). Use the subject
   `[pyzxing security] private report`.

Include the affected pyzxing version or commit, the Java version, how the
Runner was obtained, and a short description of the impact and conditions
needed to reproduce it. Use synthetic data. Omit credentials, production
barcodes and customer images. If a sensitive file is essential, arrange a
private transfer with the maintainer before sharing it.

For ordinary installation problems and incorrect barcode results, see
[Contributing](CONTRIBUTING.md#report-a-problem).
