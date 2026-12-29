Quick start
===========

Decode a Code 39 label
----------------------

After :doc:`installation`, save :download:`code39.png <../src/resources/code39.png>`
in your working directory. From a source checkout, the example will find
the same sample under ``src/resources``.

.. code-block:: python

   from pathlib import Path
   from pyzxing import BarCodeReader

   reader = BarCodeReader()
   sample = Path("src/resources/code39.png")
   for item in reader.decode(sample if sample.exists() else "code39.png"):
       if "text" in item:
           print(item["format"].decode("ascii"), item["text"])
       else:
           print("No barcode found")

Expected output
~~~~~~~~~~~~~~~

.. code-block:: text

   CODE_39 TEST-SHEET

The ``format`` field contains bytes. The ``text`` field is already a Python
string. For a QR code, replace the sample path with your PNG or JPEG path.

Read seven labels in one photo
------------------------------

From the root of the 1.3 preview, run the :doc:`CLI <cli>` on the sample photo.

.. code-block:: console

   python -m pyzxing decode src/resources/multibarcodes.jpg --json

Each of the seven Code 39 labels returns two ``points``. The lines below
connect those points. The values on the right follow their positions in
the photo. The decoder can return them in a different order.

.. image:: _static/scan-example.svg
   :alt: Seven Code 39 labels with their decoded values from top to bottom.

Handle a miss
-------------

A readable image can contain zero barcodes. Try :download:`ou.jpg <../src/resources/ou.jpg>`
to exercise this case. The list contains one dictionary with only
``filename``. Testing whether the list is nonempty would give the wrong answer.

.. code-block:: python

   from pathlib import Path
   from pyzxing import BarCodeReader

   image = Path("src/resources/ou.jpg")
   rows = BarCodeReader().decode(image if image.exists() else "ou.jpg")
   assert len(rows) == 1 and set(rows[0]) == {"filename"}

A missing file raises ``FileNotFoundError``. A corrupt image raises
``DecodeError``. See :doc:`troubleshooting` to distinguish those cases.

Read multiple files
-------------------

Run this example at the source root. The glob matches two sample files.

.. code-block:: python

   from pyzxing import BarCodeReader

   for item in BarCodeReader().decode("src/resources/code*.png"):
       print(item.get("text", "No barcode found"))

.. code-block:: text

   8101054321120021123456
   TEST-SHEET

The reader sorts paths before decoding. Each barcode contributes one
dictionary, so a single image can add more than one entry. Use ``filename``
to group results by input. See :doc:`usage` for hints and :doc:`results`
for all returned fields.
