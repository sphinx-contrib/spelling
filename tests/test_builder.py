#
# Copyright (c) 2010 Doug Hellmann.  All rights reserved.
#
"""Tests for SpellingBuilder"""

import contextlib
import io
import os
import shutil
import subprocess
import sys
import tempfile
import textwrap
from unittest.mock import Mock

import pytest
from sphinx.application import Sphinx

from tests import helpers  # isort:skip


def _make_sphinx_project(tmpdir):
    srcdir = tmpdir.mkdir("src")
    outdir = tmpdir.mkdir("out")
    add_file(
        srcdir,
        "conf.py",
        """
    extensions = [ 'sphinxcontrib.spelling' ]
    """,
    )
    return (srcdir, outdir)


@pytest.fixture
def sphinx_project(tmpdir):
    yield _make_sphinx_project(tmpdir)


@contextlib.contextmanager
def working_dir(targetdir):
    "Temporarily change the working directory of the process."
    before = os.getcwd()
    os.chdir(targetdir)
    try:
        yield os.getcwd()
    finally:
        os.chdir(before)


@contextlib.contextmanager
def import_path(new_path):
    "Temporarily change sys.path for imports."
    before = sys.path
    try:
        sys.path = new_path
        yield
    finally:
        sys.path = before


def add_file(thedir, filename, content):
    with open(thedir.join(filename), "w") as f:
        f.write(textwrap.dedent(content))


def get_sphinx_app(srcdir, outdir, docname, builder="spelling"):
    stdout = io.StringIO()
    stderr = io.StringIO()
    app = Sphinx(
        srcdir,
        srcdir,
        outdir,
        outdir,
        builder,
        status=stdout,
        warning=stderr,
        freshenv=True,
    )
    return (stdout, stderr, app)


def get_sphinx_output(srcdir, outdir, docname, builder="spelling"):
    stdout, stderr, app = get_sphinx_app(srcdir, outdir, docname, builder)
    app.build()
    path = os.path.join(outdir, f"{docname}.spelling")
    try:
        with open(path, "r") as f:
            output_text = f.read()
    except FileNotFoundError:
        output_text = None
    return (stdout, stderr, output_text)


def test_setup(sphinx_project):
    srcdir, outdir = sphinx_project
    stdout = io.StringIO()
    stderr = io.StringIO()
    # If the spelling builder is not properly initialized,
    # trying to use it with the Sphinx app class will
    # generate an exception.
    Sphinx(
        str(srcdir),
        str(srcdir),
        str(outdir),
        str(outdir),
        "spelling",
        status=stdout,
        warning=stderr,
        freshenv=True,
    )


@pytest.mark.skipif(shutil.which("git") is None, reason="Git is required")
def test_contributors_come_from_source_repository(
    sphinx_project, tmp_path, monkeypatch
):
    srcdir, outdir = sphinx_project
    other_repo = tmp_path / "other_repo"
    other_repo.mkdir()
    for path, author in [(str(srcdir), "zzdocwriter"), (other_repo, "zzotherwriter")]:
        subprocess.run(["git", "init", "--quiet", path], check=True)
        subprocess.run(
            [
                "git",
                "-c",
                f"user.name={author}",
                "-c",
                "user.email=spelling@example.invalid",
                "-c",
                "commit.gpgsign=false",
                "commit",
                "--quiet",
                "--allow-empty",
                "-m",
                "Initial commit",
            ],
            cwd=path,
            check=True,
        )
    monkeypatch.chdir(other_repo)
    add_file(srcdir, "index.rst", "Index\n=====\n\nzzdocwriter zzotherwriter\n")
    _, _, report = get_sphinx_output(srcdir, outdir, "index")

    assert report is not None
    assert "(zzdocwriter)" not in report
    assert "(zzotherwriter)" in report


def test_missing_source_repository_does_not_warn(sphinx_project, monkeypatch, capfd):
    srcdir, outdir = sphinx_project
    monkeypatch.chdir(srcdir)
    add_file(srcdir, "index.rst", "Index\n=====\n\nA short sentence.\n")
    _, warnings, report = get_sphinx_output(srcdir, outdir, "index")

    assert report is None
    assert "Failed to scan contributors" not in warnings.getvalue()
    assert "not a git repository" not in capfd.readouterr().err


def test_title(sphinx_project):
    srcdir, outdir = sphinx_project
    add_file(
        srcdir,
        "contents.rst",
        """
    Welcome to Speeling Checker documentation!
    ==========================================
    """,
    )
    _stdout, _stderr, output_text = get_sphinx_output(srcdir, outdir, "contents")
    assert "(Speeling)" in output_text


def test_body(sphinx_project):
    srcdir, outdir = sphinx_project
    add_file(
        srcdir,
        "contents.rst",
        """
    Welcome to Spelling Checker documentation!
    ==========================================

    There are several mispelled words in this txt.
    """,
    )
    _stdout, _stderr, output_text = get_sphinx_output(srcdir, outdir, "contents")
    assert "(mispelled)" in output_text
    assert "(txt)" in output_text


@pytest.mark.parametrize("method", ["traverse", "findall"])
def test_document_traversal(sphinx_project, method):
    srcdir, outdir = sphinx_project
    _, _, app = get_sphinx_app(srcdir, outdir, "contents")
    doctree = Mock(spec_set=[method])
    walk = getattr(doctree, method)
    walk.return_value = []

    assert list(app.builder._find_misspellings("contents", doctree)) == []
    walk.assert_called_once()


def test_ignore_literals(sphinx_project):
    srcdir, outdir = sphinx_project
    add_file(
        srcdir,
        "contents.rst",
        """
    Welcome to Spelling Checker documentation!
    ==========================================

    There are several misspelled words in this text.

    ::

        Literal blocks are ignoreed.

    Inline ``litterals`` are ignored, too.

    """,
    )
    _stdout, _stderr, output_text = get_sphinx_output(srcdir, outdir, "contents")
    # The 'contents.spelling' output file should not have been
    # created, because the errors are ignored.
    assert output_text is None


def test_several_word_lists(sphinx_project, tmp_path, monkeypatch):
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    srcdir, outdir = sphinx_project
    add_file(
        srcdir,
        "conf.py",
        """
    extensions = ['sphinxcontrib.spelling']
    spelling_word_list_filename=['test_wordlist.txt','test_wordlist2.txt']
    """,
    )

    add_file(
        srcdir,
        "contents.rst",
        """
    Welcome to Spelling Checker documentation!
    ==========================================

    There are several mispelled words in tihs txt.
    """,
    )

    add_file(
        srcdir,
        "test_wordlist.txt",
        """
    txt
    """,
    )

    add_file(
        srcdir,
        "test_wordlist2.txt",
        """
    mispelled
    """,
    )
    _stdout, _stderr, output_text = get_sphinx_output(srcdir, outdir, "contents")
    # Both of these should be fine now
    assert "(mispelled)" not in output_text
    assert "(txt)" not in output_text
    # But not this one
    assert "(tihs)" in output_text
    assert not list(tmp_path.glob("*/spelling_wordlist.txt"))
    assert srcdir.join("test_wordlist.txt").isfile()
    assert srcdir.join("test_wordlist2.txt").isfile()


def _wordlist_sphinx_project(tmpdir, conf_contents):
    srcdir, outdir = _make_sphinx_project(tmpdir)
    add_file(srcdir, "conf.py", conf_contents)
    add_file(
        srcdir,
        "test_wordlist.txt",
        """
    txt
    """,
    )
    add_file(
        srcdir,
        "test_wordlist2.txt",
        """
    mispelled
    """,
    )
    stdout, stderr, app = get_sphinx_app(srcdir, outdir, "contents")
    return (srcdir, outdir, stdout, stderr, app)


def test_word_list_default(tmpdir):
    _srcdir, _outdir, _stdout, _stderr, app = _wordlist_sphinx_project(
        tmpdir,
        """
        extensions = ['sphinxcontrib.spelling']
        """,
    )
    results = app.builder.get_configured_wordlist_filenames()
    assert len(results) == 1
    assert os.path.basename(results[0]) == "spelling_wordlist.txt"


def test_one_word_list_str(tmpdir):
    _srcdir, _outdir, _stdout, _stderr, app = _wordlist_sphinx_project(
        tmpdir,
        """
        extensions = ['sphinxcontrib.spelling']
        spelling_word_list_filename='test_wordlist.txt'
        """,
    )
    results = app.builder.get_configured_wordlist_filenames()
    assert len(results) == 1
    assert os.path.basename(results[0]) == "test_wordlist.txt"


@pytest.mark.parametrize("separator", [",", ", ", " , "])
def test_multiple_word_list_str(tmpdir, separator):
    # We don't expect anyone to set up their conf.py this way but it
    # simulates passing the configuration option from the command line
    # using -D.
    _srcdir, _outdir, _stdout, _stderr, app = _wordlist_sphinx_project(
        tmpdir,
        f"""
        extensions = ['sphinxcontrib.spelling']
        spelling_word_list_filename='test_wordlist.txt{separator}test_wordlist2.txt'
        """,
    )
    results = app.builder.get_configured_wordlist_filenames()
    assert len(results) == 2
    assert os.path.basename(results[0]) == "test_wordlist.txt"
    assert os.path.basename(results[1]) == "test_wordlist2.txt"


def test_multiple_word_list_list(tmpdir):
    _srcdir, _outdir, _stdout, _stderr, app = _wordlist_sphinx_project(
        tmpdir,
        """
        extensions = ['sphinxcontrib.spelling']
        spelling_word_list_filename=['test_wordlist.txt', 'test_wordlist2.txt']
        """,
    )
    results = app.builder.get_configured_wordlist_filenames()
    assert len(results) == 2
    assert os.path.basename(results[0]) == "test_wordlist.txt"
    assert os.path.basename(results[1]) == "test_wordlist2.txt"


def test_corrected_document_removes_previous_report(sphinx_project):
    srcdir, outdir = sphinx_project
    add_file(srcdir, "contents.rst", "A missspellling.")
    _, _, report = get_sphinx_output(srcdir, outdir, "contents")
    assert "missspellling" in report

    add_file(srcdir, "contents.rst", "A correct word.")
    _, _, report = get_sphinx_output(srcdir, outdir, "contents")
    assert report is None


def test_rebuild_removes_report_for_deleted_document(sphinx_project):
    srcdir, outdir = sphinx_project
    add_file(
        srcdir, "contents.rst", "Contents\n========\n\n.. toctree::\n\n   removed\n"
    )
    add_file(srcdir, "removed.rst", "Removed\n=======\n\nmissspellling\n")
    _, _, app = get_sphinx_app(srcdir, outdir, "contents")
    app.build()
    report = outdir.join("removed.spelling")
    assert report.check(file=1)

    srcdir.join("removed.rst").remove()
    add_file(srcdir, "contents.rst", "Contents\n========\n")
    app.build()

    assert not report.check()


def test_rebuild_counts_only_current_misspellings(sphinx_project):
    srcdir, outdir = sphinx_project
    add_file(srcdir, "contents.rst", "A missspellling.")
    _, stderr, app = get_sphinx_app(srcdir, outdir, "contents")
    app.build()
    assert "Found 1 misspelled words" in stderr.getvalue()

    stderr.seek(0)
    stderr.truncate()
    add_file(srcdir, "contents.rst", "A correct word.")
    app.build(force_all=True)
    assert "misspelled words" not in stderr.getvalue()


def test_ignore_file(sphinx_project):
    srcdir, outdir = sphinx_project
    add_file(
        srcdir,
        "conf.py",
        """
    extensions = ['sphinxcontrib.spelling']
    spelling_exclude_patterns=['con*']
    """,
    )

    add_file(
        srcdir,
        "contents.rst",
        """
    Welcome to Speeling Checker documentation!
    ==========================================
    """,
    )

    _stdout, _stderr, output_text = get_sphinx_output(srcdir, outdir, "contents")
    # The 'contents.spelling' output file should not have been
    # created, because the file is ignored.
    assert output_text is None


@helpers.require_git_repo
def test_docstrings(sphinx_project):
    srcdir, outdir = sphinx_project

    add_file(
        srcdir,
        "conf.py",
        """
    extensions = ['sphinxcontrib.spelling', 'sphinx.ext.autodoc']
    """,
    )

    add_file(
        srcdir / "..",
        "the_source.py",
        '''
    #!/usr/bin/env python3

    def public_function(arg_name):
        """Does something useful.

        :param arg_name: Pass a vaule
        """
        return 1
    ''',
    )

    add_file(
        srcdir,
        "contents.rst",
        """
    The Module
    ==========

    .. automodule:: the_source
       :members:

    """,
    )

    with working_dir(srcdir / ".."), import_path(["."] + sys.path):
        _stdout, _stderr, output_text = get_sphinx_output(
            srcdir,
            outdir,
            "contents",
        )

    source_path = os.path.join("src", "contents.rst")
    expected = f"{source_path}:3: (vaule)  Pass a vaule\n"
    assert expected in output_text


def test_get_suggestions_to_show_all(sphinx_project):
    srcdir, outdir = sphinx_project
    add_file(
        srcdir,
        "conf.py",
        """
    extensions = ['sphinxcontrib.spelling']
    spelling_show_suggestions = True
    spelling_suggestion_limit = 0
    """,
    )
    _stdout, _stderr, app = get_sphinx_app(srcdir, outdir, "contents")
    results = app.builder.get_suggestions_to_show(["a", "b", "c"])
    assert len(results) == 3


def test_get_suggestions_to_show_limit(sphinx_project):
    srcdir, outdir = sphinx_project
    add_file(
        srcdir,
        "conf.py",
        """
    extensions = ['sphinxcontrib.spelling']
    spelling_show_suggestions = True
    spelling_suggestion_limit = 1
    """,
    )
    _stdout, _stderr, app = get_sphinx_app(srcdir, outdir, "contents")
    results = app.builder.get_suggestions_to_show(["a", "b", "c"])
    assert len(results) == 1


def test_get_suggestions_to_show_disabled(sphinx_project):
    srcdir, outdir = sphinx_project
    add_file(
        srcdir,
        "conf.py",
        """
    extensions = ['sphinxcontrib.spelling']
    spelling_show_suggestions = False
    spelling_suggestion_limit = 0
    """,
    )
    _stdout, _stderr, app = get_sphinx_app(srcdir, outdir, "contents")
    results = app.builder.get_suggestions_to_show(["a", "b", "c"])
    assert len(results) == 0


def test_captions(sphinx_project):
    srcdir, outdir = sphinx_project

    add_file(
        srcdir,
        "contents.rst",
        """
    The Module
    ==========

    .. figure:: blah.gif

       Teh caption

    """,
    )

    _stdout, _stderr, output_text = get_sphinx_output(
        srcdir,
        outdir,
        "contents",
    )
    assert "(Teh)" in output_text


def test_legacy_directive(sphinx_project):
    srcdir, outdir = sphinx_project

    add_file(
        srcdir,
        "contents.rst",
        """
    The Module
    ==========

    .. spelling::

       teh

    teh is OK

    """,
    )

    _stdout, _stderr, output_text = get_sphinx_output(
        srcdir,
        outdir,
        "contents",
    )
    assert output_text is None


def test_domain_directive(sphinx_project):
    srcdir, outdir = sphinx_project

    add_file(
        srcdir,
        "contents.rst",
        """
    The Module
    ==========

    .. spelling:word-list::

       teh

    teh is OK

    """,
    )

    _stdout, _stderr, output_text = get_sphinx_output(
        srcdir,
        outdir,
        "contents",
    )
    assert output_text is None


def test_builder_filter_survives_document_filters(sphinx_project):
    srcdir, outdir = sphinx_project
    add_file(
        srcdir,
        "conf.py",
        """
    extensions = ['sphinxcontrib.spelling']

    def add_project_words(app):
        from sphinxcontrib.spelling.filters import IgnoreWordsFilterFactory
        app.builder.checker.push_filters([IgnoreWordsFilterFactory(['mispeling'])])

    def setup(app):
        app.connect('builder-inited', add_project_words)
    """,
    )
    add_file(
        srcdir,
        "contents.rst",
        """
    .. spelling:word-list::

       teh

    mispeling teh

    .. toctree::

       other
    """,
    )
    add_file(srcdir, "other.rst", "mispeling teh")

    _, _, report = get_sphinx_output(srcdir, outdir, "contents")
    assert report is None
    other = outdir.join("other.spelling").read()
    assert "(teh)" in other
    assert "(mispeling)" not in other


def test_domain_role(sphinx_project):
    srcdir, outdir = sphinx_project

    add_file(
        srcdir,
        "contents.rst",
        """
    The Module
    ==========

    :spelling:word:`teh` is OK

    """,
    )

    _stdout, _stderr, output_text = get_sphinx_output(
        srcdir,
        outdir,
        "contents",
    )
    assert output_text is None


def test_domain_role_multiple_words(sphinx_project):
    srcdir, outdir = sphinx_project

    add_file(
        srcdir,
        "contents.rst",
        """
    The Module
    ==========

    :spelling:word:`teh is KO`

    """,
    )

    _stdout, _stderr, output_text = get_sphinx_output(
        srcdir,
        outdir,
        "contents",
    )
    assert output_text is None


def test_domain_role_output(sphinx_project):
    srcdir, outdir = sphinx_project

    add_file(
        srcdir,
        "contents.rst",
        """
    The Module
    ==========

    :spelling:word:`teh` is OK

    """,
    )

    _stdout, _stderr, output_text = get_sphinx_output(
        srcdir,
        outdir,
        "contents",
        "text",
    )

    path = os.path.join(outdir, "contents.txt")
    try:
        with open(path, "r") as f:
            output_text = f.read()
    except FileNotFoundError:
        output_text = None

    assert output_text == "The Module\n**********\n\nteh is OK\n"


def test_domain_ignore(sphinx_project):
    srcdir, outdir = sphinx_project

    add_file(
        srcdir,
        "contents.rst",
        """
    The Module
    ==========

    :spelling:ignore:`baddddd` is OK

    """,
    )

    _stdout, _stderr, output_text = get_sphinx_output(
        srcdir,
        outdir,
        "contents",
    )
    assert output_text is None


def test_domain_ignore_multiple_words(sphinx_project):
    srcdir, outdir = sphinx_project

    add_file(
        srcdir,
        "contents.rst",
        """
    The Module
    ==========

    :spelling:ignore:`baddddd` is OK here.

    But, baddddd is not OK here.
    Nor, here baddddd.

    """,
    )

    _stdout, _stderr, output_text = get_sphinx_output(
        srcdir,
        outdir,
        "contents",
    )
    assert "(baddddd)" in output_text
    assert output_text.count("\n") == 2  # Only expect 2 errors, not 3.


def test_domain_ignore_in_substitution(sphinx_project):
    srcdir, outdir = sphinx_project
    add_file(
        srcdir,
        "index.rst",
        """
        Index
        =====

        .. |term| replace:: :spelling:ignore:`zzsubstitution`

        Use |term| twice: |term|.

        Check the unmarked occurrence: zzsubstitution.
        """,
    )

    _, _, report = get_sphinx_output(srcdir, outdir, "index")

    assert report is not None
    assert report.count("(zzsubstitution)") == 1


def test_domain_ignore_output(sphinx_project):
    srcdir, outdir = sphinx_project

    add_file(
        srcdir,
        "contents.rst",
        """
    The Module
    ==========

    :spelling:ignore:`teh` is OK

    """,
    )

    _stdout, _stderr, output_text = get_sphinx_output(
        srcdir,
        outdir,
        "contents",
        "text",
    )

    path = os.path.join(outdir, "contents.txt")
    try:
        with open(path, "r") as f:
            output_text = f.read()
    except FileNotFoundError:
        output_text = None

    assert output_text == "The Module\n**********\n\nteh is OK\n"


def test_only_directive(sphinx_project):
    # How to skip checking nested blocks of content
    # https://github.com/sphinx-contrib/spelling/issues/204
    srcdir, outdir = sphinx_project

    add_file(
        srcdir,
        "contents.rst",
        """
    The Module
    ==========

    .. only:: html

       teh is ok

    whaat is not ok
    """,
    )

    _stdout, _stderr, output_text = get_sphinx_output(
        srcdir,
        outdir,
        "contents",
    )
    assert "(whaat)" in output_text
    assert "(teh)" not in output_text


def test_nodes_with_none_source(sphinx_project):
    # Reproduces https://github.com/sphinx-contrib/spelling/issues/234
    # Tests handling of nodes where get_source_line returns None for source
    srcdir, outdir = sphinx_project

    # Create an extension that patches docutils.utils.get_source_line to return None
    # This directly simulates the bug condition
    add_file(
        srcdir,
        "mock_none_source.py",
        """
import docutils.utils


# Store the original function
_original_get_source_line = docutils.utils.get_source_line


def patched_get_source_line(node):
    '''Return None for source to simulate issue #234'''
    # Call original to get line number
    source, lineno = _original_get_source_line(node)
    # But return None for source to trigger the bug
    return (None, lineno)


def setup(app):
    # Patch the function when building
    def on_build_finished(app, exception):
        # Restore original after build
        docutils.utils.get_source_line = _original_get_source_line

    # Patch before doctree-read
    def on_doctree_read(app, doctree):
        docutils.utils.get_source_line = patched_get_source_line

    app.connect('doctree-read', on_doctree_read, priority=1)
    app.connect('build-finished', on_build_finished)

    return {'version': '0.1'}
    """,
    )

    add_file(
        srcdir,
        "conf.py",
        f"""
import sys
sys.path.insert(0, r'{srcdir}')
extensions = ['sphinxcontrib.spelling', 'mock_none_source']
    """,
    )

    add_file(
        srcdir,
        "contents.rst",
        """
    Test Document
    =============

    This text has a mispeling that should be caught.
    """,
    )

    # Without the fix, this will crash with:
    # TypeError: expected str, bytes or os.PathLike object, not NoneType
    # With the fix, it should handle None gracefully and produce output
    _stdout, _stderr, output_text = get_sphinx_output(srcdir, outdir, "contents")

    # The spelling check should still work and find the misspelling
    assert output_text is not None
    assert "(mispeling)" in output_text


def test_show_column_enabled(sphinx_project):
    srcdir, outdir = sphinx_project
    add_file(
        srcdir,
        "conf.py",
        """
    extensions = ['sphinxcontrib.spelling']
    spelling_show_column = True
    spelling_warning = True
    """,
    )
    add_file(
        srcdir,
        "contents.rst",
        """
    Heading
    =======

    This might not be mispeling yet.
    """,
    )

    _stdout, stderr, output_text = get_sphinx_output(srcdir, outdir, "contents")
    assert output_text is not None
    assert "contents.rst:5:19: (mispeling)" in output_text
    assert "contents.rst:5:19: : Spell check:" in stderr.getvalue()


def test_show_column_disabled_by_default(sphinx_project):
    srcdir, outdir = sphinx_project
    add_file(
        srcdir,
        "contents.rst",
        """
    Heading
    =======

    This might not be mispeling yet.
    """,
    )

    _stdout, _stderr, output_text = get_sphinx_output(srcdir, outdir, "contents")
    assert output_text is not None
    assert "contents.rst:5: (mispeling)" in output_text
    assert "contents.rst:5:19:" not in output_text


def test_ignore_version_words_default(sphinx_project):
    srcdir, outdir = sphinx_project
    add_file(
        srcdir,
        "conf.py",
        """
    extensions = ['sphinxcontrib.spelling']
    version = '10.0.1'
    release = '10.0.1.dev100+gffac84bfcdf246'
    """,
    )
    add_file(
        srcdir,
        "other.rst",
        """
    Second Document
    ===============

    Still accepts (|release|).
    """,
    )
    add_file(
        srcdir,
        "contents.rst",
        """
    Version Test
    ============

    Version |version| and release |release| contain a known mispeling.

    .. toctree::

       other
    """,
    )

    _stdout, stderr, output_text = get_sphinx_output(srcdir, outdir, "contents")
    assert "cannot cache unpickable" not in stderr.getvalue()
    assert output_text is not None
    assert "(mispeling)" in output_text
    assert "(gffac)" not in output_text
    assert "(bfcdf)" not in output_text
    assert not os.path.exists(os.path.join(outdir, "other.spelling"))


def test_ignore_version_words_disabled(sphinx_project):
    srcdir, outdir = sphinx_project
    add_file(
        srcdir,
        "conf.py",
        """
    extensions = ['sphinxcontrib.spelling']
    version = '10.0.1'
    release = '10.0.1.dev100+gffac84bfcdf246'
    spelling_ignore_version_words = False
    """,
    )
    add_file(
        srcdir,
        "contents.rst",
        """
    Version Test
    ============

    Release |release| is checked normally.
    """,
    )

    _stdout, _stderr, output_text = get_sphinx_output(srcdir, outdir, "contents")
    assert output_text is not None
    assert "(gffac)" in output_text
    assert "(bfcdf)" in output_text


def test_inline_markup(sphinx_project):
    srcdir, outdir = sphinx_project
    add_file(
        srcdir,
        "contents.rst",
        """
    Inline Markup
    =============

    **mispeledbold**, *mispeledemphasis* and
    `mispeledlink <https://example.com>`_ are checked.
    ``mispeledliteral`` is not, and neither are bare addresses like
    https://mispeledhost.example or mispeleduser@mispeleddomain.example.
    """,
    )

    _stdout, _stderr, output_text = get_sphinx_output(srcdir, outdir, "contents")
    assert output_text is not None
    assert "(mispeledbold)" in output_text
    assert "(mispeledemphasis)" in output_text
    assert "(mispeledlink)" in output_text
    assert "(mispeledliteral)" not in output_text
    assert "mispeledhost" not in output_text
    assert "mispeleddomain" not in output_text


def test_user_links(sphinx_project):
    srcdir, outdir = sphinx_project
    add_file(
        srcdir,
        "contents.rst",
        """
    User Links
    ==========

    `@mispuser <https://example.com/mispuser>`_ and
    `@mispslash <https://example.com/mispslash/>`_ are skipped.
    `@mispother <https://example.com/someone>`_,
    `@misppart <https://example.com/xmisppart>`_,
    `mispword <https://example.com/mispword>`_, and @misptext are checked.
    """,
    )

    _stdout, _stderr, output_text = get_sphinx_output(srcdir, outdir, "contents")
    assert output_text is not None
    assert "(mispuser)" not in output_text
    assert "(mispslash)" not in output_text
    assert "(mispother)" in output_text
    assert "(misppart)" in output_text
    assert "(mispword)" in output_text
    assert "(misptext)" in output_text


def test_line_block_rubric_attribution(sphinx_project):
    srcdir, outdir = sphinx_project
    add_file(
        srcdir,
        "contents.rst",
        """
    Block Elements
    ==============

    | mispeledline

    .. rubric:: mispeledrubric

    Text.

       Quoted text.

       -- mispeledattribution
    """,
    )

    _stdout, _stderr, output_text = get_sphinx_output(srcdir, outdir, "contents")
    assert output_text is not None
    assert "(mispeledline)" in output_text
    assert "(mispeledrubric)" in output_text
    assert "(mispeledattribution)" in output_text
