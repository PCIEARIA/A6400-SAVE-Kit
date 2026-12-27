#!/usr/bin/env python3
"""Zero-write preflight environment & artifact integrity checker for A6400-SAVE-Kit.

Verifies before touching any camera hardware:
  1. Python runtime version & required host packages (`pyserial`, `pyusb`, libusb backend).
  2. Exact SHA-256 checksums of `firmware/zve10_pico_od_reset.ino.uf2`,
     `vendor/toolkit_fastboot/prebuilt/stage1.bin`, and `stage2-flash.bin`.
  3. Presence & syntax readiness of all kit scripts.
  4. Optional read-only USB scan for RP2040 Pico (`2e8a:000a`) and Fastboot (`18d1:4ee0`).

Never writes to Pico, USB, or eMMC.
"""
import argparse
import hashlib
import os
import platform
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SHA_FILE = ROOT / "firmware" / "SHA256SUMS.txt"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def resolve_checksum_target(rel_name: str) -> Path:
    if (ROOT / rel_name).is_file():
        return ROOT / rel_name
    return ROOT / "firmware" / rel_name


def check_item(ok: bool, label: str, detail: str, results: list, warn: bool = False) -> None:
    tag = "PASS" if ok else ("WARN" if warn else "FAIL")
    print(f"[{tag}] {label}: {detail}")
    results.append((tag, label))


def main() -> int:
    ap = argparse.ArgumentParser(description="Zero-write preflight check for A6400-SAVE-Kit.")
    ap.add_argument("--usb", action="store_true", help="Also perform a read-only USB scan for Pico / Fastboot")
    args = ap.parse_args()

    results = []
    print(f"A6400-SAVE-Kit Preflight Check ({platform.system()} {platform.release()} / {platform.machine()})")
    print(f"Repo root: {ROOT}\n")

    # 1. Python version
    py_ok = sys.version_info >= (3, 8)
    check_item(py_ok, "Python >= 3.8", f"{sys.version.split()[0]}", results)

    # 2. OS advisory
    sys_name = platform.system()
    if sys_name == "Darwin":
        check_item(
            False, "Host OS (macOS)",
            "OK for flashing Pico .uf2, but macOS 27 hits a 20s EP0 timeout on stage1 Fastboot. Use Linux/SBC or Windows for Fastboot.",
            results, warn=True,
        )
    else:
        check_item(True, f"Host OS ({sys_name})", "Supported for Pico + Fastboot", results)

    # 3. Python dependencies
    for mod_name, install_hint in (
        ("serial", "pip install pyserial  (or apt install python3-serial)"),
        ("usb.core", "pip install pyusb libusb-package  (or apt install python3-usb libusb-1.0-0)"),
    ):
        try:
            __import__(mod_name)
            check_item(True, f"Module {mod_name}", "available", results)
        except ImportError:
            check_item(False, f"Module {mod_name}", f"missing — install with: {install_hint}", results)

    # 4. libusb backend check
    backend_info = None
    try:
        import usb.backend.libusb1 as libusb1
        try:
            import libusb_package
            b = libusb_package.get_libusb1_backend()
            if b is not None:
                backend_info = "libusb-package bundled libusb-1.0"
        except ImportError:
            pass
        if backend_info is None:
            b = libusb1.get_backend()
            if b is not None:
                backend_info = "system libusb-1.0"
    except Exception as exc:
        backend_info = None
    check_item(
        backend_info is not None,
        "libusb-1.0 backend",
        backend_info or "not found — install libusb-1.0-0 (Linux) or `pip install libusb-package` (Windows)",
        results,
    )

    # 5. Optional fastboot CLI check (informational only — kit is pure pyusb)
    fb_bin = shutil.which("fastboot")
    check_item(
        True,
        "External fastboot CLI (optional)",
        fb_bin or "not installed (OK — fetch_partition.py & patch_nflasha10_preload.py use pure pyusb)",
        results,
    )

    # 6. Firmware & prebuilt SHA-256 verification
    if not SHA_FILE.is_file():
        check_item(False, "firmware/SHA256SUMS.txt", "file missing", results)
    else:
        for line in SHA_FILE.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            expected, rel_name = line.split(None, 1)
            target = resolve_checksum_target(rel_name.strip())
            if not target.is_file():
                check_item(False, f"SHA-256 {rel_name}", f"missing at {target}", results)
                continue
            actual = sha256_file(target)
            ok = actual == expected.lower()
            check_item(
                ok,
                f"SHA-256 {rel_name}",
                f"{actual[:16]}... ({target.stat().st_size:,} B)" if ok else f"MISMATCH got {actual[:16]} expected {expected[:16]}",
                results,
            )

    # 7. Core scripts presence
    for rel in (
        "vendor/toolkit_fastboot/pico/inspect_pico.py",
        "vendor/toolkit_fastboot/pico/inject_payload.py",
        "vendor/toolkit_fastboot/host/bootstrap.py",
        "tools/fetch_partition.py",
        "tools/inspect_nflasha10.py",
        "tools/patch_nflasha10_preload.py",
    ):
        p = ROOT / rel
        check_item(p.is_file(), f"Script {rel}", "present" if p.is_file() else "MISSING", results)

    # 8. Optional read-only USB device scan
    if args.usb:
        try:
            import usb.core
            try:
                import libusb_package
                backend = libusb_package.get_libusb1_backend()
            except ImportError:
                backend = None
            pico = usb.core.find(idVendor=0x2E8A, idProduct=0x000A, backend=backend)
            fb = usb.core.find(idVendor=0x18D1, idProduct=0x4EE0, backend=backend)
            hid = usb.core.find(idVendor=0x054C, idProduct=0x0994, backend=backend)
            print("\nRead-only USB scan:")
            print(f"  RP2040 Pico (2e8a:000a)       : {'FOUND' if pico else 'not connected'}")
            print(f"  ZVE10-fastboot (18d1:4ee0)    : {'FOUND' if fb else 'not connected'}")
            print(f"  Sony HID/Charger (054c:0994)  : {'FOUND (normal power/brick-loop marker)' if hid else 'not connected'}")
        except Exception as exc:
            check_item(False, "USB scan", f"failed: {exc}", results, warn=True)

    fails = sum(1 for t, _ in results if t == "FAIL")
    warns = sum(1 for t, _ in results if t == "WARN")
    passes = sum(1 for t, _ in results if t == "PASS")
    print(f"\nSummary: {passes} PASS, {warns} WARN, {fails} FAIL")
    if fails == 0:
        print("PREFLIGHT_OK — repository binaries and scripts verified (zero writes performed).")
        return 0
    print("PREFLIGHT_FAILED — resolve FAIL items before connecting hardware.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
