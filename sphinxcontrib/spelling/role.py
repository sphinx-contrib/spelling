from docutils import nodes

from . import directive


def spelling_word(role, rawtext, text, lineno, inliner, options=None, content=None):
    """Let the user indicate that inline text is spelled correctly."""
    if content is None:
        content = []
    if options is None:
        options = {}
    env = inliner.document.settings.env
    docname = env.docname
    good_words = text.split()
    directive.add_good_words_to_document(env, docname, good_words)
    node = nodes.Text(text)
    return [node], []


def spelling_ignore(role, rawtext, text, lineno, inliner, options=None, content=None):
    """Let the user indicate that inline text is to not be spellchecked."""
    if content is None:
        content = []
    if options is None:
        options = {}
    node = nodes.inline(rawtext, text, spelling_ignore=True)
    return [node], []
