# Echo Plus (2nd gen) changelog

All notable changes to the Echo Plus (2nd gen) (`lidar`) image are documented here.

## 2026.12.6-r1 - 2026-12-30

### From upstream's [donut-2026.12.6](https://github.com/jxlarrea/lineageos-echo-kiosk-satellite/releases/tag/donut-2026.12.6)
- Fixed: **Bluetooth LE iBeacon broadcasting and offloaded BLE scan filtering.** The Bluetooth stack was built with Android 11's `BLE_VND_INCLUDED` flag off, so `HCI_BLE_VENDOR_CAP` (`0xFD53`) was never queried and `isMultipleAdvertisementSupported()` always returned `false`. `BLE_VND_INCLUDED` and Bluetooth 5 advertising set count reporting are now enabled, exposing the controller's multi-advertising slots for iBeacon broadcasting in Kiosk Satellite as well as offloaded BLE scan filters and RPA offloading for the Bluetooth proxy.

## 2026.12.5-r1 - 2026-12-29

### Changed
- **Release numbers follow upstream's.** A release has the number of upstream's Echo Dot (3rd gen) release in it and a count of the builds of it here: 2026.12.5-r1 is the first with 2026.12.5, 2026.12.5-r2 the next. The Echo's updater knows this order.
- **Kiosk Satellite shows this image's own name and source.** With Kiosk Satellite 2026.12.42 or newer, Settings > About > System and Home Assistant's Firmware entity say "LineageOS for the Echo Plus (2nd gen)", and the source link opens this repository. They named the Echo Dot's image before.

## 2026.12.2 - 2026-12-26

### From upstream's [donut-2026.12.5](https://github.com/jxlarrea/lineageos-echo-kiosk-satellite/releases/tag/donut-2026.12.5)
- Fixed: **pryond loads Pryon libraries with extra dependencies** ([kiosk-satellite#2146](https://github.com/jxlarrea/kiosk-satellite/issues/2146)). pryond loaded a fixed list of 14 helper libraries before `libpryon.so`, so a Pryon dump from a newer Fire OS build that also linked `libace_common.so` and `libacenna_client.so` reported `"available":true` in `pryond status` and then failed to load. pryond now reads each library's `DT_NEEDED` dependencies directly, reports any missing dependency in `pryond status`, loads every non-system dependency from `/data/pryon/lib` in order and writes load errors to logcat under `pryond`.
- Not in it: the Echo Dot's new 4-microphone beamforming, which is made for that Echo's microphones.

## 2026.12.1 - 2026-12-24

### Added
- **First LineageOS 18.1 image for the Echo Plus (2nd gen)**, ported from the Echo Dot (3rd gen) (`donut`) image. It has the speaker with Fire OS's tuning, the line out jack, the seven microphones, Wi-Fi, Bluetooth, the light ring, the buttons, the light sensor and the Zigbee radio's own firmware started at boot. Tested on one Echo, see the [guide](docs/echo-plus-2nd-gen.md#what-was-tested).
- **`lidar-zigbeed`, which lets apps pair the Zigbee radio.** With router firmware that takes commands, an app can ask it to pair, to leave its network and for its state through `/dev/socket/lidar_zigbee`.
