Result schema
=============

All Python decode methods return a flat list of dictionaries. Each detected
barcode has its own entry. A readable image with no barcode contributes
one entry containing only ``filename``. To select the barcodes, use
``[row for row in rows if "text" in row]``.

The :doc:`CLI <cli>` represents the same distinction with ``status`` values
``ok`` and ``not_found`` in JSON output.

Text and identification
-----------------------

``filename`` (``bytes``)
   Absolute file URI encoded as UTF-8 bytes, or ``b"memory:///image"`` for
   in-memory session inputs. A URI can contain percent-encoded characters.

``format`` (``bytes``)
   Barcode format, for example ``b"QR_CODE"`` or ``b"CODE_39"``.

``type`` (``bytes``)
   Parsed-result type, such as ``b"TEXT"``.

``text`` and ``parsed_text`` (``str``)
   The decoded text and ZXing's display representation of the parsed result.
   For the Code 39 sample, both contain ``"TEST-SHEET"``.

``raw`` and ``parsed`` (``bytes``)
   Legacy UTF-8 encodings of ``text`` and ``parsed_text``.

Binary data
-----------

``raw_bytes`` (``bytes | None``)
   Bytes exposed by the ZXing decoder. Depending on the format, these
   can include codewords and padding. Some formats return ``None``.

``num_bits`` (``int``)
   Number of valid bits reported by ZXing.

``byte_segments`` (``list[bytes]``)
   Original byte-mode segments reported by ZXing, in order. For a QR
   payload stored in byte mode, read these segments directly. Symbols
   using only numeric or alphanumeric mode can have an empty list.

For example, the included GB18030 fixture encodes Chinese text without
an explicit character set. Run this from the source root.

.. code-block:: python

   from pyzxing import BarCodeReader

   image = "java-runner/src/test/resources/fixtures/gb18030/gb18030-byte-no-eci.png"
   rows = BarCodeReader().decode(image, character_set="GB18030", multi=False)
   for item in rows:
       if "text" in item:
           print(item["text"])
           for segment in item["byte_segments"]:
               print(segment.hex())

.. code-block:: text

   生产许可证号：测试-123
   c9fab2fad0edbfc9d6a4bac5a3bab2e2cad42d313233

Geometry and metadata
---------------------

``points`` (``list[tuple[float, float]]``)
   Image coordinates in ``(x, y)`` order. These are format-specific result
   points. A QR code may have three finder points, and a pure decode
   can have none.

``orientation`` (``0 | 90 | 180 | 270 | None``)
   Clockwise image rotation in degrees. ``None`` means no reliable value
   was available.

``orientation_source`` (``str``)
   ``metadata``, ``derived`` or ``unavailable``.

``metadata`` (``dict``)
   Optional fields such as ``error_correction_level`` and ``errors_corrected``.
   The orientation here preserves ZXing's own correction value, which
   can differ from the normalized image rotation. A successful automatic
   QR retry adds ``pure_qr_retry=True`` in the 1.3 preview.
