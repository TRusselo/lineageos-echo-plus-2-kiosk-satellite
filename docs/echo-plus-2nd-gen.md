# Echo Plus (2nd gen)

A LineageOS 18.1 (Android 11) image for the 2nd generation Echo Plus (`lidar`), model L9D29R, tuned to run [Kiosk Satellite](https://github.com/jxlarrea/kiosk-satellite) without a screen. It is a port of [jxlarrea](https://github.com/jxlarrea)'s Echo Dot (3rd gen) image, which has the same MT8167 chip and the same MT7668 Wi-Fi and Bluetooth.

> [!WARNING]
> No release has been tested on hardware yet.

## What differs from the Echo Dot (3rd gen)

| Part | Here |
| --- | --- |
| Kernel | A pinned release of [echo-plus-2-lineageos-kernel](https://github.com/TRusselo/echo-plus-2-lineageos-kernel), with the device trees from the Echo's own boot image |
| Speaker | TLV320AIC3204 codec, with the filter settings Fire OS uses for this speaker |
| Line out | The codec's headphone outputs. The speaker is off while something is plugged in |
| Microphones | Seven, on four TLV320AIC3101 converters. `persist.lidar.mic` picks the one Android hears, `0` to `6` |
| Light sensor | TSL2540 |
| Zigbee | `lidar-zigbee` starts the radio's own firmware at boot. It never writes to the radio |
| Wi-Fi and Bluetooth | The Echo Plus's own calibration files |

## Names that say biscuit

This device is `lidar`. `biscuit` is the Echo Dot (2nd gen), which the shared service for Echos without a screen was first written for. Kiosk Satellite finds that service by its exact names, such as `com.amazon.biscuit.service` and `ro.biscuit.ota`, so they stay as they are here. The light ring daemon, the sensor HAL and the `biscuit_service` command come from the same shared code.

## Before you start

- The Echo unlocked, with TWRP 3.7.0_9-0 in its `swdl` partition.
- adb over the USB wires inside the case, which the unlock needs too.
- A full backup. Installing erases Fire OS's data and replaces the boot and system partitions of the active slot.

## Installing

1. Start TWRP with `adb reboot recovery` or, from fastboot, `fastboot reboot recovery`. Then check it:

   ```sh
   adb shell getprop ro.twrp.version
   adb shell bcbtool get_active
   ```

   The first must print `3.7.0_9-0`. The second prints the slot the image goes into.

2. Erase the data and install. If the install prints an error or `assert failed`, do not reboot:

   ```sh
   adb shell twrp wipe cache
   adb shell twrp wipe data
   adb push <image>.zip /sdcard/update.zip
   adb shell twrp install /sdcard/update.zip
   adb reboot
   ```

3. The Echo has booted once `adb shell getprop sys.boot_completed` prints `1`. If TWRP starts again instead, run `adb reboot` once more.

4. Join Wi-Fi. Kiosk Satellite then installs by itself:

   ```sh
   adb shell "biscuit_service wifi connect '<ssid>' '<password>'"
   adb logcat -s ks-install
   ```

Leave the other slot alone until this one boots and works. After that, install into it too: `adb shell bcbtool set_active <a or b>` in TWRP, `adb reboot recovery`, then install again without the wipes. System updates write slot A first, then slot B.

## Building

`scripts/extract-lidar-blobs.sh` needs dumps of the Echo's own Fire OS 6.5.7.1 (NS6571/6208) system and boot partitions once. Then:

```sh
make docker
make sync
scripts/extract-lidar-blobs.sh system.img boot.img
make lidar
make check DEVICE=lidar
```

To build in a container that already holds the whole repository, such as on an Unraid server, run `IN_CONTAINER=1 DEVICE=lidar scripts/build.sh` inside it. Set `BUILD_MEMORY`, `BUILD_JOBS` and `BUILD_HIGHMEM_JOBS` to fit the container's limits. See [Building](building.md) for the rest.
