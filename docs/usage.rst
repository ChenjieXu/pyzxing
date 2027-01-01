Usage
=====

Files and globs
---------------

Use ``reader.decode()`` to scan one image or a set of files. Each file
runs in its own Java process. The examples on this page use files from
the source root.

.. code-block:: python

   from pyzxing import BarCodeReader

   reader = BarCodeReader(timeout=10, max_workers=2)
   for item in reader.decode("src/resources/code*.png"):
       print(item["filename"].decode(), item.get("text", "No barcode found"))

Paths expand ``~`` and support glob patterns. The reader checks the size
of every match before starting the batch and returns a flat list sorted
by input path. Four or more matches can run in parallel, with at most
four workers by default. Use ``max_workers=1`` for sequential processing.
If a file fails, the call raises an exception. To handle failures
individually, pass one path per call and catch exceptions inside the loop.

In the current source an existing file takes precedence over glob syntax.
For example, if both ``scan[1].png`` and ``scan1.png`` exist, passing
``scan[1].png`` reads the first file. Globs skip directories. An existing directory prefix is literal, so
``batch[1]/scan[12].png`` can match ``scan1.png`` and ``scan2.png`` in
the folder named ``batch[1]``. On 1.3.0,
use ``glob.escape(str(path))`` for a literal filename containing brackets.

Choose a batch strategy
-----------------------

.. list-table::
   :header-rows: 1

   * - Goal
     - Call
     - Cost or trade-off
   * - Handle errors separately
     - Loop over ``reader.decode(path)``
     - One JVM per file, one running at a time.
   * - Overlap independent files
     - ``reader.decode("labels/*.png")``
     - For four or more files, up to four JVMs at once by default.
       Reduce ``max_workers`` to limit concurrency.
   * - Reuse a single JVM
     - ``stream.decode("labels/*.png")`` inside ``reader.session()``
     - One process handles files in sequence. Startup is paid once.

Both glob calls return a flat list in sorted path order. A single photo
may contribute several records, so group by ``filename`` rather than
pairing files and results with ``zip``. If a glob raises an exception,
the partial list is unavailable. To retain completed results while
reusing a JVM, process one path per call inside a single session.
See :doc:`benchmarks` to compare with your own workload.

Decode hints
------------

These keyword arguments apply to file, byte and array inputs. Hints apply
only to the current call, including when the JVM is reused.

``multi=True``
   Search for multiple barcodes in each image. Set it to ``False`` when
   one result per image is enough.

``try_harder=True``
   Ask ZXing to spend more effort locating symbols. Test both settings
   with typical inputs when optimizing latency.

``possible_formats=None``
   Limit the search to known ZXing format names. Pass a list such as
   ``["QR_CODE", "DATA_MATRIX"]`` or a comma-separated string.
   Other names include ``PDF_417``, ``AZTEC``, ``CODE_128`` and ``EAN_13``.
   For a production line with a fixed set of labels, restrict the formats
   and check the expected payload length or check digit in your application.
   See the tilted Code 128 example in :doc:`benchmarks`.

``character_set=None``
   Supply a charset for text when the symbol has no encoding declaration.
   See :doc:`results` for a GB18030 example.

``pure_barcode=False``
   Set to ``True`` for a clean, upright symbol with a clear margin and
   no surrounding scene. This mode may return no points or orientation.

``auto_retry=False`` (added in 1.3)
   After a miss, try once more as a single pure QR code. The retry uses
   a global threshold on the same pixels. This can help with low contrast
   under even lighting. A success or an exception skips the retry.

Recover a small QR code
-----------------------

This example uses a generated QR code from
`issue #38 <https://github.com/ChenjieXu/pyzxing/issues/38>`_.
The ordinary pass misses this 88 × 88 image. Retry recovers its payload.

.. code-block:: python

   from pyzxing import BarCodeReader

   rows = BarCodeReader().decode(
       "tests/resources/issue-38/4598.png",
       possible_formats=["QR_CODE"],
       auto_retry=True,
   )
   for item in rows:
       if "text" in item:
           print(item["text"], item["metadata"].get("pure_qr_retry", False))

.. code-block:: text

   4598 True

Use retry when your inputs can contain isolated QR codes on a clean
background. Leave it disabled for general camera scenes or when you
need all codes in a frame. Combining retry with ``pure_barcode=True``
or a format filter excluding ``QR_CODE`` raises ``ValueError``.

Persistent sessions
-------------------

Use ``reader.session()`` to start one JVM for a sequence of requests.
The context manager closes it on exit, even when the application
raises an exception. Keep the loop inside the context.

.. code-block:: python

   from pathlib import Path
   from pyzxing import BarCodeReader

   reader = BarCodeReader(timeout=5)
   with reader.session() as stream:
       for image in sorted(Path("src/resources").glob("code*.png")):
           rows = stream.decode_bytes(image.read_bytes())
           print(image.name, [item["text"] for item in rows if "text" in item])

.. code-block:: text

   code128.png ['8101054321120021123456']
   code39.png ['TEST-SHEET']

Use ``stream.decode(path)`` for file paths and globs. Pass an encoded PNG
or JPEG to ``stream.decode_bytes()``. In-memory results use the same
``b"memory:///image"`` identifier for every request. Keep your own frame ID
or filename alongside the result if you need to distinguish inputs.

A session handles one request at a time, regardless of ``max_workers``.
The timeout applies separately to startup and to each exchange after
acquiring the session lock. A broken pipe, malformed response or timeout
closes the session. A structured Runner error such as ``INVALID_IMAGE``
leaves the session usable.

NumPy arrays
------------

Use ``stream.decode_array(frame)`` for raw pixels in a session. It accepts
uint8 grayscale ``(H, W)`` or RGB ``(H, W, 3)`` NumPy arrays and needs no
temporary PNG. The 50 MiB limit applies to the uncompressed pixels. Keep
the buffer unchanged until the call returns.

If your application already uses OpenCV, convert BGR to RGB as shown below.
OpenCV is used here only to load the example image.

.. code-block:: python

   import cv2
   from pyzxing import BarCodeReader

   bgr = cv2.imread("src/resources/code39.png")
   if bgr is None:
       raise FileNotFoundError("src/resources/code39.png")
   rgb = bgr[:, :, ::-1]
   with BarCodeReader().session() as stream:
       rows = stream.decode_array(rgb)
       print([item["text"] for item in rows if "text" in item])

For one-shot decoding, ``reader.decode_array(rgb)`` accepts RGB or grayscale
input. This method uses OpenCV to write a temporary PNG and removes it on
both success and failure. See :doc:`installation` for the OpenCV command.

Errors and timeouts
-------------------

The default timeout is 30 seconds. Set ``BarCodeReader(timeout=5)`` to
choose a shorter limit. Distinguish an image with no barcode from an
error by checking for ``text`` in each record.

.. code-block:: python

   from pathlib import Path
   from pyzxing import BarCodeReader, DecodeError, DecodeTimeoutError

   reader = BarCodeReader(timeout=5)
   for path in sorted(Path("src/resources").glob("*.jpg")):
       try:
           rows = reader.decode(path)
       except DecodeTimeoutError:
           print(path.name, "timeout")
       except DecodeError as exc:
           print(path.name, exc.code or str(exc))
       else:
           print(path.name, [item["text"] for item in rows if "text" in item])

See :doc:`troubleshooting` for installation and input errors.
