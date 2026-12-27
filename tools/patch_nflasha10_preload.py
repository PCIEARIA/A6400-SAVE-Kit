#!/usr/bin/env python3
"""Offline surgical FAT12 /ld.so.preload remover & pure-pyusb sparse flasher for nflasha10.

Default mode is 100% OFFLINE (never touches USB/eMMC):
  1. Verifies the input 12 MiB FAT12 nflasha10 backup and locates the active
     `/ld.so.preload` (or 8.3 `LD.SO.PRELOA`) root directory entry + LFN entries.
  2. Marks only its directory entries deleted (0xE5) and frees only its FAT12
     cluster chain across all FAT copies. Leaves all other files untouched.
  3. Writes the full fixed image (`*_fixed.bin`) and a minimal Android libsparse
     patch (`*_patch.simg`) containing ONLY the modified 4 KiB metadata block(s),
     then asserts that applying the sparse patch reproduces `*_fixed.bin` bit-for-bit.

Optional `--flash-nflasha10 --confirm-same-camera` writes ONLY the sparse metadata
patch to hard-coded partition `nflasha10` over stage2 fastboot via pure pyusb
(no `fastboot.exe` required) and leaves stage2 running for immediate double-readback.
"""
import argparse
import hashlib
import os
import struct
import sys

SPARSE_MAGIC = 0xED26FF3A
CHUNK_RAW = 0xCAC1
CHUNK_DONT_CARE = 0xCAC3
BLOCK_SZ = 4096
TARGET_PART = "nflasha10"
EXPECTED_SIZE = 12 * 1024 * 1024


def sha256_bytes(blob: bytes) -> str:
    return hashlib.sha256(blob).hexdigest()


def parse_bpb(data: bytes) -> dict:
    if len(data) != EXPECTED_SIZE:
        raise SystemExit(f"REFUSE: Expected {EXPECTED_SIZE:,} B (12 MiB) nflasha10 image, got {len(data):,} B.")
    if data[510:512] != b"\x55\xaa":
        raise SystemExit("REFUSE: Missing FAT 0x55AA boot signature.")
    bps, spc, rsvd, nfats, root_ents, tot16, _media, spf = struct.unpack_from("<HBHBHHBH", data, 11)
    fs_type = data[54:62].decode("ascii", "replace").strip()
    if bps != 512 or nfats < 1 or spf < 1 or root_ents < 16 or "FAT12" not in fs_type:
        raise SystemExit(f"REFUSE: Unexpected FAT12 geometry (fs={fs_type!r}, bps={bps}, nfats={nfats}, spf={spf}).")
    return {
        "bps": bps, "spc": spc, "rsvd": rsvd, "nfats": nfats,
        "root_ents": root_ents, "spf": spf, "fs_type": fs_type,
        "fat_off": rsvd * bps,
        "fat_len": spf * bps,
        "root_off": (rsvd + nfats * spf) * bps,
        "root_len": root_ents * 32,
    }


def scan_root_entries(data: bytes, bpb: dict) -> list:
    entries = []
    lfn_offsets = []
    lfn_parts = []
    base = bpb["root_off"]
    for rel in range(0, bpb["root_len"], 32):
        off = base + rel
        ent = data[off:off + 32]
        if ent[0] == 0x00:
            break
        if ent[0] == 0xE5:
            lfn_offsets.clear()
            lfn_parts.clear()
            continue
        attr = ent[11]
        if attr == 0x0F:
            raw = ent[1:11] + ent[14:26] + ent[28:32]
            part = raw.decode("utf-16le", "ignore").split("\x00")[0].rstrip("\uffff")
            lfn_offsets.append(off)
            lfn_parts.insert(0, part)
            continue
        if attr & 0x08:
            lfn_offsets.clear()
            lfn_parts.clear()
            continue
        name = ent[0:8].decode("ascii", "replace").rstrip()
        ext = ent[8:11].decode("ascii", "replace").rstrip()
        short_name = f"{name}.{ext}" if ext else name
        long_name = "".join(lfn_parts)
        entries.append({
            "disp": long_name or short_name,
            "short": short_name,
            "is_dir": bool(attr & 0x10),
            "size": struct.unpack_from("<I", ent, 28)[0],
            "cluster": struct.unpack_from("<H", ent, 26)[0],
            "short_off": off,
            "lfn_offsets": list(lfn_offsets),
        })
        lfn_offsets.clear()
        lfn_parts.clear()
    return entries


def fat12_get(buf: bytes, fat_off: int, clus: int) -> int:
    pos = fat_off + (clus * 3) // 2
    val = struct.unpack_from("<H", buf, pos)[0]
    return (val >> 4) if (clus & 1) else (val & 0x0FFF)


def fat12_set(buf: bytearray, fat_off: int, clus: int, new_val: int) -> None:
    pos = fat_off + (clus * 3) // 2
    old = struct.unpack_from("<H", buf, pos)[0]
    updated = ((old & 0x000F) | ((new_val & 0x0FFF) << 4)) if (clus & 1) else ((old & 0xF000) | (new_val & 0x0FFF))
    struct.pack_into("<H", buf, pos, updated)


def build_minimal_sparse(orig: bytes, fixed: bytes) -> tuple:
    assert len(orig) == len(fixed) and len(orig) % BLOCK_SZ == 0
    total_blks = len(orig) // BLOCK_SZ
    dirty = [b for b in range(total_blks) if orig[b * BLOCK_SZ:(b + 1) * BLOCK_SZ] != fixed[b * BLOCK_SZ:(b + 1) * BLOCK_SZ]]
    if not dirty:
        raise SystemExit("REFUSE: No byte differences found.")
    chunks = []
    cur = 0
    last_blk = dirty[-1]
    while cur <= last_blk:
        if cur in dirty:
            run_end = cur + 1
            while run_end <= last_blk and run_end in dirty:
                run_end += 1
            nblks = run_end - cur
            payload = fixed[cur * BLOCK_SZ:run_end * BLOCK_SZ]
            chunks.append(struct.pack("<HHII", CHUNK_RAW, 0, nblks, 12 + len(payload)) + payload)
            cur = run_end
        else:
            next_dirty = next(b for b in dirty if b > cur)
            nblks = next_dirty - cur
            chunks.append(struct.pack("<HHII", CHUNK_DONT_CARE, 0, nblks, 12))
            cur = next_dirty
    hdr = struct.pack("<IHHHHIIII", SPARSE_MAGIC, 1, 0, 28, 12, BLOCK_SZ, total_blks, len(chunks), 0)
    return hdr + b"".join(chunks), dirty


def simulate_sparse_apply(orig: bytes, simg: bytes) -> bytes:
    magic, maj, minv, fhdr_sz, chdr_sz, blk_sz, _tot_blks, tot_chunks, _crc = struct.unpack_from("<IHHHHIIII", simg, 0)
    if magic != SPARSE_MAGIC or (maj, minv) != (1, 0) or fhdr_sz != 28 or chdr_sz != 12 or blk_sz != BLOCK_SZ:
        raise ValueError("Invalid sparse header")
    out = bytearray(orig)
    pos = fhdr_sz
    blk = 0
    for _ in range(tot_chunks):
        ctype, _rsv, cblks, ctotal = struct.unpack_from("<HHII", simg, pos)
        data_sz = ctotal - chdr_sz
        if ctype == CHUNK_RAW:
            assert data_sz == cblks * blk_sz
            out[blk * blk_sz:(blk + cblks) * blk_sz] = simg[pos + chdr_sz:pos + ctotal]
        elif ctype == CHUNK_DONT_CARE:
            assert data_sz == 0
        else:
            raise ValueError(f"Unsupported sparse chunk type 0x{ctype:x}")
        blk += cblks
        pos += ctotal
    assert pos == len(simg)
    return bytes(out)


def remove_preload_offline(orig: bytes) -> tuple:
    bpb = parse_bpb(orig)
    before = scan_root_entries(orig, bpb)
    targets = [
        e for e in before
        if (not e["is_dir"]) and (
            e["disp"].lower() in ("ld.so.preload", "ld.so.preloa")
            or e["short"].upper() in ("LD.SO.PRELOA", "LDSO~1.PRE")
        )
    ]
    if not targets:
        raise SystemExit("NOOP: Active /ld.so.preload entry not found in root directory (already clean).")
    if len(targets) != 1:
        raise SystemExit(f"REFUSE: Expected exactly 1 active preload entry, found {len(targets)}.")

    t = targets[0]
    fixed = bytearray(orig)

    # Mark LFN + 8.3 directory entries deleted (0xE5).
    for off in t["lfn_offsets"] + [t["short_off"]]:
        fixed[off] = 0xE5

    # Free FAT12 cluster chain across all FAT copies.
    freed_clusters = []
    clus = t["cluster"]
    seen = set()
    while 2 <= clus < 0xFF8:
        if clus in seen or len(seen) > 32:
            raise SystemExit(f"REFUSE: Suspicious FAT12 cluster chain at cluster {clus}.")
        seen.add(clus)
        nxt = fat12_get(orig, bpb["fat_off"], clus)
        for fi in range(bpb["nfats"]):
            fat12_set(fixed, bpb["fat_off"] + fi * bpb["fat_len"], clus, 0x000)
        freed_clusters.append(clus)
        clus = nxt

    fixed_bytes = bytes(fixed)

    # Verify all remaining active entries are 100% preserved.
    after = scan_root_entries(fixed_bytes, bpb)
    expected_after = [e for e in before if e["short_off"] != t["short_off"]]
    if len(after) != len(expected_after):
        raise SystemExit("REFUSE: Root entry count mismatch after surgical edit.")
    for a, b in zip(after, expected_after):
        if (a["disp"], a["short"], a["size"], a["cluster"], a["short_off"]) != (
            b["disp"], b["short"], b["size"], b["cluster"], b["short_off"]
        ):
            raise SystemExit(f"REFUSE: Unrelated directory entry mutated: {b['disp']!r}")

    diffs = [(i, orig[i], fixed_bytes[i]) for i in range(len(orig)) if orig[i] != fixed_bytes[i]]
    simg, dirty_blks = build_minimal_sparse(orig, fixed_bytes)
    if simulate_sparse_apply(orig, simg) != fixed_bytes:
        raise SystemExit("REFUSE: Sparse patch simulation did not reproduce fixed image bit-for-bit.")

    return fixed_bytes, simg, {
        "target": t,
        "freed_clusters": freed_clusters,
        "diffs": diffs,
        "dirty_blocks": dirty_blks,
        "entries_before": len(before),
        "entries_after": len(after),
    }


def flash_sparse_nflasha10(simg: bytes, simg_sha: str) -> None:
    import fetch_partition as fp  # sibling pure-pyusb helper

    assert sha256_bytes(simg) == simg_sha
    assert simg[:4] == struct.pack("<I", SPARSE_MAGIC)
    dev, intf, ep_out, ep_in = fp.open_fastboot()
    try:
        tag, body, _ = fp.fb_cmd(ep_out, ep_in, "getvar:version-bootloader")
        bl = body.decode("ascii", "replace") if tag == b"OKAY" else ""
        print(f"version-bootloader: {bl}")
        if not bl.startswith("stage2-flash"):
            raise SystemExit(f"REFUSE: Unexpected bootloader {bl!r} (load stage2-flash.bin first).")

        tag, body, _ = fp.fb_cmd(ep_out, ep_in, "getvar:read-only")
        ro = body.decode("ascii", "replace") if tag == b"OKAY" else ""
        print(f"read-only: {ro}")
        if ro != "no":
            raise SystemExit(f"REFUSE: stage2 reports read-only={ro!r}.")

        tag, body, _ = fp.fb_cmd(ep_out, ep_in, "getvar:max-download-size")
        maxdl = int(body.decode("ascii"), 16) if tag == b"OKAY" else 0
        if len(simg) > maxdl:
            raise SystemExit(f"REFUSE: Patch ({len(simg)} B) exceeds max-download-size ({maxdl} B).")

        total = fp.resolve_partition_size(ep_out, ep_in, TARGET_PART)
        if total != EXPECTED_SIZE:
            raise SystemExit(f"REFUSE: Live {TARGET_PART} size {total} != {EXPECTED_SIZE}.")

        tag, body, _ = fp.fb_cmd(ep_out, ep_in, f"download:{len(simg):08x}")
        if tag != b"DATA":
            raise SystemExit(f"REFUSE: download command rejected: {tag!r} {body!r}")
        for off in range(0, len(simg), 16384):
            ep_out.write(simg[off:off + 16384], timeout=15000)
        # Read final OKAY after bulk transfer
        while True:
            raw = bytes(ep_in.read(64, timeout=15000))
            tag, body = raw[:4], raw[4:]
            if tag != b"INFO":
                break
        if tag != b"OKAY":
            raise SystemExit(f"ERROR: download failed: {tag!r} {body!r}")
        print(f"download accepted: {len(simg)} B staged in stage2 RAM")

        tag, body, _ = fp.fb_cmd(ep_out, ep_in, f"flash:{TARGET_PART}", timeout=30000)
        print(f"flash:{TARGET_PART} reply: {tag!r} {body!r}")
        if tag != b"OKAY":
            raise SystemExit(f"ERROR: flash:{TARGET_PART} failed.")
        print(f"FLASH_OK target={TARGET_PART} — stage2 left alive; IMMEDIATELY run tools/fetch_partition.py to verify!")
    finally:
        fp.usb.util.release_interface(dev, intf)


def main():
    ap = argparse.ArgumentParser(
        description="Surgically remove active /ld.so.preload from a double-fetched nflasha10 backup."
    )
    ap.add_argument("backup", help="Double-fetched 12 MiB nflasha10 backup .bin")
    ap.add_argument("--out-prefix", default=None, help="Output prefix (default: <backup_stem>_remove_preload)")
    ap.add_argument("--flash-nflasha10", action="store_true",
                    help="Write ONLY the generated sparse metadata patch to nflasha10 via pure pyusb")
    ap.add_argument("--confirm-same-camera", action="store_true",
                    help="Required safety flag confirming the backup came from THIS connected camera")
    args = ap.parse_args()

    if not os.path.isfile(args.backup):
        raise SystemExit(f"ERROR: Backup not found: {args.backup}")
    if args.flash_nflasha10 and not args.confirm_same_camera:
        raise SystemExit("REFUSE: --flash-nflasha10 requires --confirm-same-camera.")

    orig = open(args.backup, "rb").read()
    orig_sha = sha256_bytes(orig)
    fixed, simg, info = remove_preload_offline(orig)
    fixed_sha = sha256_bytes(fixed)
    simg_sha = sha256_bytes(simg)

    prefix = args.out_prefix or (os.path.splitext(args.backup)[0] + "_remove_preload")
    fixed_path = prefix + ".bin"
    simg_path = prefix + ".simg"
    with open(fixed_path, "wb") as f:
        f.write(fixed)
    with open(fixed_path + ".sha256", "w", encoding="utf-8") as f:
        f.write(f"{fixed_sha}  {os.path.basename(fixed_path)}\n")
    with open(simg_path, "wb") as f:
        f.write(simg)
    with open(simg_path + ".sha256", "w", encoding="utf-8") as f:
        f.write(f"{simg_sha}  {os.path.basename(simg_path)}\n")

    t = info["target"]
    print(f"Backup : {args.backup}  sha256={orig_sha}")
    print(f"Removed: {t['disp']} (8.3={t['short']}, {t['size']} B, clusters={info['freed_clusters']})")
    print(f"Entries: {info['entries_before']} -> {info['entries_after']}")
    print(f"Diffs  : {len(info['diffs'])} byte(s) in 4 KiB block(s) {info['dirty_blocks']}:")
    for off, old, new in info["diffs"]:
        print(f"  0x{off:04x}: 0x{old:02x} -> 0x{new:02x}")
    print(f"Fixed  : {fixed_path} ({len(fixed):,} B)  sha256={fixed_sha}")
    print(f"Sparse : {simg_path} ({len(simg):,} B)  sha256={simg_sha}")

    if args.flash_nflasha10:
        flash_sparse_nflasha10(simg, simg_sha)


if __name__ == "__main__":
    main()
