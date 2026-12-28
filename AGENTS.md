## Preparing releases

To prepare a release:

1. Show the user detailed list of changes since the last tag. Show each commit's title and summarize the changes after the list.
2. Ask for a version number. The project uses semver, so propose a value but ask the user to confirm or give another value.
3. Create and check out a branch 'release-$version'
4. Update 'docs/source/history.rst' to change the existing "Next" heading to that version number.
5. Add a new "Next" section before the newly numbered section, so "Next" is the first release-history section and appears above every numbered release section.
6. Attribute each change in 'docs/source/history.rst' to its contributor.
7. Commit the change and propose a PR.
   - Sign the commit with GPG.
   - Do not use `--no-gpg-sign`.
8. When the PR merges, check out the 'main' branch and tag it with the version.
   - Create an annotated, GPG-signed tag with `git tag -s $version -m "Release $version"`.
   - Verify signatures before pushing: `git verify-commit HEAD` and `git verify-tag $version`.
9. Push the tag up to the origin repository to trigger the release.

## Running project commands

Use `uv` to run Python project commands. For example, run tests with
`uv run pytest` and update the dependency lockfile with `uv lock`.
