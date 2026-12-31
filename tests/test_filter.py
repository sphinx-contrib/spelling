#
# Copyright (c) 2010 Doug Hellmann.  All rights reserved.
#
"""Tests for filters."""

import contextlib
import logging
import os
import subprocess
import sys

import pytest
from enchant.tokenize import get_tokenizer

from sphinxcontrib.spelling import filters  # isort:skip
from tests import helpers  # isort:skip

logger = logging.getLogger(__name__)

# Replace the sphinx logger with a normal one so pytest can collect
# the output.
filters.logger = logging.getLogger("test.filters")


def test_builtin_unicode():
    f = filters.PythonBuiltinsFilter(None)
    assert not f._skip("passé")


def test_builtin_regular():
    f = filters.PythonBuiltinsFilter(None)
    assert f._skip("print")


def test_acronym():
    text = "a front-end for DBM-style databases"
    t = get_tokenizer("en_US", [])
    f = filters.AcronymFilter(t)
    words = [w[0] for w in f(text)]
    assert "DBM" not in words, "Failed to filter out acronym"


def test_acronym_unicode():
    text = "a front-end for DBM-style databases"
    t = get_tokenizer("en_US", [])
    f = filters.AcronymFilter(t)
    words = [w[0] for w in f(text)]
    assert "DBM" not in words, "Failed to filter out acronym"


@helpers.require_git_repo
@pytest.mark.parametrize(
    "name",
    [
        "Alex",
        "Atlakson",
        "Avram",
        "Baumgold",
        "Berman",
        "Daniele",
        "Doug",
        "Finucane",
        "Gaynor",
        "Gonsiorowski",
        "Hong",
        "Huon",
        "Kampik",
        "Kolosov",
        "Lubkin",
        "Marti",
        "Minhee",
        "Olausson",
        "Raggam",
        "Raudsepp",
        "sdelliot",
        "Sergey",
        "Sevilla",
        "Timotheus",
        "Tobias",
        "Tricoli",
    ],
)
def test_contributors(name):
    f = filters.ContributorFilter(None)
    assert f._skip(name)


@helpers.require_git_repo
def test_contributors_with_non_utf8_git_log(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    subprocess.run(["git", "init", "-q"], check=True)
    monkeypatch.setenv("GIT_AUTHOR_NAME", "René Example")
    monkeypatch.setenv("GIT_AUTHOR_EMAIL", "rene@example.org")
    monkeypatch.setenv("GIT_COMMITTER_NAME", "René Example")
    monkeypatch.setenv("GIT_COMMITTER_EMAIL", "rene@example.org")
    subprocess.run(
        ["git", "commit", "--no-gpg-sign", "--allow-empty", "-qm", "initial"],
        check=True,
    )
    subprocess.run(
        ["git", "config", "i18n.logOutputEncoding", "ISO-8859-1"], check=True
    )
    assert filters.ContributorFilter(None)._skip("René")


@pytest.mark.parametrize(
    "word,expected",
    [
        ("os", True),
        ("os.name", False),
        ("__main__", False),
        ("don't", False),
    ],
)
def test_importable_module_skip(word, expected):
    f = filters.ImportableModuleFilter(None)
    assert f._skip(word) is expected


@contextlib.contextmanager
def import_path(new_path):
    "Temporarily change sys.path for imports."
    before = sys.path
    try:
        sys.path = new_path
        yield
    finally:
        sys.path = before


def test_importable_module_with_side_effets(tmpdir):
    logger.debug("tmpdir %r", tmpdir)
    logger.debug("cwd %r", os.getcwd())

    parentdir = tmpdir.join("parent")
    parentdir.mkdir()

    parentdir.join("__init__.py").write('raise SystemExit("exit as side-effect")\n')
    parentdir.join("child.py").write("")

    with import_path([str(tmpdir)] + sys.path):
        f = filters.ImportableModuleFilter(None)
        skip_parent = f._skip("parent")
        skip_both = f._skip("parent.child")

    # The parent module name is valid because it is not imported, only
    # discovered.
    assert skip_parent is True
    assert "parent" in f.found_modules

    # The child module name is not valid because the parent is
    # imported to find the child and that triggers the side-effect.
    assert skip_both is False
    assert "parent.child" not in f.found_modules


def test_importable_module_allows_interrupt(monkeypatch):
    def interrupt(name):
        raise KeyboardInterrupt

    monkeypatch.setattr(filters.importlib.util, "find_spec", interrupt)
    f = filters.ImportableModuleFilter(None)
    with pytest.raises(KeyboardInterrupt):
        f._skip("example.child")
    assert "example.child" not in f.sought_modules


def test_importable_module_with_system_exit(tmpdir):
    path = tmpdir.join("mytestmodule.py")
    path.write('raise SystemExit("exit as side-effect")\n')

    with import_path([str(tmpdir)] + sys.path):
        f = filters.ImportableModuleFilter(None)
        skip = f._skip("mytestmodule")

    # The filter does not actually import the module in this case, so
    # it shows up as a valid word.
    assert skip is True
    assert "mytestmodule" in f.found_modules


def test_version_filter_factory():
    factory = filters.VersionFilterFactory(
        version="10.0.1.dev100",
        release="10.0.1.dev100+gf84df246",
    )
    f = factory(None)
    for word in ("dev", "gf", "df"):
        assert f._skip(word)
    assert not f._skip("mispeling")


def test_version_filter_factory_empty():
    factory = filters.VersionFilterFactory(version="", release=None)
    f = factory(None)
    assert f.word_set == set()
    assert not f._skip("dev")


def test_repeated_contractions():
    tokenizer = filters.ContractionFilter(get_tokenizer("en_US", []))
    words = [word for word, _ in tokenizer("can't can't")]
    assert words == ["can", "not", "can", "not"]
    assert [word for word, _ in tokenizer("can't")] == ["can", "not"]
