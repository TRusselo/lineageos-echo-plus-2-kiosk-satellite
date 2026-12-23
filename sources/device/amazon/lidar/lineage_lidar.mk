#
# SPDX-FileCopyrightText: 2026 The LineageOS Project
# SPDX-License-Identifier: Apache-2.0
#

# adb comes up without a key prompt: the Echo has no screen to answer one on.
WITH_ADB_INSECURE := true

$(call inherit-product, $(SRC_TARGET_DIR)/product/generic_no_telephony.mk)
$(call inherit-product, device/amazon/lidar/device.mk)
$(call inherit-product, vendor/lineage/config/common_mini_tablet_wifionly.mk)

# The Kiosk Satellite Edition layer every Echo inherits: the Wi-Fi overlay
# and pryond. The Echo's own layer comes later in the port.
$(call inherit-product, vendor/kiosk-satellite/config/common.mk)
$(call inherit-product, device/kiosk-satellite/lidar/device.mk)

PRODUCT_NAME := lineage_lidar
PRODUCT_DEVICE := lidar
PRODUCT_MANUFACTURER := Amzn
PRODUCT_BRAND := google
PRODUCT_MODEL := Echo Plus 2nd Gen (KS)
PRODUCT_CHARACTERISTICS := tablet,nosdcard
PRODUCT_LOCALES := en_US
