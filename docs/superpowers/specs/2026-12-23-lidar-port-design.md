# Echo Plus (2nd gen) port: design

**Goal:** a LineageOS 18.1 image that runs Kiosk Satellite on `lidar`. OS only: the kernel and the unlock are finished elsewhere and are used as they are.

**Approaches**
- *Port `donut` inside jxlarrea's repository (chosen).* Same chip, radio, partitions, slot layout, TWRP version and light ring interface. Upstream changes can still be merged.
- *Start from plain LineageOS.* Repeats the work `donut` already has.
- *Install the `donut` image as it is.* Wrong sound card, device trees and radio calibration.

**Decisions**
- The kernel is the pinned `v0.1.0` release, packed as in the test image that boots: MediaTek header, `Image.gz`, the five lidar device trees.
- Amazon's files stay out of the repository. Only checksums and the extraction script are in it.
- Updates come from this repository and are checked with its own key.
- Root mounts through `android-verity`. The unlocked bootloader passes `androidboot.veritymode=disabled`, with which the kernel maps the partition as it is.
- Builds run in one container on Unraid, limited to 12 CPUs and 22 GB.

**Not included:** flashing, publishing a release, scheduled builds.
