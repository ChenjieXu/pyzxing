Measure speed and recognition
=============================

A one-shot call includes JVM startup. A session spreads that cost over many
requests. Choose a measurement that matches how your application handles
images.

Time repeated scans
-------------------

Run from the source root after :doc:`building the Runner <development>`.

.. code-block:: console

   python -m scripts.benchmark --starts 10 --runs 100 > timings.json

The script verifies each result against the repository's QR fixture. It
measures ten fresh processes per startup case, then warms both input methods
five times each in a shared session. The output includes raw samples, the
median, the nearest-rank 95th percentile and SHA-256 digests of the input
and Runner. The bytes case excludes loading the file into memory.

These timings come from a pre-release build of pyzxing 1.3.0 on macOS
arm64, Python 3.12.11 and OpenJDK 17. The test used
a single 404 × 404 PNG, with ``multi=False`` and ``possible_formats=["QR_CODE"]``.

.. list-table::
   :header-rows: 1

   * - Operation
     - Median (ms)
     - P95 (ms)
   * - One-shot file
     - 185.02
     - 230.87
   * - Open session, decode one file and close
     - 246.25
     - 409.41
   * - File in a warm session
     - 2.50
     - 6.82
   * - PNG bytes in a warm session
     - 1.50
     - 2.09

Opening a session per frame loses the startup benefit. Keep one session
open for a series of frames. Repeated reads of one image can benefit from
OS caching. Measure your own inputs, including misses, before sizing a
camera pipeline.

Compare file batches
--------------------

Use a dedicated directory containing only the images to test, with a
verified local Runner. Choose mixed inputs, including a photo with
multiple labels and an image with no barcode. This example compares
the complete records in order, including misses. It times startup and
shutdown on each batch, with one unmeasured pass before six timed runs.

.. code-block:: python

   from pathlib import Path
   from statistics import median
   from time import perf_counter
   from pyzxing import BarCodeReader

   reader = BarCodeReader(jar_path="runner.jar")
   folder = Path("labels")
   files = sorted(folder.iterdir())
   if len(files) < 4 or not all(p.is_file() and not p.name.startswith(".") for p in files):
       raise ValueError("Provide at least four images without hidden or nested files")

   def separate():
       return [row for path in files for row in reader.decode(path)]

   def batch():
       return reader.decode(folder / "*")

   def session():
       with reader.session() as stream:
           return stream.decode(folder / "*")

   methods = [separate, batch, session]
   expected = separate()
   for method in methods[1:]:
       if method() != expected:
           raise ValueError(method.__name__)
   times = {method: [] for method in methods}
   for _ in range(6):
       for method in methods:
           start = perf_counter()
           rows = method()
           times[method].append(perf_counter() - start)
           if rows != expected:
               raise ValueError(method.__name__)
       methods.append(methods.pop(0))
   for method, values in times.items():
       print(method.__name__, round(1000 * median(values), 1), "ms per batch")

The glob calls include file discovery. The loop uses a prepared list.
All methods use default decode hints. Equal results here establish
agreement between transports, not accuracy against ground truth.
Measure process memory separately so sampling does not distort timings.

Reproduce small QR results
--------------------------

The corpus for `issue #38 <https://github.com/ChenjieXu/pyzxing/issues/38>`_
contains 192 reconstructed 88 × 88 QR images. The generator and input values
are recorded in the historical report. Sixteen retained PNG fixtures matched
the regenerated files byte for byte. The replay reads fixed grayscale pixels
so a different OpenCV version cannot change the resize operation.

.. list-table::
   :header-rows: 1

   * - Decode settings
     - ZXing 3.5.4
     - ZXing 3.6.0
   * - pyzxing defaults
     - 23 / 192
     - 178 / 192
   * - Pure barcode, single symbol
     - 192 / 192
     - 192 / 192
   * - Default search with opt-in retry
     - Unavailable
     - 192 / 192

The 1.3.0 pre-release build recovered 14 additional images with ``auto_retry=True``.
All examples in this specific set contain a known clean symbol. They do
not measure false positives on blank images, photographs or multiple codes.
See :doc:`development` for the offline replay and :doc:`usage` for when to
choose the retry.

Compare decoders
----------------

From a source checkout, use a separate environment with NumPy and OpenCV.
The optional comparison also needs the Python packages ``zxing-cpp`` and
``pyzbar`` and the native ZBar library. These are evaluation tools, outside
the runtime dependencies of pyzxing.

.. code-block:: console

   python -m scripts.evaluate --output local.json
   python -m scripts.evaluate --compare --repeats 5 --output comparison.json

The comparison used a pre-release build of pyzxing 1.3.0, Python 3.12.11,
NumPy 2.6.0, OpenCV 5.1.0,
zxing-cpp 3.2.3 and pyzbar 0.1.9 with ZBar 0.23.95. Each cell counts
images whose decoded strings matched all expected strings exactly, including
duplicates. Result order is irrelevant. A dash means the configuration was
not evaluated on that group.

.. list-table::
   :header-rows: 1

   * - Images
     - pyzxing
     - QR retry
     - zxing-cpp
     - pyzbar
     - OpenCV QR
   * - Small QR (192)
     - 178
     - 192
     - 192
     - 192
     - 191
   * - QR variants (30)
     - 19
     - 25
     - 26
     - 26
     - 22
   * - Code 39 and Code 128 (12)
     - 8
     - —
     - 8
     - 8
     - —
   * - Data Matrix and PDF417 (12)
     - 6
     - —
     - 8
     - —
     - —
   * - Seven-code photo (1)
     - 1
     - —
     - 1
     - 1
     - —
   * - Negative controls (5)
     - 5
     - 5
     - 5
     - 5
     - —

The QR groups use QR-only searches for single-code inputs. Other groups use
multi-format readers. The variants include the baseline, blur, reduced
contrast, 13° rotation, a simulated glare band and a central white patch.
The QR variants use four enlarged symbols from the small set and one dense
QR. The three flat fields, synthetic noise and stripes test spurious reads.
One photograph and these generated variants cannot establish a field error rate.

**One wrong read matters.** In the linear group, pyzxing interpreted a tilted
Code 128 as UPC-E. Restricting ``possible_formats`` to ``CODE_39,CODE_128``
eliminated the extra result. The image still counted as a miss. Compare
``missed`` and ``extra`` alongside the exact image count.

Every engine receives the same grayscale pixels. Each group starts with
three unmeasured calls per engine, then rotates engine order across images.
The report includes each timed call, including misses. Timings include
Python calls and, for pyzxing, transfer to a warm JVM. They exclude file
loading, image preparation, startup and scoring. Codecs expose different
search strategies, so use the raw data for the workload you actually run.

Check low contrast
------------------

.. code-block:: console

   python -m scripts.evaluate --contrast --repeats 1 --output contrast.json

This mode needs NumPy and the Runner. It excludes the four small symbols
used in the QR variants. The other 188 symbols are enlarged to 176 × 176,
then mapped to gray levels 30–84, 117–162 and 186–246. The first pass
read 183 of 564. Retrying missed images with a global threshold and a
single pure QR search read all 564. These are simulated lighting conditions
on 188 source images.

Measure your own images
-----------------------

Create a UTF-8 file called ``labels.json`` beside your images. Use an empty
list for a negative example. Preserve spaces and leading zeros in labels.

.. code-block:: json

   [
     {"path": "line1.png", "expected": ["00123", "00789"]},
     {"path": "empty.png", "expected": []}
   ]

.. code-block:: console

   python -m scripts.evaluate --manifest labels.json --output field.json

Paths are relative to the manifest. Field mode runs the standard multi-code
reader. Adding ``--compare`` also runs zxing-cpp and pyzbar, so choose
formats and text encodings supported by all three. The field report uses
one-based row numbers and omits file paths, predictions and labels.
A run stops if a decoder raises an exception or returns inconsistent
strings across repeats. Choose a new output name for each run.
