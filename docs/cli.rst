Command line
============

After :doc:`installation`, run examples with repository paths from the
extracted `v1.4.0 source ZIP <https://github.com/ChenjieXu/pyzxing/archive/refs/tags/v1.4.0.zip>`_.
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

Verify a staged release (1.4 or later)
--------------------------------------

When staging an offline deployment, require an exact match with the
Runner digest embedded in the installed Python package.

.. code-block:: console

   python -m pyzxing doctor --require-release --jar-path runner.jar --json

This checks the selected file without running it or using the network.
A different build or a development package without a published checksum
returns exit code 1. Omit the flag when intentionally testing a custom
build. For the 1.3.0 CLI, follow the manual hash check in
:doc:`deployment`.

.. _diagnose:

Compare read settings offline
-----------------------------

Use pyzxing 1.4 or later. Prepare a trusted local Runner first, either
with the source build in :doc:`installation`, a previous decode, or
``--jar-path``. Unlike ``doctor``, this command **executes** the local
Runner. It never downloads one. Use a single file up to 50 MiB.
The command takes one snapshot of the encoded image and sends it to
one Java session for all profiles. No OpenCV installation is required.

Save :download:`gs1.png <../tests/resources/data-matrix/gs1.png>` (GS1 Data Matrix)
and :download:`4598.png <../tests/resources/issue-38/4598.png>` (small QR)
in the working directory.

.. code-block:: console

   python -m pyzxing diagnose gs1.png --format DATA_MATRIX --json
   python -m pyzxing diagnose 4598.png --format QR_CODE

In the first example, the default result includes these counts.

.. code-block:: json

   {"profile": "default", "formats": {"DATA_MATRIX": 1},
    "identifiers": {"]d2": 1}, "leading_gs": 1, "internal_gs": 1,
    "same_as_default": true}

* ``default`` runs an unrestricted multi-code read.
* ``filtered`` runs a multi-code read only when you supply ``--format``.
* ``single`` applies ``--single``. It keeps any requested format filter.
* ``pure`` adds ``--pure-barcode`` to the single read. Use it only for
  clean, isolated symbols. A different result does not establish why a
  read failed or whether the new value is correct.

In the second example only ``pure`` finds a QR code. Check against a known
label with ``decode`` before changing a production setting. If a filter
misses a default hit, check the format list first. If every profile
misses, test a known sample and inspect focus, glare and the margins.

``formats`` and ``identifiers`` count reported formats and available
three-character symbology identifiers. The two GS fields count **records**
containing ASCII 29 at the start or anywhere after the first character.
A single record can contribute to both. ZXing 3.6.0 returns a leading GS
on this GS1 Data Matrix sample. Other readers may omit it. These clues
do not validate GS1 data. The original decoded text stays unchanged.

``same_as_default`` compares (format, text) pairs including duplicates,
ignoring order, positions, raw bytes and metadata. Two empty reads also
match. The report excludes paths, label text, image hashes and positions.
Review counts and identifiers before sharing. Shell history may still
contain the input path.

Exit 0 means **any** profile read a code, including the unfiltered
default. Exit 3 means none did. Exit 1 indicates a file, Runner or
comparison error, with no partial report. Exit 2 indicates invalid
command syntax.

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
