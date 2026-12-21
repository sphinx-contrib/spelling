=========
 Running
=========

To process a document with the spell checker, use ``sphinx-build`` and
specify ``spelling`` as the builder name using the ``-b`` option. The
output includes the headings from the document and any misspelled
words. If suggestions are enabled, they are shown on the same line as
the misspelling. A log of the words in each input file not found in
the dictionary is saved to the file ``<input>.spelling`` under the
build directory.

.. code-block:: console

   $ ENABLE_SPELLING=1 uv run --extra docs sphinx-build -W -j auto -b spelling -d docs/build/doctrees docs/source docs/build/spelling

The ``docs`` extra installs the documentation dependencies. The
``ENABLE_SPELLING`` environment variable enables the spelling extension
when building this project's documentation.
