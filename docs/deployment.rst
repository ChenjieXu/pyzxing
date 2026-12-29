Deployment
==========

Choose a Runner
---------------

Use a pyzxing Runner built for your Python package. It combines ZXing with
the command protocol and result schema that the Python reader expects.
The upstream ``core`` and ``javase`` JARs alone lack that protocol.

The first decode or session startup resolves the JAR in this order.

#. An explicit ``jar_path``.
#. The matching Maven output in ``java-runner/target`` or a custom ``build_dir``.
#. A matching JAR installed under ``sys.prefix/share/pyzxing/runner``.
#. For a published package, the user cache or a verified download from
   `GitHub Releases <https://github.com/ChenjieXu/pyzxing/releases>`_.

The 1.3 preview requires a local build or an explicit path. Installed and
cached release assets use the package's SHA-256. Explicit paths and local
builds run as supplied. Select them from a trusted source and verify them
during deployment. An invalid explicit path is an error.

Offline use
-----------

Build the preview with :doc:`installation` and copy the executable JAR,
or obtain the matching JAR and checksum from the published release.
For the 1.3 preview you can check the local artifact from the source root.

.. code-block:: python

   from pathlib import Path
   from pyzxing import BarCodeReader

   jar = Path("java-runner/target/pyzxing-runner-1.3.0-zxing-3.6.0.jar")
   reader = BarCodeReader(jar_path=jar)
   print(reader.decode("src/resources/code39.png")[0].get("text"))

The expected result is ``TEST-SHEET``. For a deployment outside the
checkout, change the JAR and image paths to match the destination.
A locally supplied JAR still requires Java 17 or newer.

Runner cache
------------

For published PyPI installations, the default cache is
``~/.local/pyzxing`` on Linux and macOS and ``%LOCALAPPDATA%\pyzxing``
on Windows. Use ``BarCodeReader(cache_dir=...)`` to change it. The
application needs write access for downloads and the cache lock.
A read-only deployment can use an explicit JAR path.

PyInstaller
-----------

Bundle a verified Runner as a data file alongside your application. In
this example, copy the JAR to ``runner/pyzxing-runner.jar`` next to
``app.py`` before building.

.. code-block:: console

   pyinstaller --add-data "runner/pyzxing-runner.jar:runner" app.py

In ``app.py``, resolve the file relative to the bundle directory.

.. code-block:: python

   import sys
   from pathlib import Path
   from pyzxing import BarCodeReader

   bundle_dir = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
   reader = BarCodeReader(jar_path=bundle_dir / "runner" / "pyzxing-runner.jar")

Make sure the target machine can run Java. Test the frozen executable
from a different working directory to catch relative path assumptions.

Containers
----------

Install Java in the runtime image and copy the Runner alongside the
application. Use an absolute ``jar_path`` and a known sample to test the
final image. Each session keeps a JVM running. Close sessions on worker
shutdown and measure memory use before raising the number of workers.

Webcam example
--------------

From the preview source root, install OpenCV and start the demo.

.. code-block:: console

   python -m pip install opencv-python
   python -m scripts.webcam_demo --session --interval 0 --camera 0

Press ``q`` or Esc to close the preview. Use ``--interval 0.5`` to sample
at most twice per second. The demo defaults to one-shot decoding without
``--session``. Use ``--jar-path`` to select the Runner explicitly.
