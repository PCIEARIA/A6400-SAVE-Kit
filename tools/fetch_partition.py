#!/usr/bin/env python3
"""Read-only eMMC partition fetcher over stage2 fastboot (18d1:4ee0).

Works on older Linux/SBC `fastboot` builds (e.g. Ubuntu 28.0.2) that lack the
`fastboot fetch` subcommand, and defaults to double-read SHA-256 verification.
Never writes a single byte to eMMC.
"""
import argparse
import hashlib
import os
import re
import sys
import time

import usb.core
import usb.util

try:
    import libusb_package
except ImportError:
    libusb_package = None

VID, PID = 0x18D1, 0x4EE0


def get_backend():
    return libusb_package.get_libusb1_backend() if libusb_package is not None else None


def open_fastboot():
    dev = usb.core.find(idVendor=VID, idProduct=PID, backend=get_backend())
    if dev is None:
        raise SystemExit("ERROR: Fastboot device 18d1:4ee0 not found (check USB / sudo / WinUSB).")
    try:
        cfg = dev.get_active_configuration()
    except usb.core.USBError:
        dev.set_configuration(1)
        cfg = dev.get_active_configuration()
    intf = cfg[(0, 0)]
    usb.util.claim_interface(dev, intf)
    ep_out = usb.util.find_descriptor(
        intf, custom_match=lambda e: e.bEndpointAddress == 0x01
    )
    ep_in = usb.util.find_descriptor(
        intf, custom_match=lambda e: e.bEndpointAddress == 0x81
    )
    if ep_out is None or ep_in is None:
        usb.util.release_interface(dev, intf)
        raise SystemExit("ERROR: Bulk endpoints 0x01 / 0x81 not found.")
    return dev, intf, ep_out, ep_in


def fb_cmd(ep_out, ep_in, cmd: str, timeout=15000):
    ep_out.write(cmd.encode("ascii"), timeout=timeout)
    infos = []
    while True:
        raw = bytes(ep_in.read(64, timeout=timeout))
        if len(raw) < 4:
            raise RuntimeError(f"Short fastboot reply: {raw!r}")
        tag, body = raw[:4], raw[4:]
        if tag == b"INFO":
            infos.append(body.decode("ascii", "replace"))
            continue
        return tag, body, infos


def resolve_partition_size(ep_out, ep_in, name: str) -> int:
    tag, body, infos = fb_cmd(ep_out, ep_in, "oem partition")
    if tag != b"OKAY":
        raise RuntimeError(f"oem partition failed: {tag!r} {body!r}")
    for line in infos:
        m = re.match(r"^\s*(\S+)\s+start=([0-9a-fA-F]+)\s+size=([0-9a-fA-F]+)", line)
        if m and m.group(1) == name:
            return int(m.group(3), 16)
    avail = [l.strip().split()[0] for l in infos if l.strip()]
    raise SystemExit(f"ERROR: Partition '{name}' not found. Available: {', '.join(avail)}")


def fetch_once(ep_out, ep_in, name: str, total: int, out_path: str, chunk_sz: int) -> str:
    t0 = time.time()
    h = hashlib.sha256()
    got_total = 0
    with open(out_path, "wb") as f:
        for off in range(0, total, chunk_sz):
            want = min(chunk_sz, total - off)
            tag, body, _ = fb_cmd(ep_out, ep_in, f"fetch:{name}:0x{off:x}:0x{want:x}")
            if tag != b"DATA":
                raise RuntimeError(f"fetch failed at 0x{off:x}: {tag!r} {body!r}")
            sz = int(body.decode("ascii"), 16)
            if sz != want:
                raise RuntimeError(f"DATA size mismatch at 0x{off:x}: {sz} != {want}")
            got = 0
            while got < sz:
                buf = bytes(ep_in.read(min(32768, sz - got), timeout=15000))
                if not buf:
                    raise RuntimeError(f"Short USB bulk read at 0x{off + got:x}")
                f.write(buf)
                h.update(buf)
                got += len(buf)
            tag2, body2 = bytes(), bytes()
            while True:
                raw = bytes(ep_in.read(64, timeout=15000))
                tag2, body2 = raw[:4], raw[4:]
                if tag2 != b"INFO":
                    break
            if tag2 != b"OKAY":
                raise RuntimeError(f"Missing OKAY after 0x{off:x}: {tag2!r} {body2!r}")
            got_total += got
    dt = max(time.time() - t0, 1e-6)
    sha = h.hexdigest()
    print(f"  READ {name}: {got_total:,} B in {dt:.2f}s ({got_total / dt / 1048576:.2f} MB/s) sha256={sha}")
    return sha


def main():
    ap = argparse.ArgumentParser(description="Read-only double-fetch eMMC partition via stage2 fastboot.")
    ap.add_argument("--partition", default="nflasha10", help="Partition name (default: nflasha10)")
    ap.add_argument("--out", required=True, help="Output .bin path")
    ap.add_argument("--chunk-mib", type=int, default=1, help="Chunk size in MiB (default: 1)")
    ap.add_argument("--single", action="store_true", help="Skip second readback check (not recommended)")
    args = ap.parse_args()

    dev, intf, ep_out, ep_in = open_fastboot()
    try:
        tag, body, _ = fb_cmd(ep_out, ep_in, "getvar:version-bootloader")
        bl = body.decode("ascii", "replace") if tag == b"OKAY" else f"{tag!r}:{body!r}"
        print(f"Bootloader: {bl}")
        if "stage2" not in bl:
            raise SystemExit("ERROR: stage2 is not loaded yet — run vendor/toolkit_fastboot/host/bootstrap.py first.")

        total = resolve_partition_size(ep_out, ep_in, args.partition)
        print(f"Partition {args.partition}: {total:,} B (0x{total:x})")
        chunk_sz = args.chunk_mib * 1024 * 1024

        sha1 = fetch_once(ep_out, ep_in, args.partition, total, args.out, chunk_sz)
        if not args.single:
            tmp2 = args.out + ".verify_read2"
            try:
                sha2 = fetch_once(ep_out, ep_in, args.partition, total, tmp2, chunk_sz)
            finally:
                if os.path.exists(tmp2):
                    os.remove(tmp2)
            if sha1 != sha2:
                raise SystemExit(f"ERROR: Double-read SHA-256 MISMATCH! {sha1} != {sha2}")
            print(f"DOUBLE_READ_MATCH_OK  {args.out}  sha256={sha1}")

        with open(args.out + ".sha256", "w", encoding="utf-8") as sf:
            sf.write(f"{sha1}  {os.path.basename(args.out)}\n")
    finally:
        usb.util.release_interface(dev, intf)


if __name__ == "__main__":
    main()
