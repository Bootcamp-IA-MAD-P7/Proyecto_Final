# Next beta tag for HEAD (CONTRIBUTING §9). Sourced by tags.yml and ci.yml; tested by test-version.sh.
# next_beta sets $tag (empty when the new commits neither change the version nor force one) and $reason.

# Commits that change the version: breaking, feat, fix or perf.
VERSIONED='^[a-z]+(\([^)]*\))?!:|^(feat|fix|perf)(\([^)]*\))?:'

# Change level of a commit range: major, minor, patch or none.
bump() {
  local log
  log=$(git log --format='%s%n%b' "$1")
  if grep -qE '^[a-z]+(\([^)]*\))?!:|^BREAKING[ -]CHANGE:' <<< "$log"; then echo major
  elif grep -qE '^feat(\([^)]*\))?:' <<< "$log"; then echo minor
  elif grep -qE '^(fix|perf)(\([^)]*\))?:' <<< "$log"; then echo patch
  else echo none
  fi
}

# Highest version that a `Release-As: X.Y.Z` footer asks for in a commit range, or nothing.
release_as() {
  git log --format='%b' "$1" \
    | sed -nE 's/^Release-As:[[:space:]]*((0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*))[[:space:]]*$/\1/p' \
    | sort -V | tail -n 1
}

# Succeeds when version $1 is greater than version $2.
newer() {
  [ "$1" != "$2" ] && [ "$(printf '%s\n%s\n' "$1" "$2" | sort -V | tail -n 1)" = "$1" ]
}

next_beta() {
  local prev range last types forced floor level version major minor patch n commits
  tag='' reason=''

  # Next stable version from the commit types since the last stable tag.
  last=$(git tag --list 'v[0-9]*' --sort=-v:refname | grep -v -- - | head -n 1 || true)
  types=$(bump "${last:+$last..}HEAD")
  if [ -z "$last" ]; then
    version=0.1.0
    level="first version"
  else
    IFS=. read -r major minor patch <<< "${last#v}"
    case "$types" in
      major)
        if [ "$major" -eq 0 ]; then minor=$((minor + 1)); else major=$((major + 1)); minor=0; fi
        patch=0 ;;
      minor) minor=$((minor + 1)); patch=0 ;;
      *) patch=$((patch + 1)) ;;
    esac
    version="$major.$minor.$patch"
    level="$types since $last"
  fi

  # A Release-As footer since the last stable tag can only raise the version: above the one the commit
  # types give or, when they give none, above the last stable one.
  forced=$(release_as "${last:+$last..}HEAD")
  if [ "$types" = none ]; then floor=${last#v}; else floor=$version; fi
  if [ -n "$forced" ] && newer "$forced" "$floor"; then
    version=$forced
    level="Release-As: $forced"
  else
    forced=''
  fi

  # Tag only when the commits since the last beta change the version or bring the footer that raises it.
  prev=$(git describe --tags --abbrev=0 --match 'v*-beta.*' 2>/dev/null || true)
  range="${prev:+$prev..}HEAD"
  if [ "$(bump "$range")" = none ] && { [ -z "$forced" ] || [ "$(release_as "$range")" != "$forced" ]; }; then
    return 0
  fi

  n=$(git tag --list "v$version-beta.*" | sed 's/.*-beta\.//' | sort -n | tail -n 1)
  tag="v$version-beta.$(( ${n:-0} + 1 ))"
  commits=$(git log --format='%s' "$range" | grep -E "$VERSIONED" | sed 's/^/- /' || true)
  reason="$level"$'\n'"$commits"
}
