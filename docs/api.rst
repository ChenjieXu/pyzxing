API reference
=============

Use ``BarCodeReader`` to read a barcode from a file or a NumPy array.
Call :meth:`~pyzxing.BarCodeReader.decode` for a path or glob, or
:meth:`~pyzxing.BarCodeReader.decode_array` for grayscale or RGB pixels.
For a stream of frames, :meth:`~pyzxing.BarCodeReader.session` lets you
reuse one Java process.

Try the :doc:`sample image <quickstart>` and check the :doc:`result fields
<results>` to distinguish a successful scan from an image with no barcode.

Public reader
-------------

.. autoclass:: pyzxing.BarCodeReader
   :members:
   :undoc-members:
   :show-inheritance:

Session methods
---------------

.. autoclass:: pyzxing.session.DecodeSession
   :members:

Exceptions
----------

.. autoexception:: pyzxing.PyZXingError
   :show-inheritance:

.. autoexception:: pyzxing.JavaNotFoundError
   :show-inheritance:

.. autoexception:: pyzxing.DecodeError
   :members:
   :show-inheritance:

.. autoexception:: pyzxing.DecodeTimeoutError
   :show-inheritance:

.. autoexception:: pyzxing.FileTooLargeError
   :show-inheritance:
