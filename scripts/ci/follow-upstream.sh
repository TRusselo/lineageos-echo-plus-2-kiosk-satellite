#!/usr/bin/env bash
# Take upstream's newest donut release into this repository and commit it as
# the next lidar release. Nothing is pushed here.
#
# usage: scripts/ci/follow-upstream.sh
#
# donut is the Echo closest to lidar, so its releases are the ones to follow.
# Exits 0 with a new commit, 3 when there is nothing new, and 1 when upstream
# clashes with lidar's changes. FORCE=1 makes a release without a new
# upstream one, for changes made here.
set -euo pipefail

UPSTREAM="${UPSTREAM:-https://github.com/jxlarrea/lineageos-echo-kiosk-satellite.git}"
cd "$(dirname "$0")/../.."
[[ -z "$(git status --porcelain)" ]] || { echo "ERROR: uncommitted changes" >&2; exit 1; }

git fetch -q --no-tags "$UPSTREAM" '+refs/tags/donut-*:refs/upstream/donut-*'
newest="$(git for-each-ref --format='%(refname:lstrip=2)' --sort=-v:refname 'refs/upstream/donut-*' | head -n 1)"
[[ -n "$newest" ]] || { echo "ERROR: upstream has no donut release" >&2; exit 1; }
commit="$(git rev-parse "refs/upstream/$newest^{commit}")"

# The newest one that is already in, to list only what is new.
previous="$(git for-each-ref --merged HEAD --format='%(refname:lstrip=2)' --sort=-v:refname 'refs/upstream/donut-*' | head -n 1)"

tag=""
if git merge-base --is-ancestor "$commit" HEAD; then
  if [[ "${FORCE:-0}" != 1 ]]; then
    echo "Nothing new: $newest is already in."
    exit 3
  fi
else
  tag="$newest"
  base="$(git merge-base HEAD "$commit")"
  # README.md is this repository's own (.gitattributes).
  git config merge.ours.driver true
  if ! git merge -q --no-commit --no-ff "$commit"; then
    echo "ERROR: $newest does not merge:" >&2
    git diff --name-only --diff-filter=U >&2
    exit 1
  fi
  python3 scripts/ci/port-donut.py "$base" "$commit"
fi

release="$(python3 scripts/ci/next-release.py release "$tag" "$previous")"
git add -A
git commit -q -m "Release $release for the Echo Plus (2nd gen)${tag:+ with upstream $tag}"
echo "Release $release${tag:+ with $tag}"
