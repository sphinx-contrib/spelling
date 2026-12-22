## Preparing releases

To prepare a release:

1. Show the user the changes since the last tag and ask for a version number. The project uses semver, so propose a value but ask the user to confirm or give another value.
2. Create and check out a branch 'release-$version'
3. Update 'docs/source/history.rst' to change the heading "Next" to that version number.
4. Commit the change and propose a PR.
   - Sign the commit with GPG.
   - Do not use `--no-gpg-sign`.
5. When the PR merges, check out the 'main' branch and tag it with the version.
   - Create an annotated, GPG-signed tag with `git tag -s $version -m "Release $version"`.
   - Verify signatures before pushing: `git verify-commit HEAD` and `git verify-tag $version`.
6. Push the tag up to the origin repository to trigger the release.
