$(call inherit-product, $(SRC_TARGET_DIR)/product/embedded.mk)
$(call inherit-product, $(SRC_TARGET_DIR)/product/languages_full.mk)
$(call inherit-product, vendor/omni/config/common.mk)

PRODUCT_DEVICE := pa23
PRODUCT_NAME := omni_pa23
PRODUCT_BRAND := SHARP
PRODUCT_MODEL := SHARP 303SH
PRODUCT_MANUFACTURER := SHARP
PRODUCT_RELEASE_NAME := 303SH

# Synchronous FunctionFS I/O required by Android 9+ adbd on Linux 3.4
PRODUCT_PROPERTY_OVERRIDES += \
    sys.usb.ffs.aio_compat=1
