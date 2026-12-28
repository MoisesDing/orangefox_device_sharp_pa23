# OrangeFox Recovery R11.1 `v2` — 夏普 AQUOS PHONE Xx mini 303SH (`PA23`)

[English README](README.md) | [发布说明与校验表 (GitHub / XDA / 酷安)](RELEASE_NOTES.md) | [LineageOS 18.1 v5 开源补丁与刷机指南](https://github.com/MoisesDing/sharp_303sh_lineageos18)

本仓库为 **Sharp AQUOS PHONE Xx mini 303SH（`PA23` / `SBM303SH`，高通 MSM8974 ARMv7）** 专属 **OrangeFox Recovery R11.1 `v2`**（基于 `fox_9.0` + `OrangeFox/vendor/recovery@legacy`）的完整设备树、QCDT v1 打包工具与 GitHub Actions 云端自动构建流水线。

仓库根目录即为标准可直插使用的 `device/sharp/pa23` 设备树。

- **配套内核源码**：[`MoisesDing/android_kernel_sharp_msm8974`](https://github.com/MoisesDing/android_kernel_sharp_msm8974)（`pa23-los18` 分支 `626779d`，LZMA `Linux 3.4.113`）
- **配套 Android 11 系统发布仓库**：[`MoisesDing/sharp_303sh_lineageos18`](https://github.com/MoisesDing/sharp_303sh_lineageos18)

---

## `v2` 版本核心升级点（`2026-12-24`）

1. **换装 Stage 2 终版 LZMA 内核（`626779d`）**：
   - `recovery.img` 体积从 `24.46 MiB` 瘦身至 **`22.39 MiB`**（在 303SH 25 MiB `mmcblk0p14` 分区内剩余 **`2.61 MiB`** 充裕余量）；
   - 解锁 Recovery 内 **硬件触控震动反馈**（`CONFIG_QPNP_VIBRATOR=y`，`/sys/class/timed_output/vibrator/enable`）；
   - 同步 **零滞后触控驱动**（`SHTPS_DRAG_SMOOTH_DISABLE=1`）与 **BDIC RGB 呼吸灯驱动**（`/sys/class/leds/{red,green,blue,rgb}`）；
   - 完整保留 `virgo` FunctionFS（`dwc3` 对齐）、`f_mtp.c` 空指针修复、`/proc/sys/vm/mmap_rnd_bits=16` 与 EXT4 / F2FS / FUSE 支持。
2. **`recovery.fstab` 新增 `/bootlogo` 分区（`mmcblk0p9`, 2 MiB）**：
   - 支持在 OrangeFox 图形界面直接备份或直刷自定义 AQUOS / 原厂 SoftBank 开机第一屏。
3. **内置卡刷附件同步更新为 Magisk v27.0**：
   - 将 `sdcard/Fox/FoxFiles/Magisk.zip` 替换为经实机验证的 ARMv7 **Magisk v27.0**，可在附加组件菜单一键安装。

---

## 实机已验证功能

- ✅ **显示与触控**：1080×1920 `RGBX_8888` IGZO（`shdisp`）、零滞后 `shtps_rmi`、背光调节（`/sys/class/leds/lcd-backlight/brightness`）、硬件震动、手电筒（`/sys/class/leds/torch-light`）
- ✅ **Root Recovery ADB 与 MTP**：原生 Android 9 `adbd`（FunctionFS `f_ffs` + `sys.usb.ffs.aio_compat=1`），`uid=0(root)`，支持 `mtp,adb` 与 `adb sideload`
- ✅ **全分区挂载与刷写**：`/boot`、`/recovery`、`/bootlogo`、`/system`、`/system_image`、`/data`、`/cache`、`/persist`、`/firmware`、`/external_sd`、`/usb-otg`，含 `/dev/block/bootdevice` 软链
- ✅ **现代刷机包支持**：完整支持 Android 8.1 / 9 / 10 / 11 Brotli（`system.new.dat.br`）与流式卡刷包，内置简体中文语言包

---

## 硬件强制进 Recovery 按键组合（反汇编原厂 `sbl1.img` 验证）

因 303SH 音量键为电容触控键，原厂 `sbl1` 仅检测**电源键**：

1. 完全关机（黑屏状态）。
2. **长按电源键约 5 秒**，直到感受到**持续震动**。
3. **持续震动响起瞬间立刻松手**。
4. **3 秒内连续短按电源键 3 下**。
5. 震动立即停止并进入 OrangeFox Recovery。

---

## 安装方式

### 方式一：卡刷 ZIP（在旧版 TWRP 或 OrangeFox 中）
1. 将 `OrangeFox-R11.1-Unofficial-pa23-v2.zip` 拷入手机存储或 TF 卡。
2. 直接卡刷（同时写入 `recovery.img` 并更新 `/sdcard/Fox/FoxFiles/Magisk.zip`）→ 重启到 Recovery。

### 方式二：电脑端 ADB 线刷 IMG（Recovery 或 Root 系统下）
```bash
adb push OrangeFox-R11.1-Unofficial-pa23-v2.img /tmp/recovery.img
adb shell "dd if=/tmp/recovery.img of=/dev/block/platform/msm_sdcc.1/by-name/recovery bs=4096 conv=fsync && rm -f /tmp/recovery.img && sync"
adb reboot recovery
```

### 文件与 SHA-256 校验（`v2` — `2026-12-24`）

| 文件 | 大小 | SHA-256 |
|---|---|---|
| `OrangeFox-R11.1-Unofficial-pa23-v2.img` | `22.39 MiB`（`23,474,176` B，上限 25 MiB） | `8cb75d4cec009ffe4d5e2e7efd13a6e0fce539e511b89627869ee00d53d55df4` |
| `OrangeFox-R11.1-Unofficial-pa23-v2.zip` | `40.84 MiB`（`42,824,074` B） | `00e5fa58fcecaf9d2bac4d6c80829f0617de427841f3e4ea5a2f404b0de68d95` |

---

## 从源码复现构建

### 云端一键构建（GitHub Actions，推荐）
Fork 本仓库后，进入 **Actions → `Build OrangeFox R11.1 v2 Recovery (Sharp 303SH PA23)`** 点击运行即可自动编译 `pa23-los18` LZMA 内核、拉取 `fox_9.0`、编译 `omni_pa23-eng`、使用 [`tools/repack_qcdt_recovery.py`](tools/repack_qcdt_recovery.py) 重打包 **QCDT v1 `dt.img`** 并内嵌 Magisk v27.0。

### 本地设备树使用
```bash
git clone https://github.com/MoisesDing/orangefox_device_sharp_pa23.git device/sharp/pa23
# 将编译好的 PA23 LZMA zImage（< 8 MiB）放到 device/sharp/pa23/prebuilt/zImage
source build/envsetup.sh
lunch omni_pa23-eng
mka adbd recoveryimage
# 使用 303SH 专用 QCDT v1 重打包（aboot 强制要求！）
python3 device/sharp/pa23/tools/repack_qcdt_recovery.py \
    --zimage ./zImage \
    --dtb-v20 ./sharp-pa23-msm8974-v2.0-1.dtb \
    --dtb-v22 ./sharp-pa23-msm8974-v2.2.dtb \
    --in-recovery out/target/product/pa23/recovery.img \
    --out-recovery OrangeFox-R11.1-Unofficial-pa23-v2.img
```

## 开源协议与致谢
- 设备树与工具脚本采用 **Apache License 2.0**（[`LICENSE`](LICENSE)）
- 致谢：**OrangeFox Recovery** 团队、**TeamWin (TWRP)**、`vufa` (`countstarlight`)、`jerryzheng310`、`Mi3-4-Dev`、`LineageOS`、`topjohnwu`（Magisk）。
