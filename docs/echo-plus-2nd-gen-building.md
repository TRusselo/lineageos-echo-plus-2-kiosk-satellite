# Building the Echo Plus (2nd gen) image

Builds run in Docker from one LineageOS 18.1 tree. [Building](building.md) is upstream's guide to the layout, the patches and the memory limits, which all apply here. This page covers what `lidar` adds.

## Building an image

The source tree and build output take well over 100 GB. `workspace` can be a symlink to a larger disk, or set `ECHO_WORKSPACE`.

```sh
make docker
make sync
scripts/extract-lidar-blobs.sh system_a.img boot_a.img
make lidar
docker logs -f lineage-18.1-lidar-build
make check DEVICE=lidar
```

The zip lands in `workspace/lineage-18.1/out/target/product/lidar/`.

To build in a container that already holds the whole repository, such as on an Unraid server, run `IN_CONTAINER=1 DEVICE=lidar scripts/build.sh` inside it. Set `BUILD_MEMORY`, `BUILD_JOBS` and `BUILD_HIGHMEM_JOBS` to fit the container's limits.

## Files from the Echo

`scripts/extract-lidar-blobs.sh` needs dumps of the Echo's own Fire OS 6.5.7.1 (NS6571/6208) system and boot partitions once. It keeps copies in the workspace, and every build runs it again. None of Amazon's files are in this repository, only their checksums.

| What | Where from |
| --- | --- |
| Wi-Fi and Bluetooth firmware and calibration | The system dump, checked against `blobs/lidar/radio.txt` |
| The kernel and its modules | The release of [echo-plus-2-lineageos-kernel](https://github.com/TRusselo/echo-plus-2-lineageos-kernel) that `blobs/lidar/kernel.txt` pins |
| Device trees and MediaTek's kernel header | The boot dump (`scripts/pack-lidar-kernel.py`) |

`make check DEVICE=lidar` fails if the image has another kernel, other firmware or other load addresses.

## Releases

Releases are tagged with the codename and the release, such as `lidar-2026.12.1`. Each has the zip, its `.sig` and its `.sha256`. The Echo checks the signature with the public key in `common/dot/ota/release-key.pem` before it installs an update.

A GitLab pipeline (`.gitlab-ci.yml`, `scripts/ci/`) makes them:

1. It looks for a new `donut-` release of [upstream](https://github.com/jxlarrea/lineageos-echo-kiosk-satellite), whose Echo Dot (3rd gen) is closest to this Echo.
2. It merges that release. `lidar`'s files began as a copy of `donut`'s, so `port-donut.py` carries donut's own changes over as well. If either clashes with changes made here, the pipeline stops.
3. It gives [the changelog](../CHANGELOG-lidar.md) the next release and runs `make test`, a clean build and `make check`.
4. It signs the zip and publishes the release on GitHub.

Start the pipeline by hand with `FORCE=1` to release changes made here. `PUBLISH=0` stops before step 4. By hand, the steps are the ones in upstream's [Releases](building.md#releases), with `lidar` as the device.
