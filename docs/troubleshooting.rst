Troubleshooting
===============

Start with the active environment
---------------------------------

Check which Python package and Java executable your application sees.

.. code-block:: console

   python -m pip show pyzxing
   java -version

In the 1.3 preview, run ``python -m pyzxing doctor --json`` in the same
environment. Its report includes the Java version, Runner source, ZXing
version and session support. A successful check inspects the setup. Confirm
decoding with the :doc:`quickstart` sample.

Java was not found
------------------

For ``JavaNotFoundError``, install Java 17 or newer and expose ``java``
on ``PATH``. Restart the terminal or application after changing its
environment. If Java is installed elsewhere, pass its executable path to
``BarCodeReader(java_command=...)``.

Runner unavailable or incompatible
----------------------------------

* **No published Runner.** Build the :doc:`1.3 preview <installation>`
  with JDK 17. A wheel alone does not contain the local Maven output.
* **Download failed.** For a published package, check GitHub Releases
  access and cache permissions. A verified local JAR also works offline.
* **Checksum mismatch.** Reinstall the matching release or obtain its
  published JAR and verify the checksum. See :doc:`deployment`.
* **No session handshake.** Check ``session`` in the doctor report.
  The v1.2.2 JAR handles one-shot calls only. Pair the preview Python
  package with the Runner from the same build.

No files found
--------------

A missing path or a glob with no matches raises ``FileNotFoundError``.
Check the application's current working directory. In the shell, quote
each glob so the CLI receives it intact.

.. code-block:: console

   python -m pyzxing decode "src/resources/code*.png"

An image returned only a filename
---------------------------------

This means the image was read and no barcode was found. Try a known sample
to verify your setup. Check the allowed formats, image focus, orientation
and the blank area around the symbol. For a clean, isolated QR code, try
the optional :doc:`QR retry <usage>` in the 1.3 preview.

If the Runner could not read the image at all, ``DecodeError.code`` may
be ``INVALID_IMAGE`` or ``INPUT_READ_FAILED``. Verify that the image is
readable and that its contents match a format supported by Java ImageIO.

Unexpected text or binary data
------------------------------

Use ``character_set`` when you know the original text encoding and the
code lacks an encoding declaration. For QR byte-mode payloads, inspect
``byte_segments`` directly. The :doc:`results` page shows an example.

OpenCV or array errors
----------------------

Install ``opencv-python`` for one-shot array decoding. For the preview
session, use a uint8 NumPy array with shape ``(height, width)`` or
``(height, width, 3)``. Supply RGB channels. Convert OpenCV BGR frames
with ``frame[:, :, ::-1]``.

Timeouts or large files
-----------------------

``DecodeTimeoutError`` means Java exceeded the configured timeout.
Set ``BarCodeReader(timeout=...)`` in seconds. A timed-out session must
be reopened. ``FileTooLargeError`` means the input exceeds the 50 MiB
limit. For a session array, check ``frame.nbytes``. If a compressed
image fits the limit, pass its bytes to ``stream.decode_bytes()``.

Reporting an issue
------------------

Include the exact call, the barcode format and the expected result.
Use a synthetic sample when the original barcode contains private data.
See the `contributing guide <https://github.com/ChenjieXu/pyzxing/blob/master/CONTRIBUTING.md>`_
for what to include. Follow the
`security policy <https://github.com/ChenjieXu/pyzxing/blob/master/SECURITY.md>`_
for sensitive reports.
