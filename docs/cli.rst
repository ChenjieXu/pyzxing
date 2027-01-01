Command line
============

After :doc:`installation`, run these examples from the source root.
Running the module with ``python -m`` uses the same Python environment as your application.

Check the local setup
---------------------

.. code-block:: console

   python -m pyzxing doctor
   python -m pyzxing doctor --json

The doctor runs ``java -version`` and inspects the local JAR without
downloading or launching it. Use ``--jar-path`` to select a particular
build. Exit code 0 means the local checks passed. Exit code 1 indicates
a setup problem. Check ``session`` in the report before using ``--session``.
A legacy Runner can pass the setup checks and support only one-shot calls.

Before the first decode or session, the Runner may be missing. Run the
:doc:`quickstart` sample with network access to download and verify it,
then run the doctor again.

Verify a staged release (development version)
---------------------------------------------

When staging an offline deployment, require an exact match with the
Runner digest embedded in the installed Python package.

.. code-block:: console

   python -m pyzxing doctor --require-release --jar-path runner.jar --json

This checks the selected file without running it or using the network.
A different build or a development package without a published checksum
returns exit code 1. Omit the flag when intentionally testing a custom
build. For the released 1.3.0 CLI, follow the manual hash check in
:doc:`deployment`.

Read files
----------

.. code-block:: console

   python -m pyzxing decode src/resources/code39.png
   python -m pyzxing decode "src/resources/code*.png" --session
   python -m pyzxing decode src/resources/qrcode.png --format QR_CODE --single --json

The first command prints ``TEST-SHEET``. The second reuses a JVM for the
matched files. Quote globs so pyzxing receives the pattern intact.
By default the CLI writes parsed text in UTF-8, including when piping to
another process or redirecting to a file. Use ``--json`` for a JSON array
of records with a ``status`` field. A mixed batch can contain both ``ok``
and ``not_found`` records. Binary fields use ``raw_bytes_base64`` and
``byte_segments_base64``. The CLI writes errors to standard error.

To read either a QR code or a Data Matrix, use ``--format QR_CODE,DATA_MATRIX``.
Pass ``--character-set GB18030`` if you know that an undeclared payload
uses that encoding. This option controls how ZXing interprets the barcode
payload. Redirected text output remains UTF-8.

For a clean QR image with an intact white margin, try the optional retry.

.. code-block:: console

   python -m pyzxing decode tests/resources/issue-38/4598.png --format QR_CODE --auto-retry

The sample prints ``4598``. Use ``--pure-barcode`` instead if you know in
advance that the image is an isolated symbol. See :doc:`usage` for the
trade-offs. Use ``python -m pyzxing decode --help`` to list all options.

Exit codes for decode
---------------------

.. list-table::
   :header-rows: 1
   :widths: 15 85

   * - Code
     - Meaning
   * - 0
     - At least one barcode was found.
   * - 1
     - An input or runtime error prevented decoding.
   * - 2
     - Argument parsing failed, for example due to an unknown flag.
   * - 3
     - All inputs were read but none yielded a barcode.

For example, ``python -m pyzxing decode src/resources/ou.jpg`` returns 3.
A missing path returns 1. Check the exit code as well as the output when
using the command in a script.
