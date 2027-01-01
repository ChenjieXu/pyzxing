Installation
============

Use Python 3.8 through 3.14 on Linux, macOS or Windows. Each decode uses a
Java Runner, an executable JAR that includes the ZXing decoding libraries.

Published package
-----------------

Install Java 17 or newer, then install pyzxing in the Python environment
that runs your application.

.. code-block:: console

   java -version
   python -m pip install pyzxing==1.4.0
   python -m pyzxing --version

The first decode or session start automatically downloads the matching
Runner from `GitHub Releases <https://github.com/ChenjieXu/pyzxing/releases>`_
if one is not installed locally. The package verifies its SHA-256 before
caching it. See :doc:`deployment` for offline use.

Before the first decode, ``python -m pyzxing doctor --json`` may report
``Runner not cached`` and exit 1. Run the :doc:`quickstart` sample online,
then repeat the check and look for ``"ready": true``.

Conda environment
-----------------

The `conda-forge 1.3.0 build <https://anaconda.org/conda-forge/pyzxing/files>`_
requires Python 3.10 or newer and installs OpenJDK 17 or newer as a dependency.
For Python 3.8 or 3.9, or to use :ref:`diagnose`, install 1.4.0 with pip
in a separate environment.

.. code-block:: console

   conda create -n barcode -c conda-forge python=3.12 pyzxing=1.3.0
   conda activate barcode
   python -m pyzxing --version
   java -version

Activate the environment even when using its Python executable directly.
On macOS the OpenJDK activation script sets ``JAVA_HOME``. A system Java
executable may otherwise select a different runtime.

The conda-forge 1.3.0 package includes the Runner and a QR sample.
Check both from a directory outside the source checkout, without
downloading a test image or warming a cache.

.. code-block:: console

   python -m pyzxing doctor --json

Then run this in the same environment's Python interpreter.

.. code-block:: python

   import sys
   from pathlib import Path
   from pyzxing import BarCodeReader

   sample = Path(sys.prefix) / "share/pyzxing/test-data/qrcode.png"
   print(BarCodeReader().decode(sample)[0]["format"])

Expect ``"source": "installed"``, ``"ready": true`` and ``b'QR_CODE'``.
If the source is ``cache``, check ``conda list pyzxing`` and the active
Python environment before relying on offline use. See :doc:`deployment`
for the lookup order.

Optional source build
---------------------

To modify or test the Runner, install JDK 17 and run the following commands
from the repository root of the version you want to build.
The Maven wrapper downloads build tools and dependencies on first use.

.. code-block:: console

   python -m pip install -e .
   ./mvnw -f java-runner/pom.xml clean verify
   python -m pyzxing doctor
   python -m pyzxing decode src/resources/code39.png

In Windows PowerShell replace ``./mvnw`` with ``.\mvnw.cmd``. The decode
command should print ``TEST-SHEET``.

The editable install discovers the local build in ``java-runner/target/``.
See :doc:`cli` for diagnostics and :doc:`development` for tests.

Image arrays and cameras
------------------------

``stream.decode_array()`` takes NumPy arrays directly.
For one-shot ``reader.decode_array()`` or the webcam demo, install OpenCV
in the same Python environment.

.. code-block:: console

   python -m pip install opencv-python
