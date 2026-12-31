.. spelling:word-list::

   sphinxcontrib
   reStructuredText

============
 Developers
============

If you would like to contribute to sphinxcontrib.spelling directly,
these instructions should help you get started.  Patches, bug reports,
and feature requests are all welcome through the `GitHub site
<https://github.com/sphinx-contrib/spelling>`__.
Contributions in the form of patches or pull requests are easier to
integrate and will receive priority attention.

Running tests
=============

Install `uv <https://docs.astral.sh/uv/>`__, then install the project
and its development dependencies from the repository root:

.. code-block:: console

   $ uv sync --extra test --extra docs

Run the unit tests and source code linter with:

.. code-block:: console

   $ uv run --extra test python -m pytest --cov=sphinxcontrib.spelling --cov-report term-missing --log-level DEBUG tests
   $ uv run --extra test ruff check sphinxcontrib integration_tests tests
   $ uv run --extra test ruff format --check sphinxcontrib integration_tests tests
   $ uv run --extra test python integration_tests/build_django.py

The last command runs the integration test that builds Django's
documentation.

Enchant C Library
-----------------

You also need the C library from Enchant installed. On macOS, use
`brew` to install the `enchant` package, then set
`PYENCHANT_LIBRARY_PATH` to point to the `dylib` file included in the
output of `brew list enchant`.

.. code-block:: console

   $ brew list enchant | grep dylib
   /opt/homebrew/Cellar/enchant/2.6.4/lib/libenchant-2.dylib
   /opt/homebrew/Cellar/enchant/2.6.4/lib/libenchant-2.2.dylib

   $ export PYENCHANT_LIBRARY_PATH=/opt/homebrew/Cellar/enchant/2.6.4/lib/libenchant-2.2.dylib

Coding style
============

To format the Python source files, run:

.. code-block:: console

   $ uv run --extra test ruff format sphinxcontrib integration_tests tests

To install and run the pre-commit hooks, use:

.. code-block:: console

   $ uv run --extra test pre-commit install
   $ uv run --extra test pre-commit run --all-files

Building Documentation
======================

The documentation for sphinxcontrib.spelling is written in
reStructuredText and converted to HTML using Sphinx. To build it, run:

.. code-block:: console

   $ ENABLE_SPELLING=1 uv run --extra docs sphinx-build -W -j auto -b html -d docs/build/doctrees docs/source docs/build/html

To check the documentation spelling, run:

.. code-block:: console

   $ ENABLE_SPELLING=1 uv run --extra docs sphinx-build -W -j auto -b spelling -d docs/build/doctrees docs/source docs/build/spelling

To check the built package, run:

.. code-block:: console

   $ uv build
   $ uv run --extra test twine check dist/*.tar.gz dist/*.whl
   $ uv run --extra test check-python-versions --only pyproject.toml,.github/workflows/test.yml

Contributing
============

Please submit changes as pull requests using the `GitHub repository
<https://github.com/sphinx-contrib/spelling>`__.

In the pull request description, link to any issues closed by the
changes using ``Fixes #NUM``, replacing ``NUM`` with the issue number.

Release Notes
=============

Contributors do not need to add release notes to pull requests. Release
notes are prepared as part of the release process based on pull request
descriptions and commit messages.
