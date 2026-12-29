Installation
============

Use Python 3.8 through 3.14 on Linux, macOS or Windows. Each decode uses a
Java Runner, an executable JAR that includes the ZXing decoding libraries.

Published package
-----------------

For one-shot decoding with the 1.2.2 release, install Java 17 or newer and
verify that your shell can find it. Then install pyzxing in the Python
environment that runs your application.

.. code-block:: console

   java -version
   python -m pip install pyzxing

The first decode can download a matching Runner from GitHub Releases. The
package checks its SHA-256 before caching it. For an offline installation,
see :doc:`deployment`.

If you use conda-forge, install the package in an activated environment.
The conda package includes Java and its matching Runner.

.. code-block:: console

   conda install -c conda-forge pyzxing

Try the :doc:`quickstart` example to check your installation.

1.3 source preview
------------------

The preview requires the updated Python package and a Runner built from
the same source. A JDK includes the Java compiler needed by Maven.
Install JDK 17 and run the following commands from the source root.
The Maven wrapper downloads build tools and dependencies on first use.

.. code-block:: console

   python -m pip install -e .
   ./mvnw -f java-runner/pom.xml clean verify
   python -m pyzxing doctor
   python -m pyzxing decode src/resources/code39.png

In Windows PowerShell replace ``./mvnw`` with ``.\mvnw.cmd``. The decode
command should print ``TEST-SHEET``.

The editable install discovers the local build in ``java-runner/target/``.
If you install a preview wheel elsewhere, copy the executable JAR as well
and select it with ``jar_path``. The preview has no published Runner to
download. See :doc:`cli` for diagnostics and :doc:`development` for tests.

Image arrays and cameras
------------------------

In the preview, ``stream.decode_array()`` takes NumPy arrays directly.
For one-shot ``reader.decode_array()`` or the webcam demo, install OpenCV
in the same Python environment.

.. code-block:: console

   python -m pip install opencv-python
