# Release Notes — OrangeFox Recovery R11.1 `v2` (`PA23`)

## GitHub Release (`orangefox-r11.1-v2-20261224`)

### Title
`OrangeFox Recovery R11.1 v2 (Unofficial) for Sharp AQUOS PHONE Xx mini 303SH (PA23)`

### Body
```markdown
## OrangeFox Recovery R11.1 v2 for Sharp 303SH (`PA23`) — 2026-12-24

Unofficial **OrangeFox Recovery R11.1 v2** (`fox_9.0` + `OrangeFox/vendor/recovery@legacy`) built for the **Sharp AQUOS PHONE Xx mini 303SH (`PA23` / `SBM303SH`)** and synced with the Stage 2 Android 11 LZMA kernel (`626779d`).

### Highlights vs v1
- **Stage 2 LZMA Kernel (`626779d`)**: Shrinks `recovery.img` from `24.46 MiB` → **`22.39 MiB`** (`2.61 MiB` free in the 25 MiB `recovery` partition), unlocking hardware vibration feedback (`CONFIG_QPNP_VIBRATOR=y`), zero-lag `shtps_rmi` touch, and BDIC RGB LED support.
- **`/bootlogo` Partition Support**: Added `/bootlogo` (`mmcblk0p9`, 2 MiB, `backup=1;flashimg=1`) to `recovery.fstab` for direct GUI backup & flashing of custom AQUOS / stock SoftBank bootlogos.
- **Magisk v27.0 Built Into `FoxFiles`**: Updated `sdcard/Fox/FoxFiles/Magisk.zip` to verified ARMv7 Magisk v27.0.
- **Full Verified Feature Set**: 1080×1920 IGZO `RGBX_8888`, root Recovery ADB (`FunctionFS` + `aio_compat=1`), MTP, sideload, Brotli (`system.new.dat.br`) ROM support, EXT4/F2FS/FUSE, Simplified Chinese UI, flashlight.

### Downloads & SHA-256 Checksums

| File | Size | SHA-256 |
|---|---|---|
| `OrangeFox-R11.1-Unofficial-pa23-v2.img` | `22.39 MiB` (`23,474,176` B) | `8cb75d4cec009ffe4d5e2e7efd13a6e0fce539e511b89627869ee00d53d55df4` |
| `OrangeFox-R11.1-Unofficial-pa23-v2.zip` | `40.84 MiB` (`42,824,074` B) | `00e5fa58fcecaf9d2bac4d6c80829f0617de427841f3e4ea5a2f404b0de68d95` |

### Hardware Recovery Key Combo (303SH `sbl1`)
Power off → Hold Power ~5 s → Release immediately when continuous vibration starts → Short-press Power 3× within 3 s.

### Companion Repositories
- Device tree & CI: https://github.com/MoisesDing/orangefox_device_sharp_pa23
- LineageOS 18.1 (Android 11) v5 ROM & patches: https://github.com/MoisesDing/sharp_303sh_lineageos18
- Linux 3.4.113 kernel source (`pa23-los18`): https://github.com/MoisesDing/android_kernel_sharp_msm8974
```
