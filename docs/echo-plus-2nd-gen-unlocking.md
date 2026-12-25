# Unlocking the Echo Plus (2nd gen)

The unlock and its TWRP live in their own repository, [echo-plus-2-fastboot-twrp](https://github.com/TRusselo/echo-plus-2-fastboot-twrp). This page covers what the image needs from them.

> [!CAUTION]
> The unlock writes bootloader partitions and needs wires on contacts of the Echo. It is only for model L9D29R. Follow that repository's guide and make its full backup first.

## Unlocking

1. **Connect the Echo over USB.** It has no USB port. [Connect the Echo](https://github.com/Tripton/echo-plus-2-root#connect-the-echo) in Tripton's echo-plus-2-root shows the contacts: `TM4` is D+, `TM5` is D− and `TM37` is ground. Power the Echo from its own supply and leave USB's red power wire disconnected. When soldering, solder paste keeps each joint balled on its own pad instead of bridging to the adjacent contacts.

   ![Echo board test pads — TM4, TM5 and TM37 marked](physical-access.png)

   *Green = `TM4` (D+), white = `TM5` (D−), black = `TM37` (ground). Wiring reference: [Tripton/echo-plus-2-root](https://github.com/Tripton/echo-plus-2-root#connect-the-echo) (Apache-2.0).*
2. **Back up the whole storage**, then flash the unlock with the steps under [Install](https://github.com/TRusselo/echo-plus-2-fastboot-twrp#install). The Echo then starts an unlocked fastboot and shows a rainbow on the light ring.
3. **Flash TWRP** to the `swdl` partition, as [TWRP](https://github.com/TRusselo/echo-plus-2-fastboot-twrp/blob/master/docs/TWRP.md) describes.

Keep the dumps of the stock `system_a` and `boot_a` partitions. [Building](echo-plus-2nd-gen-building.md) the image needs them.

## Starting TWRP

From Android:

```sh
adb reboot recovery
```

From fastboot:

```sh
fastboot reboot recovery
```

Run `adb devices -l` until it lists the Echo as `recovery`. TWRP has no screen on the Echo. Everything runs over `adb shell`. The `twrp` command does what its buttons would on a phone, such as `twrp install` and `twrp wipe`.

## Checking the version

```sh
adb shell getprop ro.twrp.version
```

It must print `3.7.0_9-0`.

## Leaving TWRP

```sh
adb reboot
```

If `adb devices -l` lists the Echo as `recovery` again, run `adb reboot` once more. On the Echo Dot (3rd gen) the bootloader often starts TWRP a second time.

## The two slots

The Echo has two slots, A and B, each with a kernel and a system. These commands show and switch the active slot from TWRP:

```sh
adb shell bcbtool get_active
adb shell bcbtool set_active b
```

After switching, reboot into TWRP and run `get_active` again before installing. The installer checks that TWRP points at the active slot and stops with `assert failed` if it does not.

TWRP is in a partition of its own, outside both slots. The image never writes it, the bootloader or the partition table. If a slot does not boot after an install, start TWRP, switch to the other slot with `bcbtool set_active` and reboot.
