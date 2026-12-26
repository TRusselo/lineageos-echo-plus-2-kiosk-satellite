# Echo Plus (2nd gen) changelog

All notable changes to the Echo Plus (2nd gen) (`lidar`) image are documented here.

## 2026.12.2 - 2026-12-26

### Updated
- Everything in upstream's [donut-2026.12.5](https://github.com/jxlarrea/lineageos-echo-kiosk-satellite/releases/tag/donut-2026.12.5) that applies to the Echo Plus (2nd gen). The Echo Dot's new 4-microphone beamforming is not in it: it is made for that Echo's microphones.

## 2026.12.1 - 2026-12-24

### Added
- **First LineageOS 18.1 image for the Echo Plus (2nd gen)**, ported from the Echo Dot (3rd gen) (`donut`) image. It has the speaker with Fire OS's tuning, the line out jack, the seven microphones, Wi-Fi, Bluetooth, the light ring, the buttons, the light sensor and the Zigbee radio's own firmware started at boot. Tested on one Echo, see the [guide](docs/echo-plus-2nd-gen.md#what-was-tested).
- **`lidar-zigbeed`, which lets apps pair the Zigbee radio.** With router firmware that takes commands, an app can ask it to pair, to leave its network and for its state through `/dev/socket/lidar_zigbee`.
