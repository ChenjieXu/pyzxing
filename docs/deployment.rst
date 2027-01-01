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
#. The user cache or an automatic, verified download from the
   matching `GitHub release <https://github.com/ChenjieXu/pyzxing/releases>`_.

Installed and cached release assets use the package's SHA-256.
Explicit paths and local
builds run as supplied. Select them from a trusted source and verify them
during deployment. An invalid explicit path is an error.

Offline use
-----------

Use matching Python and Runner versions. For **1.4.0**, once the release
is public, collect the wheel and its NumPy dependency on a connected
machine matching the target OS, architecture and Python version.
Save ``pyzxing-runner-1.4.0-zxing-3.6.0.jar`` from the v1.4.0 assets
on `GitHub Releases <https://github.com/ChenjieXu/pyzxing/releases>`_
as ``runner.jar``. Keep :download:`code39.png <../src/resources/code39.png>`
beside the wheelhouse and install Java 17 or newer on the target.

.. code-block:: console

   python -m pip download --only-binary=:all: -d wheelhouse pyzxing==1.4.0

Transfer the directory, JAR and sample together. In a fresh Python
environment on the target, run these commands before launching the JAR.

.. code-block:: console

   java -version
   python -m pip install --no-index --find-links=wheelhouse pyzxing==1.4.0
   python -m pip check
   python -m pip hash runner.jar

For **1.4.0** the expected SHA-256 is
``e8ea95c1346f952bb804c7b1590b8027cc2065dd448cf78f3df8a21b8e5b29a3``.
Stop if it differs. The first command below checks both the installed
package's expected digest and the Runner structure without executing it.
Only continue if it exits successfully and reports a ready session.

.. code-block:: console

   python -m pyzxing doctor --require-release --jar-path runner.jar --json
   python -m pyzxing decode code39.png --jar-path runner.jar
   python -m pyzxing decode code39.png --jar-path runner.jar --session

Both decodes should print ``TEST-SHEET``. The Python equivalent follows.

.. code-block:: python

   from pyzxing import BarCodeReader

   reader = BarCodeReader(jar_path="runner.jar")
   print(reader.decode("code39.png")[0].get("text"))

An explicit path applies only to that reader or CLI invocation. Pass it
again on subsequent runs.

For existing **1.3.0** deployments the expected Runner SHA-256 is
``f4a195f4061b27ca803bc0caa490616ac934042686949a52c473fd7d98a76e8f``.
Use ``python -m pip hash runner.jar`` to check that version manually.
The older doctor only checks the structure of an explicit JAR.

Runner cache
------------

For published PyPI installations, the default cache is
``~/.local/pyzxing`` on Linux and macOS and ``%LOCALAPPDATA%\pyzxing``
on Windows. Use ``BarCodeReader(cache_dir=...)`` to change it. The
published 1.3.0 reader needs write access for its lock even on a cache hit.
For a read-only deployment, use the verified explicit path above. Version
1.4 can reuse a checksum-matching cached JAR without
writing. Missing or invalid entries still require a writable cache and
network access for replacement.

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

From the source root, install OpenCV and start the demo.

.. code-block:: console

   python -m pip install opencv-python
   python -m scripts.webcam_demo --session --interval 0 --camera 0

Press ``q`` or Esc to close the preview. Use ``--interval 0.5`` to sample
at most twice per second. The demo defaults to one-shot decoding without
``--session``. Use ``--jar-path`` to select the Runner explicitly.
