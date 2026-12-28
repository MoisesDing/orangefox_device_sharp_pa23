#!/usr/bin/env python3
"""Repack compiled OrangeFox recovery.img with PA23 QCDT v1 dt.img and update OrangeFox zip.

Enforces Sharp 303SH (PA23) hardware constraints:
  - Compressed zImage < 8.000 MiB (aboot decompression overlap limit)
  - Total recovery.img <= 25 MiB (26,214,400 bytes, mmcblk0p14)
  - QCDT version 1 dt.img (6 MSM8974 v2.0/v2.2 entries)
"""
import argparse
import hashlib
import os
import struct
import sys
from typing import Optional
import zipfile

PAGE_SIZE = 2048
MAX_ZIMAGE_SIZE = 8 * 1024 * 1024  # 8.000 MiB Sharp 303SH aboot limit
MAX_RECOVERY_SIZE = 26214400  # 25 MiB (mmcblk0p14 on Sharp 303SH)


def align(n: int, p: int = PAGE_SIZE) -> int:
    return ((n + p - 1) // p) * p


def pad(data: bytes, p: int = PAGE_SIZE) -> bytes:
    rem = len(data) % p
    return data if rem == 0 else data + b"\x00" * (p - rem)


def build_qcdt_v1(dtb_v20_path: str, dtb_v22_path: str) -> bytes:
    dtb_v20 = pad(open(dtb_v20_path, "rb").read())
    dtb_v22 = pad(open(dtb_v22_path, "rb").read())

    off_v20 = PAGE_SIZE
    off_v22 = PAGE_SIZE + len(dtb_v20)
    entries = [
        (126, 37, 0x20000, off_v20, len(dtb_v20)),
        (126, 37, 0x20002, off_v22, len(dtb_v22)),
        (185, 37, 0x20000, off_v20, len(dtb_v20)),
        (185, 37, 0x20002, off_v22, len(dtb_v22)),
        (186, 37, 0x20000, off_v20, len(dtb_v20)),
        (186, 37, 0x20002, off_v22, len(dtb_v22)),
    ]

    hdr = bytearray(struct.pack("<4sII", b"QCDT", 1, len(entries)))
    for chip, plat, rev, dtoff, dtsize in entries:
        hdr.extend(struct.pack("<5I", chip, plat, rev, dtoff, dtsize))
    hdr.extend(struct.pack("<I", 0))
    hdr_padded = pad(bytes(hdr))
    assert len(hdr_padded) == PAGE_SIZE
    dt_img = hdr_padded + dtb_v20 + dtb_v22
    print(f"Built QCDT v1 dt.img: {len(dt_img)} bytes")
    return dt_img


def extract_ramdisk(img_path: str) -> bytes:
    raw = open(img_path, "rb").read()
    assert raw[:8] == b"ANDROID!", f"Bad boot magic in {img_path}"
    k_sz, _, r_sz, _, _, _, _, page_sz, _, _ = struct.unpack("<10I", raw[8:48])
    r_off = page_sz + align(k_sz, page_sz)
    ramdisk = raw[r_off : r_off + r_sz]
    print(f"Extracted OrangeFox ramdisk: {len(ramdisk)} bytes (magic={ramdisk[:4].hex()})")
    return ramdisk


def pack_recovery_img(kernel_bytes: bytes, ramdisk_bytes: bytes, dt_bytes: bytes, out_path: str) -> bytes:
    if len(kernel_bytes) >= MAX_ZIMAGE_SIZE:
        raise ValueError(
            f"zImage {len(kernel_bytes)} bytes exceeds 303SH aboot 8 MiB ceiling ({MAX_ZIMAGE_SIZE} bytes)!"
        )

    k_addr = 0x00008000
    r_addr = 0x02000000
    s_addr = 0x00F00000
    tags_addr = 0x01E00000
    cmdline = (
        "console=none vmalloc=340M androidboot.hardware=qcom user_debug=31 "
        "msm_rtb.filter=0x37 ehci-hcd.park=3 androidboot.bootdevice=msm_sdcc.1 "
        "androidboot.selinux=permissive"
    ).encode("ascii")

    sha = hashlib.sha1()
    sha.update(kernel_bytes)
    sha.update(struct.pack("<I", len(kernel_bytes)))
    sha.update(ramdisk_bytes)
    sha.update(struct.pack("<I", len(ramdisk_bytes)))
    sha.update(b"")
    sha.update(struct.pack("<I", 0))
    sha.update(dt_bytes)
    sha.update(struct.pack("<I", len(dt_bytes)))
    digest = sha.digest() + b"\x00" * 12

    header = bytearray()
    header.extend(b"ANDROID!")
    header.extend(
        struct.pack(
            "<10I",
            len(kernel_bytes),
            k_addr,
            len(ramdisk_bytes),
            r_addr,
            0,
            s_addr,
            tags_addr,
            PAGE_SIZE,
            len(dt_bytes),
            0,
        )
    )
    header.extend(b"\x00" * 16)
    header.extend(cmdline.ljust(512, b"\x00"))
    header.extend(digest)
    header.extend(b"\x00" * 1024)
    header_padded = pad(bytes(header))
    assert len(header_padded) == PAGE_SIZE

    img = header_padded + pad(kernel_bytes) + pad(ramdisk_bytes) + pad(dt_bytes)
    free_bytes = MAX_RECOVERY_SIZE - len(img)
    print(
        f"Packed {out_path}: {len(img)} / {MAX_RECOVERY_SIZE} bytes "
        f"({len(img)/1048576:.2f} MiB, free {free_bytes/1048576:.2f} MiB)"
    )
    if len(img) > MAX_RECOVERY_SIZE:
        raise ValueError(f"Recovery image {len(img)} exceeds 25 MiB partition ({MAX_RECOVERY_SIZE})!")
    with open(out_path, "wb") as f:
        f.write(img)
    print(f"  IMG SHA-256: {hashlib.sha256(img).hexdigest()}")
    return img


def update_orangefox_zip(in_zip: str, out_zip: str, new_recovery_bytes: bytes, magisk_apk: Optional[str] = None) -> None:
    replaced_rec = False
    replaced_magisk = False
    magisk_bytes = open(magisk_apk, "rb").read() if magisk_apk else None

    with zipfile.ZipFile(in_zip, "r") as zin, zipfile.ZipFile(
        out_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6
    ) as zout:
        for item in zin.infolist():
            if item.filename == "recovery.img":
                zout.writestr(item, new_recovery_bytes)
                replaced_rec = True
            elif magisk_bytes is not None and item.filename == "sdcard/Fox/FoxFiles/Magisk.zip":
                zi = zipfile.ZipInfo(item.filename, date_time=(2026, 12, 24, 21, 25, 0))
                zi.compress_type = zipfile.ZIP_STORED
                zout.writestr(zi, magisk_bytes)
                replaced_magisk = True
            else:
                zout.writestr(item, zin.read(item.filename))
        if not replaced_rec:
            zout.writestr("recovery.img", new_recovery_bytes)
        if magisk_bytes is not None and not replaced_magisk:
            zi = zipfile.ZipInfo("sdcard/Fox/FoxFiles/Magisk.zip", date_time=(2026, 12, 24, 21, 25, 0))
            zi.compress_type = zipfile.ZIP_STORED
            zout.writestr(zi, magisk_bytes)
            replaced_magisk = True

    zbytes = open(out_zip, "rb").read()
    print(
        f"Updated OrangeFox zip: {out_zip} ({len(zbytes)} bytes, "
        f"replaced_recovery={replaced_rec}, updated_magisk={replaced_magisk})"
    )
    print(f"  ZIP SHA-256: {hashlib.sha256(zbytes).hexdigest()}")


def main() -> int:
    ap = argparse.ArgumentParser(description="Repack OrangeFox recovery.img with PA23 QCDT v1 dt.img")
    ap.add_argument("--zimage", required=True, help="Path to LZMA zImage (< 8 MiB)")
    ap.add_argument("--dtb-v20", required=True, help="Path to sharp-pa23-msm8974-v2.0-1.dtb")
    ap.add_argument("--dtb-v22", required=True, help="Path to sharp-pa23-msm8974-v2.2.dtb")
    ap.add_argument("--in-recovery", required=True, help="Compiled OrangeFox recovery.img")
    ap.add_argument("--out-recovery", required=True, help="Output QCDT v1 recovery.img")
    ap.add_argument("--in-zip", help="Optional compiled OrangeFox flashable .zip")
    ap.add_argument("--out-zip", help="Optional output updated OrangeFox .zip")
    ap.add_argument("--magisk-apk", help="Optional Magisk v27.0 APK to bundle as sdcard/Fox/FoxFiles/Magisk.zip")
    args = ap.parse_args()

    kernel_bytes = open(args.zimage, "rb").read()
    dt_bytes = build_qcdt_v1(args.dtb_v20, args.dtb_v22)
    ramdisk_bytes = extract_ramdisk(args.in_recovery)
    new_rec = pack_recovery_img(kernel_bytes, ramdisk_bytes, dt_bytes, args.out_recovery)

    if args.in_zip and args.out_zip and os.path.isfile(args.in_zip):
        update_orangefox_zip(args.in_zip, args.out_zip, new_rec, magisk_apk=args.magisk_apk)
    return 0


if __name__ == "__main__":
    sys.exit(main())
