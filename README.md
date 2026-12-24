<h1 align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/banners/ks_banner_dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="assets/banners/ks_banner_light.svg" />
    <img alt="Kiosk Satellite for Home Assistant" src="assets/banners/ks_banner_default.svg" width="650" />
  </picture>
</h1>

<p align="center">
<a href="https://github.com/TRusselo/lineageos-echo-plus-2-kiosk-satellite/releases"><img src="https://img.shields.io/github/v/release/TRusselo/lineageos-echo-plus-2-kiosk-satellite?label=Echo%20Plus%20(2nd%20gen)" alt="Echo Plus (2nd gen) release"></a>
</p>

A LineageOS 18.1 (Android 11) image for the Amazon Echo Plus (2nd gen), tuned to run [Kiosk Satellite](https://github.com/jxlarrea/kiosk-satellite) for Home Assistant. The Echo has no screen, so it runs Kiosk Satellite headless as a voice satellite, intercom and speaker. It is a port of [jxlarrea/lineageos-echo-kiosk-satellite](https://github.com/jxlarrea/lineageos-echo-kiosk-satellite), which has images for the Echo Dot and the Echo Show. For any other Echo, use that repository.

> [!WARNING]
> This is a new image, tested on one Echo so far. [What was tested](docs/echo-plus-2nd-gen.md#what-was-tested) lists what works and what nobody has tried yet.

<div align="center">

| Device | Codename | Model |
| --- | --- | --- |
| [Echo Plus (2nd gen)](docs/echo-plus-2nd-gen.md) | `lidar` | L9D29R |

</div>

The image leaves out what Kiosk Satellite never uses on this device, installs Kiosk Satellite on its first boot with every permission it needs and installs new releases of the image from this repository. The [guide](docs/echo-plus-2nd-gen.md) lists everything the image does.

## Installing

1. **Unlock the Echo and install TWRP.** [Unlocking](docs/echo-plus-2nd-gen-unlocking.md) covers both, and starting TWRP.
2. **Install the image** with the steps in the [guide](docs/echo-plus-2nd-gen.md#installing).

The images come from the [releases](https://github.com/TRusselo/lineageos-echo-plus-2-kiosk-satellite/releases), tagged with the codename, such as `lidar-2026.12.1`.

## Updating

Once the Echo runs the image, the image installs new releases over the air. Home Assistant shows a new release on the device's **Firmware** update entity. Kiosk Satellite shows it in its remote admin. The [guide](docs/echo-plus-2nd-gen.md#updating) covers the details. An Echo on a network without Internet access can [update from your own server](docs/offline-updates.md).

## Building

See [Building](docs/echo-plus-2nd-gen-building.md). Builds run in Docker from one LineageOS 18.1 tree.

## Related repositories

| Repository | What it has |
| --- | --- |
| [echo-plus-2-fastboot-twrp](https://github.com/TRusselo/echo-plus-2-fastboot-twrp) | The unlock, fastboot and TWRP |
| [echo-plus-2-lineageos-kernel](https://github.com/TRusselo/echo-plus-2-lineageos-kernel) | The kernel |
| [echo-zigbee-router](https://github.com/TRusselo/echo-zigbee-router) | A Kiosk Satellite plugin that pairs the Echo's Zigbee radio as a router, and the [source of the radio's firmware](https://github.com/TRusselo/echo-zigbee-router/tree/main/firmware) |
| [lineageos-echo-kiosk-satellite](https://github.com/jxlarrea/lineageos-echo-kiosk-satellite) | Upstream, for the Echo Dot and the Echo Show |

This repository keeps upstream's files for its other devices so that upstream's releases merge cleanly. It makes no images for them.

## Credits

- [jxlarrea](https://github.com/jxlarrea), for Kiosk Satellite, the Echo Dot (3rd gen) image this one is a port of, the Kiosk Satellite Edition layer and these docs, which follow the upstream ones. You can support that work through [Buy Me a Coffee](https://buymeacoffee.com/jxlarrea).
- [R0rt1z2](https://github.com/R0rt1z2), for [kaeru](https://github.com/R0rt1z2/kaeru) and [kamakiri](https://github.com/R0rt1z2/kamakiri), which the unlock builds on, and the LineageOS 18.1 work in [amazon-oss](https://github.com/amazon-oss).
- [Tripton](https://github.com/Tripton), for [echo-plus-2-root](https://github.com/Tripton/echo-plus-2-root) and finding the USB contacts.
- [hkfuertes](https://github.com/hkfuertes), for the [CM14.1 port](https://github.com/hkfuertes/amazon_device_biscuit) of the Echo Dot, which BiscuitService, the light ring daemon and the light sensor HAL came from.

[Credits](docs/credits.md) records what each one's work brought to upstream's images.

## License

This repository's own code and docs are licensed under the [Apache License 2.0](LICENSE). A patch in `patches/` stays under the license of the project it changes, such as GPL-2.0 for the kernel patches. Amazon's firmware that some patches carry remains Amazon's.

[Kiosk Satellite](https://github.com/jxlarrea/kiosk-satellite), the application the images run, is not part of this repository and has its own license, [CC BY-NC-ND 4.0](https://github.com/jxlarrea/kiosk-satellite/blob/main/LICENSE). The images download its official release during setup.
