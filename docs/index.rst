Read barcodes with pyzxing
==========================

Use Python to read QR Code, Data Matrix, PDF417, Aztec and common linear
barcodes with `ZXing <https://github.com/zxing/zxing>`_. The Java Runner
decodes images locally and returns text, byte segments and positions.

.. note::

   **pyzxing 1.3.0** uses ZXing 3.6.0 and requires Java 17 or newer.
   After :doc:`installation`, the first decode or session start downloads
   and verifies the matching Runner automatically if needed.

.. code-block:: python

   from pyzxing import BarCodeReader

   for row in BarCodeReader().decode("src/resources/code39.png"):
       print(row.get("text", "No barcode found"))

Where to start
--------------

* **Read one image.** :doc:`quickstart` includes a sample barcode and its
  expected output.
* **Scan a folder or video frames.** :doc:`usage` compares one-shot decoding
  with a persistent JVM and explains the decode hints.
* **Interpret a result.** :doc:`results` covers empty results, binary payloads
  and orientation.
* **Run offline.** :doc:`deployment` shows how to select a local JAR and
  package it with an application.

.. toctree::
   :maxdepth: 2
   :caption: User guide

   installation
   quickstart
   cli
   usage
   results
   deployment
   troubleshooting

.. toctree::
   :maxdepth: 2
   :caption: Reference

   api
   benchmarks
   development

Project resources
-----------------

* `Stable manual for the published package <https://pyzxing.readthedocs.io/en/stable/>`_
* `Legacy graphical reader <https://chenjiexu.github.io/pyzxing-GUI/>`_
* `All project guides <https://chenjiexu.github.io/docs/en/>`_
* `Source code <https://github.com/ChenjieXu/pyzxing>`_
* `中文指南 <https://github.com/ChenjieXu/pyzxing/blob/master/README_CN.md>`_
* `Issue tracker <https://github.com/ChenjieXu/pyzxing/issues>`_
* `Release notes <https://github.com/ChenjieXu/pyzxing/blob/master/CHANGELOG.md>`_
* `PyPI package <https://pypi.org/project/pyzxing/>`_
* `conda-forge package <https://anaconda.org/conda-forge/pyzxing>`_
