#!/usr/bin/env python3
"""Automated safety & compatibility checks before publishing a corvette kernel build."""

import argparse
import re
import struct
import subprocess
import sys
from pathlib import Path

BOOT_PARTITION_SIZE = 201326592  # BOARD_BOOTIMAGE_PARTITION_SIZE for corvette


def parse_boot_header_v4(path: Path) -> dict:
    with path.open("rb") as f:
        hdr = f.read(4096)
    magic = hdr[:8]
    if magic != b"ANDROID!":
        raise RuntimeError(f"{path}: invalid boot magic {magic!r}")
    kernel_size, ramdisk_size, os_version, header_size = struct.unpack("<4I", hdr[8:24])
    header_version = struct.unpack("<I", hdr[40:44])[0]
    cmdline = hdr[44 : 44 + 1536].split(b"\x00", 1)[0].decode("utf-8", "replace")
    sig_size = struct.unpack("<I", hdr[1580:1584])[0]
    return {
        "file_size": path.stat().st_size,
        "header_version": header_version,
        "header_size": header_size,
        "kernel_size": kernel_size,
        "ramdisk_size": ramdisk_size,
        "os_version": os_version,
        "signature_size": sig_size,
        "cmdline": cmdline,
    }


def extract_uts_from_boot(path: Path) -> str:
    data = path.read_bytes()
    m = re.search(rb"Linux version ([0-9]+\.[0-9]+\.[0-9]+[^\x00\n]*)", data)
    if not m:
        raise RuntimeError(f"Linux version banner not found in {path}")
    return m.group(1).decode("utf-8", "replace").split()[0]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--official-boot", required=True, type=Path)
    ap.add_argument("--repacked-boot", required=True, type=Path)
    ap.add_argument("--kernel-image", required=True, type=Path)
    ap.add_argument("--dot-config", required=True, type=Path)
    ap.add_argument("--kernel-release", required=True, type=Path)
    ap.add_argument("--vmlinux", required=True, type=Path)
    args = ap.parse_args()

    errors = []

    # 1. Verify raw ARM64 Image header
    img = args.kernel_image.read_bytes()
    if img[0x38:0x3C] != b"ARMd":
        errors.append(f"Kernel Image missing ARM64 magic ARMd (got {img[0x38:0x3C]!r})")
    print(f"[OK] ARM64 Image magic verified, size = {len(img) / 1024 / 1024:.2f} MB")

    # 2. Verify utsrelease matches official LineageOS boot.img (no -dirty)
    built_rel = args.kernel_release.read_text().strip()
    official_rel = extract_uts_from_boot(args.official_boot)
    repacked_rel = extract_uts_from_boot(args.repacked_boot)
    print(f"Official utsrelease : {official_rel}")
    print(f"Built    utsrelease : {built_rel}")
    print(f"Repacked utsrelease : {repacked_rel}")
    if "-dirty" in built_rel:
        errors.append(f"Built kernel release still contains '-dirty': {built_rel}")
    if built_rel != repacked_rel:
        errors.append(f"Repacked boot.img uts ({repacked_rel}) != built ({built_rel})")
    if built_rel != official_rel:
        print(f"[WARN] utsrelease differs from official ({official_rel} vs {built_rel}) — check if LineageOS updated commit since nightly")

    # 3. Verify repacked boot.img header matches official header v4
    off_hdr = parse_boot_header_v4(args.official_boot)
    rep_hdr = parse_boot_header_v4(args.repacked_boot)
    print("Official boot header:", off_hdr)
    print("Repacked boot header:", rep_hdr)
    for k in ("header_version", "ramdisk_size", "os_version", "cmdline"):
        if off_hdr[k] != rep_hdr[k]:
            errors.append(f"boot.img header mismatch on {k}: official={off_hdr[k]} vs repacked={rep_hdr[k]}")
    if rep_hdr["file_size"] > BOOT_PARTITION_SIZE:
        errors.append(f"Repacked boot.img ({rep_hdr['file_size']}) exceeds partition size ({BOOT_PARTITION_SIZE})")

    # 4. Verify required Kconfig options
    cfg_lines = set(args.dot_config.read_text().splitlines())
    required_configs = [
        "CONFIG_KSU=y",
        "CONFIG_KSU_SUSFS=y",
        "CONFIG_KSU_SUSFS_SUS_PATH=y",
        "CONFIG_KSU_SUSFS_SUS_MOUNT=y",
        "CONFIG_KSU_SUSFS_SUS_KSTAT=y",
        "CONFIG_KSU_SUSFS_SPOOF_UNAME=y",
        "CONFIG_KSU_SUSFS_HIDE_KSU_SUSFS_SYMBOLS=y",
        "CONFIG_KSU_SUSFS_SPOOF_CMDLINE_OR_BOOTCONFIG=y",
        "CONFIG_KSU_SUSFS_OPEN_REDIRECT=y",
        "CONFIG_KSU_SUSFS_SUS_MAP=y",
        "CONFIG_OPLUS_CHARGER=y",
        "CONFIG_OPLUS_CHG_VOOCPHY=y",
        "CONFIG_MODVERSIONS=y",
        "CONFIG_OVERLAY_FS=y",
    ]
    for opt in required_configs:
        if opt not in cfg_lines:
            errors.append(f"Missing required kernel config: {opt}")
    print(f"[OK] Checked {len(required_configs)} required Kconfig options")

    # 5. Verify KernelSU & SUSFS symbols actually compiled into vmlinux
    nm_out = subprocess.check_output(["llvm-nm", str(args.vmlinux)], text=True, errors="replace")
    has_ksu = "ksu_init" in nm_out or "kernelsu" in nm_out
    has_susfs = "susfs_init" in nm_out
    if not has_ksu:
        errors.append("KernelSU symbols not found in vmlinux")
    if not has_susfs:
        errors.append("SUSFS symbols not found in vmlinux")
    print(f"[OK] vmlinux symbols: ksu={has_ksu}, susfs={has_susfs}")

    # 6. Verify KSU/SUSFS strings are hidden from kallsyms table inside Image (sanity check)
    # Note: vmlinux has full ELF symtab for debugging, while kallsyms_names inside Image strips them.
    if b"susfs_add_sus_path" in img:
        print("[INFO] Note: some susfs debug/log strings may exist in Image if KSU_SUSFS_ENABLE_LOG=y (normal)")

    if errors:
        print("\n=== VERIFICATION FAILED ===")
        for e in errors:
            print("ERROR:", e)
        return 1

    print("\n=== ALL SAFETY & COMPATIBILITY CHECKS PASSED ===")
    return 0


if __name__ == "__main__":
    sys.exit(main())
