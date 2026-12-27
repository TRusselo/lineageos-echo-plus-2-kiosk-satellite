#!/usr/bin/env bash
# The pipeline's build job: follow upstream, build, check, and leave the
# image and its commit in $RELEASES/<release>. Writes release.env, whose
# RELEASE is empty when there is nothing new.
set -euo pipefail

cd "$(dirname "$0")/../.."
START="$(pwd)"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
echo "RELEASE=" >"$START/release.env"
: >"$START/build-tail.log"

# A clean clone, so the job's own files never count as uncommitted changes.
git clone -q "$START" "$WORK/repo"
cd "$WORK/repo"
git config user.name "$(git -C "$START" config user.name)"
git config user.email "$(git -C "$START" config user.email)"
# Edits made on GitHub itself. Without them the release could not be pushed.
git fetch -q "https://github.com/${GITHUB_REPO:-TRusselo/lineageos-echo-plus-2-kiosk-satellite}.git" main
git merge -q --no-edit FETCH_HEAD
status=0
scripts/ci/follow-upstream.sh || status=$?
[[ $status -eq 3 ]] && exit 0
[[ $status -eq 0 ]] || exit "$status"

eval "$(sed -n '/^release_version()/,/^}/p' scripts/build.sh)"
release="$(REPO_ROOT=. DEVICE=lidar release_version)"
[[ "$release" =~ ^[0-9]{4}\.[0-9]{1,2}\.[0-9]+-r[0-9]+$ ]] || { echo "ERROR: odd release: $release" >&2; exit 1; }

# The wake word test builds with the source tree's jsoncpp: the image has none.
LINEAGE_TREE="$ECHO_WORKSPACE/lineage-18.1" make test

# Another device's pipeline can build in the same tree. One at a time.
exec 9>"$ECHO_WORKSPACE/tree.lock"
flock 9

# The tree only needs a sync when upstream moved a pinned project.
pins="$(sha256sum manifest/lock.xml | cut -d' ' -f1)"
if [[ "$(cat "$ECHO_WORKSPACE/synced-lock" 2>/dev/null || true)" != "$pins" ]]; then
  scripts/sync.sh
  echo "$pins" >"$ECHO_WORKSPACE/synced-lock"
fi

if ! IN_CONTAINER=1 CLEAN=1 DEVICE=lidar BUILD_MEMORY="${BUILD_MEMORY:-22g}" \
  BUILD_JOBS="${BUILD_JOBS:-8}" BUILD_HIGHMEM_JOBS="${BUILD_HIGHMEM_JOBS:-2}" \
  scripts/build.sh >"$ECHO_WORKSPACE/ci-build.log" 2>&1; then
  tail -n 200 "$ECHO_WORKSPACE/ci-build.log" | tee "$START/build-tail.log"
  exit 1
fi
tail -n 20 "$ECHO_WORKSPACE/ci-build.log" | tee "$START/build-tail.log"
DEVICE=lidar scripts/check-image.sh

out="$RELEASES/$release"
name="lineageos-echo-plus-2-kiosk-satellite-$release-lidar.zip"
rm -rf "$out"
mkdir -p "$out"
cp "$(ls -t "$ECHO_WORKSPACE"/lineage-18.1/out/target/product/lidar/lineage-18.1-*-lidar.zip | head -n 1)" "$out/$name"
(cd "$out" && sha256sum "$name" >"$name.sha256")
git bundle create -q "$out/repo.bundle" HEAD
python3 scripts/ci/next-release.py notes >"$out/notes.md"
echo "RELEASE=$release" >"$START/release.env"
echo "Built $release"
