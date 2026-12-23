#!/system/bin/sh
#
# SPDX-FileCopyrightText: 2026 The LineageOS Project
# SPDX-License-Identifier: Apache-2.0
#
# Starts the firmware in the EFR32 Zigbee radio. zigbee_swclk is the pin that
# picks its bootloader: low, as it is after power-on, a reset leaves the
# radio in the bootloader. High, a reset runs the firmware. Both lines are
# rfkill switches, where soft=0 drives swclk high and releases the reset.
# Nothing here writes to the radio's flash.

swclk=
reset=
for r in /sys/class/rfkill/rfkill*; do
    case "$(cat "$r/name" 2>/dev/null)" in
        zigbee_swclk) swclk=$r ;;
        zigbee_reset) reset=$r ;;
    esac
done
[ -n "$swclk" ] && [ -n "$reset" ] || { log -t lidar-zigbee "no Zigbee control lines"; exit 1; }

echo 0 > "$swclk/soft"
echo 1 > "$reset/soft"
sleep 0.3
echo 0 > "$reset/soft"
log -t lidar-zigbee "started the Zigbee radio's firmware"
