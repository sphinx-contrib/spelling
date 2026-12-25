#
# Copyright (c) 2010 Doug Hellmann.  All rights reserved.
#
"""Tests for SpellingChecker."""

import os

import pytest

from sphinxcontrib.spelling import checker as checker_module
from sphinxcontrib.spelling.checker import (
    SpellingChecker,
    column_of_index,
    line_of_index,
)
from sphinxcontrib.spelling.filters import IgnoreWordsFilterFactory


def test_nested_filters_restore_one_level_at_a_time():
    checker = SpellingChecker(
        lang="en_US",
        suggest=False,
        word_list_filename=None,
        post_filters=[IgnoreWordsFilterFactory(["base"])],
    )

    def words():
        return [word for word, _ in checker.tokenizer("base outer inner")]

    checker.push_filters([IgnoreWordsFilterFactory(["outer"])])
    checker.push_filters([IgnoreWordsFilterFactory(["inner"])])
    assert words() == []
    checker.pop_filters()
    assert words() == ["inner"]
    checker.pop_filters()
    assert words() == ["outer", "inner"]
    checker.pop_filters()
    assert words() == ["outer", "inner"]


def test_errors_only():
    checker = SpellingChecker(
        lang="en_US",
        suggest=False,
        word_list_filename=None,
    )
    for word, suggestions, line, offset in checker.check("This txt is wrong"):
        assert not suggestions, "Suggesting"
        assert word == "txt"
        assert line == ""
        assert offset == 0


def test_with_suggestions():
    checker = SpellingChecker(
        lang="en_US",
        suggest=True,
        word_list_filename=None,
    )
    for word, suggestions, line, offset in checker.check("This txt is wrong"):
        assert suggestions, "Not suggesting"
        assert word == "txt"
        assert line == ""
        assert offset == 0


def test_with_multiple_languages(monkeypatch):
    class Dictionary:
        def __init__(self, words, suggestions):
            self.words = words
            self.suggestions = suggestions

        def check(self, word):
            return word in self.words

        def suggest(self, word):
            return self.suggestions.get(word, [])

    dictionaries = {
        "en_US": Dictionary({"hello"}, {"blorf": ["blorp", "blurf"]}),
        "fr_CH": Dictionary({"bonjour"}, {"blorf": ["blurf", "blarf"]}),
    }
    created_languages = []

    def create_dictionary(language, _word_list_filename):
        created_languages.append(language)
        return dictionaries[language]

    monkeypatch.setattr(checker_module.enchant, "DictWithPWL", create_dictionary)
    checker = SpellingChecker(
        lang=["en_US", "fr_CH"],
        suggest=True,
        word_list_filename=None,
    )

    results = list(checker.check("hello bonjour blorf"))

    assert created_languages == ["en_US", "fr_CH"]
    assert results == [("blorf", ["blorp", "blurf", "blarf"], "", 0)]


def test_normalizes_comma_separated_languages(monkeypatch):
    created_languages = []

    def create_dictionary(language, _word_list_filename):
        created_languages.append(language)
        return object()

    monkeypatch.setattr(checker_module.enchant, "DictWithPWL", create_dictionary)
    SpellingChecker(
        lang="en_US, fr_CH,en_US",
        suggest=False,
        word_list_filename=None,
    )

    assert created_languages == ["en_US", "fr_CH"]


@pytest.mark.parametrize("languages", [[], ""])
def test_rejects_empty_language_configuration(languages):
    with pytest.raises(ValueError, match="spelling_lang"):
        SpellingChecker(
            lang=languages,
            suggest=False,
            word_list_filename=None,
        )


def test_rejects_invalid_language_configuration_type():
    with pytest.raises(TypeError, match="spelling_lang"):
        SpellingChecker(
            lang=None,
            suggest=False,
            word_list_filename=None,
        )


def test_with_wordlist():
    checker = SpellingChecker(
        lang="en_US",
        suggest=False,
        word_list_filename=os.path.join(os.path.dirname(__file__), "test_wordlist.txt"),
    )
    words = [
        word for word, suggestions, line, offset in checker.check("This txt is wrong")
    ]
    assert not words, "Did not use personal word list file"


def test_with_context_line():
    checker = SpellingChecker(
        lang="en_US",
        suggest=False,
        word_list_filename=None,
        context_line=True,
    )

    text = "Line one\nThis txt is wrong\nLine two"
    for word, suggestions, line, offset in checker.check(text):
        assert not suggestions, "Suggesting"
        assert word == "txt"
        assert line == "This txt is wrong"
        assert offset == 1


def test_line_of_index_one_line():
    text = "foo bar baz"
    assert line_of_index(text, 0) == text
    assert line_of_index(text, 5) == text
    assert line_of_index(text, len(text)) == text


def test_line_of_index_multi_line():
    text = "\nfoo\n\nbar baz\n"

    assert line_of_index(text, 0) == ""

    assert line_of_index(text, 1) == "foo"
    assert line_of_index(text, 2) == "foo"
    assert line_of_index(text, 3) == "foo"
    assert line_of_index(text, 4) == "foo"

    assert line_of_index(text, 5) == ""

    assert line_of_index(text, 6) == "bar baz"
    assert line_of_index(text, 12) == "bar baz"
    assert line_of_index(text, 13) == "bar baz"

    assert line_of_index(text, 14) == ""


def test_column_of_index():
    text = "Line one\nThis txt is wrong"
    assert column_of_index(text, 0) == 1
    assert column_of_index(text, 4) == 5
    assert column_of_index(text, 9) == 1
    assert column_of_index(text, 14) == 6


def test_check_locations_column():
    checker = SpellingChecker(
        lang="en_US",
        suggest=False,
        word_list_filename=None,
        context_line=True,
    )
    text = "Line one\nThis might not be mispeling yet"
    results = list(checker.check_locations(text))
    assert results == [("mispeling", [], "This might not be mispeling yet", 1, 19)]
