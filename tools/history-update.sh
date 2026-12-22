#!/usr/bin/env bash

set -x

# A pre-commit hook runs before the staged change is included in git history.
if ! git diff --cached --quiet -- docs/source/history.rst; then
    echo "Found a staged change to the history file."
    exit 0
fi

git remote -v

git branch -a | cat -

# We only look at the files that have changed in the current PR, to
# avoid problems when the template is changed in a way that is
# incompatible with existing documents.
if git log --name-only --pretty= "origin/main.." -- \
        | grep -q '^docs/source/history.rst$'; then
    echo "Found a change to history file."
    exit 0
fi

echo "PRs must include a change in docs/source/history.rst"
exit 1
