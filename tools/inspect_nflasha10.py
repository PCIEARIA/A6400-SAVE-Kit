#!/usr/bin/env python3
"""Read-only FAT12/FAT16 health inspector for Sony CXD90045 nflasha10 dumps.

Checks BPB geometry, lists root entries (catching 8.3 truncated `LD.SO.PRELOA`),
and checks for critical stock font (`MYingHeiC`) and preload markers.
"""
import argparse
import hashlib
import os
import struct
import sys


def parse_bpb(data: bytes) -> dict:
    if len(data) < 512 or data[510:512] != b"\x55\xaa":
        raise ValueError("Missing FAT 0x55AA boot signature")
    bps, spc, rsvd, nfats, root_ents, tot16, _media, spf = struct.unpack_from("<HBHBHHBH", data, 11)
    tot32 = struct.unpack_from("<I", data, 32)[0]
    oem = data[3:11].decode("ascii", "replace").rstrip("\x00 ")
    fs_type = data[54:62].decode("ascii", "replace").strip()
    return {
        "oem": oem,
        "bps": bps,
        "spc": spc,
        "rsvd": rsvd,
        "nfats": nfats,
        "root_ents": root_ents,
        "spf": spf,
        "sectors": tot16 or tot32,
        "fs_type": fs_type,
    }


def list_dir_entries(buf: bytes) -> list:
    out = []
    lfn_parts = []
    for off in range(0, len(buf), 32):
        ent = buf[off:off + 32]
        if len(ent) < 32 or ent[0] == 0x00:
            break
        if ent[0] == 0xE5:
            lfn_parts.clear()
            continue
        attr = ent[11]
        if attr == 0x0F:
            raw = ent[1:11] + ent[14:26] + ent[28:32]
            part = raw.decode("utf-16le", "ignore").split("\x00")[0].rstrip("\uffff")
            lfn_parts.insert(0, part)
            continue
        if attr & 0x08:  # volume label
            lfn_parts.clear()
            continue
        name = ent[0:8].decode("ascii", "replace").rstrip()
        ext = ent[8:11].decode("ascii", "replace").rstrip()
        short_name = f"{name}.{ext}" if ext else name
        long_name = "".join(lfn_parts)
        lfn_parts.clear()
        size = struct.unpack_from("<I", ent, 28)[0]
        is_dir = bool(attr & 0x10)
        out.append((long_name or short_name, short_name, is_dir, size))
    return out


def inspect_image(path: str) -> int:
    data = open(path, "rb").read()
    sha = hashlib.sha256(data).hexdigest()
    print(f"File: {path} ({len(data):,} B)")
    print(f"SHA-256: {sha}")
    if len(data) != 12 * 1024 * 1024:
        print(f"WARNING: Expected 12,582,912 B (12 MiB) for nflasha10, got {len(data):,} B")

    bpb = parse_bpb(data)
    print(
        f"FAT BPB: oem={bpb['oem']!r} fs={bpb['fs_type']!r} bps={bpb['bps']} "
        f"spc={bpb['spc']} nfats={bpb['nfats']} spf={bpb['spf']} root_ents={bpb['root_ents']}"
    )

    root_off = (bpb["rsvd"] + bpb["nfats"] * bpb["spf"]) * bpb["bps"]
    root_len = bpb["root_ents"] * 32
    entries = list_dir_entries(data[root_off:root_off + root_len])
    print(f"Root entries ({len(entries)}):")
    for disp, short, is_dir, sz in entries:
        tag = "<DIR>" if is_dir else f"{sz:,} B"
        extra = f" (8.3={short})" if disp != short else ""
        print(f"  - {disp}{extra}: {tag}")

    active_preload = [
        disp for disp, short, is_dir, _ in entries
        if not is_dir and (
            disp.lower() in ("ld.so.preload", "ld.so.preloa")
            or short.upper() in ("LD.SO.PRELOA", "LDSO~1.PRE")
        )
    ]
    has_font = (b"MYingHeiC" in data) or (b"MYINGH" in data)
    has_preload_raw = (b"ld.so.preload" in data) or (b"PRELOA" in data)
    has_autoexec_active = any(
        (not is_dir) and disp.lower() == "a6400-autoexec.so"
        for disp, _short, is_dir, _ in entries
    )
    print("Health checks:")
    print(f"  Stock Traditional Chinese font (MYingHeiC) present : {has_font}")
    print(f"  Active /ld.so.preload FAT entry (BOOT HOOK ACTIVE) : {bool(active_preload)}"
          + (f" ({', '.join(active_preload)})" if active_preload else ""))
    print(f"  Active a6400-autoexec.so FAT entry                 : {has_autoexec_active}")
    print(f"  Raw preload string anywhere on disk (backups/logs) : {has_preload_raw}")
    return 0


def main():
    ap = argparse.ArgumentParser(description="Read-only FAT12/16 inspector for nflasha10 dumps.")
    ap.add_argument("image", help="Path to nflasha10 .bin image")
    args = ap.parse_args()
    if not os.path.isfile(args.image):
        raise SystemExit(f"ERROR: File not found: {args.image}")
    sys.exit(inspect_image(args.image))


if __name__ == "__main__":
    main()
