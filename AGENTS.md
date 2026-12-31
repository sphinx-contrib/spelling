## Preparing releases

To prepare a release:

1. Show the user detailed list of changes since the last tag. Show each commit's title and summarize the changes after the list.
2. Ask the user for a version number for the release. The project uses semver, so propose a value but ask the user to confirm or give another value.
3. Create and check out a branch 'release-$version'
4. Add a new version heading to 'docs/source/history.rst' and write concise release notes for the merged changes since the last release.
5. Attribute each change in 'docs/source/history.rst' to its contributor.
6. Commit the change and propose a PR.
   - Sign the commit with GPG.
   - Do not use `--no-gpg-sign`.
   - Watch the PR yourself by polling its status every 60 seconds until it merges; do not ask the user to notify you.
7. After the PR is merged (confirm its state is merged, not merely closed), check out 'main' and update it with `git pull --ff-only origin main`.
   - Verify that 'main' contains the PR's merge commit, then tag the release commit with the version.
   - Create an annotated, GPG-signed tag with `git tag -s $version -m "Release $version"`.
   - Verify signatures before pushing: `git verify-commit HEAD` and `git verify-tag $version`.
   - Confirm the tag points to the intended release commit.
8. Push the tag to the origin repository to trigger the release.
   - Confirm the tag is present on origin and monitor the release workflow until it completes.
   - Report whether the workflow succeeded; surface any failure rather than treating the tag push as proof of a successful release.

## Running project commands

Use `uv` to run Python project commands. For example, run tests with
`uv run pytest` and update the dependency lockfile with `uv lock`.
