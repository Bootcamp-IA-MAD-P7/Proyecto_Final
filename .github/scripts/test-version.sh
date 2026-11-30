#!/usr/bin/env bash
# Regression test of version.sh (CONTRIBUTING §9): the beta tag that each merge into dev creates, as tags.yml
# does, from the commit types and the Release-As footer. Run with make ci-version-regression.
set -euo pipefail

version_script="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/version.sh"
temporary_dir=$(mktemp -d)
trap 'cd / && rm -rf "$temporary_dir"' EXIT

# shellcheck source=version.sh
source "$version_script"

failures=0

# new_repository <name>: an empty repository to replay a history in.
new_repository() {
  mkdir "$temporary_dir/$1"
  cd "$temporary_dir/$1"
  git init -q -b main
  git config user.name test
  git config user.email test@example.com
  git config commit.gpgsign false
  git config tag.gpgsign false
  git config core.hooksPath .no-hooks
}

# merge <message>: an empty commit, like a PR merged into dev.
merge() { git commit -q --allow-empty -m "$1"; }

# expect <tag>: next_beta gives that tag ('' for none) and, if it gives one, tags HEAD as tags.yml does.
expect() {
  next_beta
  if [ "$tag" != "$1" ]; then
    echo "After '$(git log -1 --format=%s)': expected '${1:-no tag}', got '${tag:-no tag}'" >&2
    failures=$((failures + 1))
  fi
  if [ -n "$tag" ]; then git tag "$tag"; fi
}

# release <version>: the stable tag that a promotion to main creates.
release() { git tag "$1"; }

# Commit types, from the first beta to a new major version, and footers that do not raise the version.
new_repository types
merge "chore: start the repository"
expect ''
merge "feat: add the first capability"
expect v0.1.0-beta.1
merge "docs: explain the first capability"
expect ''
merge "fix: correct the first capability"
expect v0.1.0-beta.2
release v0.1.0

merge "feat: add the second capability"
expect v0.2.0-beta.1
merge "fix: correct the second capability"
expect v0.2.0-beta.2
release v0.2.0

merge "fix: correct a released capability"
expect v0.2.1-beta.1
merge "feat(api)!: change the contract"
expect v0.3.0-beta.1

merge $'chore: release 1.0.0\n\nRelease-As: 1.0.0'
expect v1.0.0-beta.1
merge "feat: add the last capability before 1.0.0"
expect v1.0.0-beta.2
release v1.0.0

merge $'chore: try to force an older version\n\nRelease-As: 0.3.0'
expect ''
merge $'chore: use a version with leading zeros\n\nRelease-As: 03.0.0'
expect ''
merge "feat: add a capability after 1.0.0"
expect v1.1.0-beta.1
merge "feat(api)!: change the contract again"
expect v2.0.0-beta.1
merge $'chore: try to force a version below the next one\n\nRelease-As: 1.5.0'
expect ''
merge "fix: correct the new contract"
expect v2.0.0-beta.2

# Release-As before the first stable tag, several footers and a footer equal to the last stable tag.
new_repository release-as
merge "chore: start the repository"
expect ''
merge $'chore: release 1.0.0\n\nRelease-As: 1.0.0'
expect v1.0.0-beta.1
merge "docs: describe the release"
expect ''
merge $'chore: ask for a lower version\n\nRelease-As: 0.9.0'
expect ''
merge "fix: correct before the release"
expect v1.0.0-beta.2
merge $'chore: raise the release\n\nRelease-As: 1.2.0'
expect v1.2.0-beta.1
merge $'chore: raise the release again\n\nRelease-As: 1.10.0'
expect v1.10.0-beta.1
release v1.10.0

merge $'chore: repeat the released version\n\nRelease-As: 1.10.0'
expect ''
merge "build: update a dependency"
expect ''
merge $'chore: publish the dependency update\n\nRelease-As: 1.10.1'
expect v1.10.1-beta.1
merge "fix: correct after the release"
expect v1.10.1-beta.2

# Release-As of the first version, with no commit that changes the version.
new_repository first-version
merge "docs: write the documentation"
expect ''
merge $'chore: publish the documentation\n\nRelease-As: 0.1.0'
expect v0.1.0-beta.1

if [ "$failures" -ne 0 ]; then
  echo "version.sh: $failures unexpected tags" >&2
  exit 1
fi
echo "version.sh: every beta tag is the expected one"
