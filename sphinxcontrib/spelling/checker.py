#
# Copyright (c) 2010 Doug Hellmann.  All rights reserved.
#
"""Spelling checker extension for Sphinx."""

try:
    import enchant
    from enchant.tokenize import get_tokenizer
except ImportError as imp_exc:
    enchant_import_error = imp_exc
else:
    enchant_import_error = None


class SpellingChecker:
    """Checks the spelling of blocks of text.

    Uses options defined in the sphinx configuration file to control
    the checking and filtering behavior.
    """

    def __init__(
        self,
        lang,
        suggest,
        word_list_filename,
        tokenizer_lang="en_US",
        filters=None,
        context_line=False,
        post_filters=None,
    ):
        if enchant_import_error is not None:
            raise RuntimeError(
                "Cannot instantiate SpellingChecker without PyEnchant installed",
            ) from enchant_import_error
        if filters is None:
            filters = []
        if isinstance(lang, str):
            languages = lang.split(",")
        elif isinstance(lang, (list, tuple)):
            languages = lang
        else:
            raise TypeError("spelling_lang must be a language code or a list of codes")

        normalized_languages = []
        for language in languages:
            if not isinstance(language, str) or not language.strip():
                raise ValueError("spelling_lang must not contain empty language codes")
            language = language.strip()
            if language not in normalized_languages:
                normalized_languages.append(language)
        if not normalized_languages:
            raise ValueError("spelling_lang must contain at least one language code")

        self.dictionaries = [
            enchant.DictWithPWL(language, word_list_filename)
            for language in normalized_languages
        ]
        self.tokenizer = get_tokenizer(tokenizer_lang, filters=filters)
        if post_filters:
            self.tokenizer = self._with_filters(post_filters)
        self.original_tokenizer = self.tokenizer
        self._previous_tokenizers = []
        self.suggest = suggest
        self.context_line = context_line

    def _with_filters(self, new_filters):
        t = self.tokenizer
        for f in new_filters:
            t = f(t)
        return t

    def push_filters(self, new_filters):
        """Add a group of filters to the tokenizer chain."""
        tokenizer = self._with_filters(new_filters)
        self._previous_tokenizers.append(self.tokenizer)
        self.tokenizer = tokenizer

    def pop_filters(self):
        """Remove the filters pushed during the last call to push_filters()."""
        if self._previous_tokenizers:
            self.tokenizer = self._previous_tokenizers.pop()
        else:
            self.tokenizer = self.original_tokenizer

    def check(self, text):
        """Yields bad words and suggested alternate spellings."""
        for word, suggestions, line, line_offset, _column in self.check_locations(text):
            yield word, suggestions, line, line_offset

    def check_locations(self, text):
        """Yields bad words, suggestions, line text, line offset, and 1-based column."""
        for word, pos in self.tokenizer(text):
            if any(dictionary.check(word) for dictionary in self.dictionaries):
                continue

            suggestions = []
            if self.suggest:
                suggestions = list(
                    dict.fromkeys(
                        suggestion
                        for dictionary in self.dictionaries
                        for suggestion in dictionary.suggest(word)
                    )
                )
            line = line_of_index(text, pos) if self.context_line else ""
            line_offset = text.count("\n", 0, pos)
            column = column_of_index(text, pos)

            yield word, suggestions, line, line_offset, column


def _line_start_of_index(text, index):
    try:
        return text.rindex("\n", 0, index) + 1
    except ValueError:
        return 0


def line_of_index(text, index):
    line_start = _line_start_of_index(text, index)
    try:
        line_end = text.index("\n", index)
    except ValueError:
        line_end = len(text)

    return text[line_start:line_end]


def column_of_index(text, index):
    """Return the 1-based column number of index within its line."""
    return index - _line_start_of_index(text, index) + 1
