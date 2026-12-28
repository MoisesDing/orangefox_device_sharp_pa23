#!/usr/bin/env python3
"""Upgrade an existing PA23 OrangeFox R11.1 v1 image/zip to v2:
  1. Swap kernel & QCDT v1 DTBs to Stage 2 LZMA kernel (e.g. 626779d)
  2. Patch etc/recovery.fstab inside the gzip cpio ramdisk to add /bootlogo
  3. Update sdcard/Fox/FoxFiles/Magisk.zip inside the flashable ZIP (e.g. Magisk v27.0)
"""
import argparse
import gzip
import hashlib
import io
import os
import struct
import sys
import zipfile

PAGE_SIZE = 2048
MAX_ZIMAGE_SIZE = 8 * 1024 * 1024
MAX_RECOVERY_SIZE = 26214400  # 25 MiB


def align(n: int, p: int = PAGE_SIZE) -> int:
    return ((n + p - 1) // p) * p


def pad(d: bytes, p: int = PAGE_SIZE) -> bytes:
    r = len(d) % p
    return d if r == 0 else d + b"\x00" * (p - r)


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
    for e in entries:
        hdr.extend(struct.pack("<5I", *e))
    hdr.extend(struct.pack("<I", 0))
    return pad(bytes(hdr)) + dtb_v20 + dtb_v22


def patch_ramdisk_fstab(ramdisk_gz: bytes, new_fstab: bytes) -> bytes:
    rdata = gzip.GzipFile(fileobj=io.BytesIO(ramdisk_gz)).read()
    out_cpio = bytearray()
    pos = 0
    patched = False
    while pos < len(rdata):
        assert rdata[pos : pos + 6] == b"070701", "Unexpected cpio header magic"
        hdr = rdata[pos : pos + 110]
        ns = int(hdr[94:102], 16)
        fs = int(hdr[54:62], 16)
        name_bytes = rdata[pos + 110 : pos + 110 + ns]
        name = name_bytes[:-1].decode("latin1")
        ds = pos + ((110 + ns + 3) & ~3)
        fd = rdata[ds : ds + fs]
        next_pos = ds + ((fs + 3) & ~3)

        if name == "etc/recovery.fstab":
            fd = new_fstab
            patched = True

        new_hdr = hdr[:54] + f"{len(fd):08X}".encode("ascii") + hdr[62:]
        entry = bytearray(new_hdr + name_bytes)
        while len(entry) % 4 != 0:
            entry.append(0)
        entry.extend(fd)
        while len(entry) % 4 != 0:
            entry.append(0)
        out_cpio.extend(entry)
        pos = next_pos
        if name == "TRAILER!!!":
            break
    if not patched:
        raise RuntimeError("etc/recovery.fstab not found inside ramdisk")

    buf = io.BytesIO()
    with gzip.GzipFile(fileobj=buf, mode="wb", compresslevel=9, mtime=0) as gz:
        gz.write(out_cpio)
    return buf.getvalue()


def main() -> int:
    ap = argparse.ArgumentParser(description="Upgrade PA23 OrangeFox R11.1 v1 to v2")
    ap.add_argument("--kernel-dir", required=True, help="Directory with zImage and sharp-pa23-msm8974-v2.{0-1,2}.dtb")
    ap.add_argument("--in-img", required=True, help="Input OrangeFox R11.1 v1 .img")
    ap.add_argument("--out-img", required=True, help="Output OrangeFox R11.1 v2 .img")
    ap.add_argument("--fstab", required=True, help="Path to v2 recovery.fstab (with /bootlogo)")
    ap.add_argument("--in-zip", help="Optional input OrangeFox v1 .zip")
    ap.add_argument("--out-zip", help="Optional output OrangeFox v2 .zip")
    ap.add_argument("--magisk-apk", help="Optional Magisk v27.0 APK to embed as sdcard/Fox/FoxFiles/Magisk.zip")
    args = ap.parse_args()

    kernel_bytes = open(os.path.join(args.kernel_dir, "zImage"), "rb").read()
    assert len(kernel_bytes) < MAX_ZIMAGE_SIZE, f"zImage {len(kernel_bytes)} exceeds 8 MiB aboot limit!"
    dt_bytes = build_qcdt_v1(
        os.path.join(args.kernel_dir, "sharp-pa23-msm8974-v2.0-1.dtb"),
        os.path.join(args.kernel_dir, "sharp-pa23-msm8974-v2.2.dtb"),
    )

    raw = open(args.in_img, "rb").read()
    k_sz, k_addr, r_sz, r_addr, _s_sz, s_addr, tags_addr, page_sz, _dt_sz, unused = struct.unpack(
        "<10I", raw[8:48]
    )
    r_off = page_sz + align(k_sz, page_sz)
    new_ramdisk = patch_ramdisk_fstab(raw[r_off : r_off + r_sz], open(args.fstab, "rb").read())

    sha = hashlib.sha1()
    sha.update(kernel_bytes)
    sha.update(struct.pack("<I", len(kernel_bytes)))
    sha.update(new_ramdisk)
    sha.update(struct.pack("<I", len(new_ramdisk)))
    sha.update(b"")
    sha.update(struct.pack("<I", 0))
    sha.update(dt_bytes)
    sha.update(struct.pack("<I", len(dt_bytes)))
    digest = sha.digest() + b"\x00" * 12

    header = bytearray(raw[:page_sz])
    header[8:48] = struct.pack(
        "<10I",
        len(kernel_bytes),
        k_addr,
        len(new_ramdisk),
        r_addr,
        0,
        s_addr,
        tags_addr,
        page_sz,
        len(dt_bytes),
        unused,
    )
    header[576:608] = digest
    img = bytes(header) + pad(kernel_bytes) + pad(new_ramdisk) + pad(dt_bytes)
    assert len(img) <= MAX_RECOVERY_SIZE, f"Too large: {len(img)} > {MAX_RECOVERY_SIZE}"
    with open(args.out_img, "wb") as f:
        f.write(img)
    print(
        f"Wrote {args.out_img}: {len(img)} / {MAX_RECOVERY_SIZE} bytes "
        f"({len(img)/1048576:.2f} MiB, SHA-256 {hashlib.sha256(img).hexdigest()})"
    )

    if args.in_zip and args.out_zip:
        magisk_bytes = open(args.magisk_apk, "rb").read() if args.magisk_apk else None
        with zipfile.ZipFile(args.in_zip, "r") as zin, zipfile.ZipFile(
            args.out_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6
        ) as zout:
            for item in zin.infolist():
                if item.filename == "recovery.img":
                    zout.writestr(item, img)
                elif magisk_bytes is not None and item.filename == "sdcard/Fox/FoxFiles/Magisk.zip":
                    zi = zipfile.ZipInfo(item.filename, date_time=(2026, 12, 24, 21, 25, 0))
                    zi.compress_type = zipfile.ZIP_STORED
                    zout.writestr(zi, magisk_bytes)
                else:
                    zout.writestr(item, zin.read(item.filename))
        zbytes = open(args.out_zip, "rb").read()
        print(
            f"Wrote {args.out_zip}: {len(zbytes)} bytes "
            f"({len(zbytes)/1048576:.2f} MiB, SHA-256 {hashlib.sha256(zbytes).hexdigest()})"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
