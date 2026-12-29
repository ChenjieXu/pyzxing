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
   python -m pip install pyzxing==1.3.0

The first decode or session start automatically downloads the matching
Runner from the `1.3.0 release <https://github.com/ChenjieXu/pyzxing/releases/tag/v1.3.0>`_
if one is not installed locally. The package verifies its SHA-256 before
caching it. See :doc:`deployment` for offline use.

Try the :doc:`quickstart` sample first. The :doc:`doctor command <cli>`
checks local files only and may report a missing Runner before the first use.

If you use conda-forge, check the version available for your environment.
New releases can arrive on conda-forge later than on PyPI.

.. code-block:: console

   conda install -c conda-forge pyzxing
   conda list pyzxing

Optional source build
---------------------

To modify or test the Runner, install JDK 17 and run the following commands
from the `v1.3.0 source root <https://github.com/ChenjieXu/pyzxing/archive/refs/tags/v1.3.0.zip>`_.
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
