Development
===========

Build from a checkout
---------------------

Use a virtual environment and JDK 17. From the repository root, install the
editable package and build the Java Runner with the checked-in Maven wrapper.

.. code-block:: console

   python -m pip install -e ".[dev]"
   ./mvnw -f java-runner/pom.xml clean verify
   python -m pyzxing doctor
   python -m pyzxing decode src/resources/qrcode.png --format QR_CODE

In Windows PowerShell replace ``./mvnw`` with ``.\mvnw.cmd``. The first Maven
build needs network access for the wrapper and dependencies. The doctor command
checks the local setup offline. The decode command exercises the Python and
Java code together.

The 1.3.0 development tree uses ZXing 3.6.0. Build the Runner locally until
the matching release asset is available. The published v1.2.2 Runner supports
one-shot decoding only.

Run the checks
--------------

.. code-block:: console

   python scripts/verify_version_sync.py --allow-placeholders
   python -m pytest tests/ -q
   python -m ruff check .
   git diff --check

Integration tests use the Maven output unless ``PYZXING_TEST_JAR`` points to
a different JAR. To compare one-shot behavior against a legacy Runner, set
that variable to the older JAR and ``PYZXING_SESSION_JAR`` to the new one.
These variables select test fixtures. For application code pass ``jar_path``
to ``BarCodeReader``.

See the `contribution guide <https://github.com/ChenjieXu/pyzxing/blob/master/CONTRIBUTING.md>`_
for focused tests and guidance on sharing barcode fixtures.

Reproduce decoding regressions
------------------------------

The replay script checks the GB18030 sample from issue #34 and the 192 QR
values from issue #38. Use the JAR from your local build. The second command
compares the candidate against the recorded evidence before promotion.

.. code-block:: console

   python scripts/replay_regressions.py --jar java-runner/target/pyzxing-runner-1.3.0-zxing-3.6.0.jar
   python scripts/verify_release_evidence.py --allow-unfinalized-runner --jar java-runner/target/pyzxing-runner-1.3.0-zxing-3.6.0.jar

If the results change, review the differences before using
``replay_regressions.py --write`` with the same JAR. Preserve v1.2.2 evidence.
To validate historical reports offline, run
``python scripts/verify_release_evidence.py --historical``. Add
``--jar /path/to/old-runner.jar`` to verify the original binary as well.

Session wire format
-------------------

Pass ``--session`` as the only argument after the JAR filename. The Runner
writes ``PYZXING/1`` followed by LF. All lengths and status codes are four-byte
big-endian integers. A request consists of a header length, a UTF-8 JSON header
(up to 64 KiB), then exactly ``size`` payload bytes (up to 50 MiB).

A file request has no payload.

.. code-block:: json

   {"args":["file:///tmp/example.png","--multi"],"size":0}

For encoded images use ``memory:///image`` and a positive size. For raw
pixels include integer ``width``, ``height`` and ``channels`` (1 for grayscale
or 3 for RGB). The following header describes a two-pixel RGB row followed by
six bytes of data.

.. code-block:: json

   {"args":["memory:///image"],"size":6,"width":2,"height":1,"channels":3}

A response consists of the one-shot exit code, the JSONL byte length and
that many bytes of schema v1 JSONL. The Python client accepts responses
up to 16 MiB. Close stdin at a frame boundary for a clean exit.

Documentation
-------------

The documentation build uses Python 3.12. In an editable checkout run

.. code-block:: console

   python -m pip install -r docs/requirements.txt
   python -m sphinx -W --keep-going -b html docs docs/_build/html

Open ``docs/_build/html/index.html`` to review the result. Warnings fail the
build locally, in GitHub Actions and on Read the Docs.

Release checks
--------------

Before promotion, the development check allows a pending Runner checksum and
source commit. For publication, use strict verification and compare the
promoted JAR with its release evidence. Replace the example path with the
verified asset path.

.. code-block:: console

   python scripts/verify_version_sync.py
   python scripts/verify_release_evidence.py --jar /path/to/promoted-runner.jar
   python -m build
   python -m twine check dist/*

The
`release guide <https://github.com/ChenjieXu/pyzxing/blob/master/RELEASING.md>`_
describes reproducible builds, artifact promotion and publication.
