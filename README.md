# OrangeFox Recovery R11.1 `v2` — Sharp AQUOS PHONE Xx mini 303SH (`PA23`)

[中文说明 (README_zh-CN.md)](README_zh-CN.md) | [Release Notes (GitHub / XDA / 酷安)](RELEASE_NOTES.md) | [LineageOS 18.1 v5 ROM & Patches](https://github.com/MoisesDing/sharp_303sh_lineageos18)

Unofficial **OrangeFox Recovery R11.1 `v2`** (`fox_9.0` + `OrangeFox/vendor/recovery@legacy`) device tree, QCDT v1 repacking tools, and automated GitHub Actions build pipeline for the **Sharp AQUOS PHONE Xx mini 303SH (`PA23` / `SBM303SH`, MSM8974 ARMv7)**.

This repository root is a drop-in `device/sharp/pa23` tree.

- **Kernel Source**: [`MoisesDing/android_kernel_sharp_msm8974`](https://github.com/MoisesDing/android_kernel_sharp_msm8974) (`pa23-los18` branch @ `626779d`, LZMA `Linux 3.4.113`)
- **Companion Android 11 ROM**: [`MoisesDing/sharp_303sh_lineageos18`](https://github.com/MoisesDing/sharp_303sh_lineageos18)

---

## What's New in `v2` (`2026-12-24`)

1. **Stage 2 LZMA Kernel (`626779d`)**:
   - Shrinks `recovery.img` from `24.46 MiB` down to **`22.39 MiB`** (leaving **`2.61 MiB`** free inside 303SH's 25 MiB `mmcblk0p14` recovery partition).
   - Enables **hardware vibration feedback** (`CONFIG_QPNP_VIBRATOR=y`, `/sys/class/timed_output/vibrator/enable`).
   - Syncs **zero-lag touchscreen** (`SHTPS_DRAG_SMOOTH_DISABLE=1`) and **BDIC RGB LED** (`/sys/class/leds/{red,green,blue,rgb}`).
   - Preserves `virgo` FunctionFS (`dwc3` alignment), `f_mtp.c` NULL fix, `/proc/sys/vm/mmap_rnd_bits=16`, and EXT4 / F2FS / FUSE support.
2. **`/bootlogo` Partition in `recovery.fstab`**:
   - Added `/bootlogo` (`mmcblk0p9`, `2 MiB`, `backup=1;flashimg=1`) so you can back up or flash custom AQUOS / stock SoftBank bootlogos directly from the OrangeFox UI.
3. **Magisk v27.0 Bundled in `FoxFiles`**:
   - Replaced legacy `sdcard/Fox/FoxFiles/Magisk.zip` with verified ARMv7 **Magisk v27.0** for one-tap installation from the OrangeFox Addons menu.

---

## Verified Hardware & Recovery Features

- ✅ **Display & Touch**: 1080×1920 `RGBX_8888` IGZO (`shdisp`), zero-lag `shtps_rmi`, backlight control (`/sys/class/leds/lcd-backlight/brightness`), vibration feedback, flashlight (`/sys/class/leds/torch-light`)
- ✅ **Root Recovery ADB & MTP**: Native Android 9 `adbd` over FunctionFS (`f_ffs` + `sys.usb.ffs.aio_compat=1`), `uid=0(root)`, `mtp,adb` & `adb sideload`
- ✅ **Full Partition Support**: `/boot`, `/recovery`, `/bootlogo`, `/system`, `/system_image`, `/data`, `/cache`, `/persist`, `/firmware`, `/external_sd`, `/usb-otg`, plus `/dev/block/bootdevice` symlink
- ✅ **Modern ROM Compatibility**: Android 8.1 / 9 / 10 / 11 Brotli (`system.new.dat.br`) & streaming ZIPs, built-in Simplified Chinese & multi-language UI

---

## Hardware Key Combo to Enter Recovery (Reverse-Engineered from `sbl1.img`)

Because 303SH uses capacitive volume keys, `sbl1` only reads the **Power button**:

1. Power off completely (black screen).
2. **Hold Power for ~5 seconds** until continuous vibration starts.
3. **Release Power immediately** the moment continuous vibration begins.
4. **Within 3 seconds, short-press Power 3 times** (`tap, tap, tap`).
5. Vibration stops immediately (`RECOVERY_MODE`) and the phone boots straight into OrangeFox.

---

## Installation

### Option 1: Flash ZIP (from existing TWRP / OrangeFox)
1. Copy `OrangeFox-R11.1-Unofficial-pa23-v2.zip` to internal storage or microSD.
2. Flash in TWRP / OrangeFox → automatically updates `/recovery` and `/sdcard/Fox/FoxFiles/Magisk.zip` → Reboot to Recovery.

### Option 2: Flash Raw IMG via ADB (Recovery or Rooted Android)
```bash
adb push OrangeFox-R11.1-Unofficial-pa23-v2.img /tmp/recovery.img
adb shell "dd if=/tmp/recovery.img of=/dev/block/platform/msm_sdcc.1/by-name/recovery bs=4096 conv=fsync && rm -f /tmp/recovery.img && sync"
adb reboot recovery
```

### Release Checksums (`v2` — `2026-12-24`)

| File | Size | SHA-256 |
|---|---|---|
| `OrangeFox-R11.1-Unofficial-pa23-v2.img` | `22.39 MiB` (`23,474,176` B / 25 MiB limit) | `8cb75d4cec009ffe4d5e2e7efd13a6e0fce539e511b89627869ee00d53d55df4` |
| `OrangeFox-R11.1-Unofficial-pa23-v2.zip` | `40.84 MiB` (`42,824,074` B) | `00e5fa58fcecaf9d2bac4d6c80829f0617de427841f3e4ea5a2f404b0de68d95` |

---

## Building From Source

### Cloud Build (GitHub Actions — Easiest)
Fork this repository and run **Actions → `Build OrangeFox R11.1 v2 Recovery (Sharp 303SH PA23)`**. The workflow automatically compiles the `pa23-los18` LZMA kernel, syncs `fox_9.0`, builds `omni_pa23-eng`, repacks with **QCDT v1 `dt.img`** via [`tools/repack_qcdt_recovery.py`](tools/repack_qcdt_recovery.py), and bundles Magisk v27.0.

### Local Device Tree Usage
```bash
git clone https://github.com/MoisesDing/orangefox_device_sharp_pa23.git device/sharp/pa23
# Place your compiled PA23 LZMA zImage (< 8 MiB) at device/sharp/pa23/prebuilt/zImage
source build/envsetup.sh
lunch omni_pa23-eng
mka adbd recoveryimage
# Repack with 303SH QCDT v1 dt.img (required by aboot!)
python3 device/sharp/pa23/tools/repack_qcdt_recovery.py \
    --zimage ./zImage \
    --dtb-v20 ./sharp-pa23-msm8974-v2.0-1.dtb \
    --dtb-v22 ./sharp-pa23-msm8974-v2.2.dtb \
    --in-recovery out/target/product/pa23/recovery.img \
    --out-recovery OrangeFox-R11.1-Unofficial-pa23-v2.img
```

## License & Credits
- Device tree & scripts: **Apache License 2.0** ([`LICENSE`](LICENSE))
- Credits: **OrangeFox Recovery** team, **TeamWin (TWRP)**, `vufa` (`countstarlight`), `jerryzheng310`, `Mi3-4-Dev`, `LineageOS`, `topjohnwu` (Magisk).
