<div align="center">

# A6400-SAVE-Kit

### Solderless-Body BootROM Fastboot Rescue & `nflasha10` Backup Kit for Sony α6400 / α6600 / α6100 (CXD90045)

<p>
  <img src="https://img.shields.io/badge/Target-ILCE--6400%20%2F%206600%20%2F%206100%20(CXD90045)-0ea5e9?style=flat-square" alt="Target" />
  <img src="https://img.shields.io/badge/Hardware-RP2040%20Pico%20%2B%20Multi%2015--pin%20(2--Wire)-10b981?style=flat-square" alt="Hardware" />
  <img src="https://img.shields.io/badge/Verified-A6400%20%26%20A6600%20Unbrick%208.25%20MB%2Fs-f97316?style=flat-square" alt="Verified" />
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-6366f1?style=flat-square" alt="MIT License" /></a>
</p>

<p>
  <a href="README.md">繁體中文</a> &nbsp;·&nbsp; <a href="README.zh-CN.md">简体中文</a> &nbsp;·&nbsp; <b>English</b>
</p>

<p>
  <a href="docs/RECOVERY_RUNBOOK.md"><b>🚑 Recovery Runbook</b></a> &nbsp;|&nbsp;
  <a href="docs/HARDWARE_WIRING.md"><b>🔌 2-Wire Pinout & Multimeter Gate</b></a> &nbsp;|&nbsp;
  <a href="docs/A6400_PITFALLS.md"><b>🧯 9 Real-Hardware Pitfalls</b></a> &nbsp;|&nbsp;
  <a href="docs/ARCHITECTURE.md"><b>🧠 Architecture</b></a> &nbsp;|&nbsp;
  <a href="docs/CASE_STUDIES.md"><b>📋 4 Real Case Studies</b></a> &nbsp;|&nbsp;
  <a href="skills/a6400-save-kit/SKILL.md"><b>🤖 AI Rescue Skill</b></a>
</p>

</div>

> [!TIP]
> **🤖 Using an AI Coding Agent (Claude Code, Antigravity, Cursor, Codex, Hermes)?**
> Pass [`skills/a6400-save-kit/SKILL.md`](skills/a6400-save-kit/SKILL.md) to your AI so it guides you step-by-step through preflight checks, multimeter verification, Pico open-drain validation, the 45 s + 5 s Fastboot timing, double-fetch `nflasha10` backup, and surgical 4 KiB recovery.

> [!CAUTION]
> **Hard Safety Rules**
> 1. **Zero Proprietary Sony Files**: This repository contains NO Sony firmware, fonts, or eMMC dumps.
> 2. **Never Cross-Flash `nflasha10`**: Only restore a verified backup dumped from the **same physical camera**, or repair that camera's own double-fetched `nflasha10` offline.
> 3. **Never Touch `nflasha5` (`WBI1`) or `nflasha15` (`/usr`)**: Boot-loop soft bricks caused by `/etc/ld.so.preload`, cross-model `/dev/mem` probes, or corrupted `/tmp/images/*.ltt` fonts live strictly inside the 12 MiB **`nflasha10`** FAT12 partition.
> 4. **Open-Drain + Multimeter First**: Verify `"push_pull_build": 0` on Pico AND confirm `GND` / high-Z `BOOT_IN` (avoiding the `~50 Ω` `MULTI_DC` +3.3 V power pin) before ever connecting Pico to your camera.

---

## Overview & End-to-End Rescue Flow

If a Sony α6400 / α6600 / α6100 enters a **2–7.5 s reboot loop** (black screen, only briefly enumerating Sony HID `054c:0994`, unreachable via PMCA or SD `disable_hook`), you do **not** need to disassemble the camera or solder to the motherboard eMMC. A $4 **Raspberry Pi Pico (RP2040)** and a **2-wire Sony Multi 15-pin male breakout** enter the CXD90045 BootROM directly, bring up **USB Fastboot (`18d1:4ee0`)**, and let you read/repair the 12 MiB `nflasha10` partition at **8+ MB/s**.

```mermaid
flowchart LR
    A["0. Preflight<br/>preflight_check.py"] --> B["1. Pico Open-Drain v15<br/>inspect_pico.py<br/>push_pull_build=0"]
    B --> C["2. 2-Wire + Multimeter<br/>Green 2+7 / Purple A5+7"]
    C --> D["3. Wave Injection 45s<br/>Power ON → 2s Red Blink<br/>Wait Full 45s → Swap USB"]
    D --> E["4. 18d1:4ee0 Ready<br/>Wait 5s → bootstrap.py<br/>stage2 Keepalive"]
    E --> F["5. Double-Fetch<br/>fetch_partition.py<br/>12 MiB 8+ MB/s"]
    F --> G["6. Offline Inspect / Patch<br/>inspect_nflasha10.py<br/>patch_nflasha10_preload.py"]
    G --> H["7. Flash 4 KiB Only<br/>Double-Readback Match<br/>Battery Pull 10s → Alive"]
```

---

## Verified Camera & Host OS Compatibility

| Camera Model | Multi Port Location | `nflasha10` Offset / Size | Hardware Verification (see [`docs/CASE_STUDIES.md`](docs/CASE_STUDIES.md)) |
| --- | --- | --- | --- |
| **Sony α6400 (`ILCE-6400`)** | Middle of left side | `0x0ac00000` / 12 MiB | Multi-unit verified: Orange Pi 3B **`8.13 MB/s`**; Windows + Zadig recovered 2 s boot-loop soft brick |
| **Sony α6600 (`ILCE-6600`)** | **Top** of left side | `0x0ac00000` / 12 MiB | Full unbrick verified: Purple board **`A5-GND + Pin 7`**, Windows pure `pyusb` **`8.25 MB/s`**, 4-byte surgical patch |
| **Sony α6100 (`ILCE-6100`)** | Left side | `0x0ac00000` / 12 MiB | Community bench verified: 2-wire open-drain + Micro-USB swap + `~7–8 MB/s` |

| Host OS | Fastboot Status | Notes |
| --- | --- | --- |
| **Native Linux / Raspberry Pi / Orange Pi** | **★ Recommended (`0.001 s` response)** | Zero drivers required; Orange Pi 3B fetched 12 MiB `nflasha10` at **`8.13 MB/s` (1.48 s)** |
| **Windows 10/11 + Zadig WinUSB** | **A6400 & A6600 Unbrick Verified** | Bind `18D1:4EE0` to **WinUSB** via [Zadig](https://zadig.akeo.ie/); pure `pyusb` tools need **no `fastboot.exe`** (`8.25 MB/s` verified on A6600) |
| **macOS 27 (Apple Silicon)** | **Not Recommended for Fastboot** | Fine for flashing Pico `.uf2`, but stock `stage1.bin` hits a 20 s EP0 timeout (`active config=0` / `0xe00002d8`) on macOS 27; use Linux/SBC or Windows for Fastboot |

---

## Quick Start (Backup & Surgical Unbrick)

0. **Run Zero-Write Preflight Check (do NOT connect camera yet)**:
   ```bash
   # Linux: sudo apt-get install -y python3-serial python3-usb libusb-1.0-0 fastboot
   # Windows (no fastboot.exe required): pip install pyserial pyusb libusb-package
   python3 tools/preflight_check.py
   ```
1. **Flash & Self-Check Pico Open-Drain Firmware**:
   Hold **BOOTSEL** on an RP2040 Pico, copy [`firmware/zve10_pico_od_reset.ino.uf2`](firmware/zve10_pico_od_reset.ino.uf2) to `RPI-RP2`, then verify:
   ```bash
   python3 vendor/toolkit_fastboot/pico/inspect_pico.py --port /dev/ttyACM0
   # Expect: "firmware": "zve10_uart_od 15", "push_pull_build": 0
   ```
2. **Wire Minimal 2-Wire Multi 15-pin Cable** (see [`docs/HARDWARE_WIRING.md`](docs/HARDWARE_WIRING.md)):
   - **Green dual-sided PCB**: **Pad `2` (`GND`)** ↔ Pico **Pin 38 (`GND`)**; **Pad `7` (`BOOT_IN`)** ↔ Pico **Pin 34 (`GP28_A2`)**
   - **Purple single-row header board (`1..10, A1..A5`)**: Pad `2` is NOT a usable GND — wire **`A5-GND`** ↔ Pico **Pin 38 (`GND`)** and **Pin `7` (`BOOT_IN`)** ↔ Pico **Pin 34 (`GP28_A2`)**
   - With camera battery **removed**, verify chosen `GND` pad ↔ Multi plug metal shell is `0 Ω` and Pin `7` ↔ `GND` is high-Z (never touch power pins `1 / 5 / 9 / 10`).

| Green PCB Solder Macro (Pads `2` & `7` only) | Pico H Back Pinout (Red `GND` Pin 38 · Blue `GP28_A2` Pin 34) |
| :---: | :---: |
| <img src="docs/images/multi-15pin-solder-2-7.jpg" alt="Multi 15-pin pads 2 and 7 soldered" width="380"> | <img src="docs/images/pico-h-wiring-gnd-gp28.jpg" alt="Pico H Pin 38 GND and Pin 34 GP28_A2 wiring" width="380"> |

| Purple Single-Row Board — Front Photo (`1–10, A1–A5`) | Purple Single-Row Board — Back Photo (`A1–A5` Traces) |
| :---: | :---: |
| <img src="docs/images/multi-15pin-purple-front.jpg" alt="Purple single-row Sony Multi 15-pin board front photo (1-10, A1-A5)" width="380"> | <img src="docs/images/multi-15pin-purple-back.jpg" alt="Purple single-row Sony Multi 15-pin board back photo (A1-A5 traces)" width="380"> |

| Purple Single-Row Header Board Wiring (`A5-GND` + Pin `7` · Verified on A6600 / A6400) |
| :---: |
| <img src="docs/images/multi-15pin-purple-wiring.png" alt="Purple single-row Sony Multi 15-pin 2-wire open-drain wiring diagram (A5-GND to Pico Pin 38 and Pin 7 to Pico Pin 34)" width="780"> |

3. **Enter `ZVE10-fastboot` (45 s + Manual Zadig on Windows + 5 s Timing) & Load `stage2` Keepalive**:
   > [!IMPORTANT]
   > **Windows Users (Critical)**: After entering Fastboot and swapping to Micro-USB, you **must manually open [Zadig](https://zadig.akeo.ie/) as Administrator** (`Options → List All Devices` → select **`18D1:4EE0` / `ZVE10-fastboot`** — **NEVER Pico `2E8A:000A`** — and install **`WinUSB`**), otherwise Windows / `pyusb` will **not** enumerate the Fastboot device! Open Zadig beforehand so you don't lose the 4-minute `stage1` window (elevated UAC windows cannot be clicked by AI agents).
   ```bash
   sudo python3 -u vendor/toolkit_fastboot/pico/inject_payload.py \
     --port /dev/ttyACM0 --file vendor/toolkit_fastboot/prebuilt/stage1.bin \
     --duration 45 --record-gap 0.002 --no-reset
   # Switch camera ON -> wait a FULL 45 s once red LED blinks every 2 s ->
   # unplug Multi & plug known-good data Micro-USB (replug camera end 2s if needed) ->
   # Windows: manually open Zadig (Admin), bind 18D1:4EE0 to WinUSB -> wait 5 s:
   sudo python3 vendor/toolkit_fastboot/host/bootstrap.py \
     --file vendor/toolkit_fastboot/prebuilt/stage2-flash.bin --usb-only
   ```
4. **Double-Fetch `nflasha10` & Inspect FAT12 Health (100% Read-Only)**:
   ```bash
   sudo python3 tools/fetch_partition.py --partition nflasha10 --out nflasha10_backup.bin
   python3 tools/inspect_nflasha10.py nflasha10_backup.bin
   ```
5. **(Boot-Loop Rescue Only) Surgical 4 KiB `/ld.so.preload` Removal + Post-Write Verification**:
   ```bash
   python3 tools/patch_nflasha10_preload.py nflasha10_backup.bin
   sudo python3 tools/patch_nflasha10_preload.py nflasha10_backup.bin --flash-nflasha10 --confirm-same-camera
   sudo python3 tools/fetch_partition.py --partition nflasha10 --out nflasha10_after_write.bin
   # Confirm post-write SHA-256 == offline fixed image, then unplug USB & pull battery for 10 s.
   ```

---

## Included Tools

| Script | Mode | Requires `fastboot.exe`? | Purpose |
| --- | --- | :---: | --- |
| [`tools/preflight_check.py`](tools/preflight_check.py) | Read-only | No | Checks Python deps, libusb backend, and exact SHA-256 of firmware/stage1/stage2 (`--usb` scans devices) |
| [`tools/fetch_partition.py`](tools/fetch_partition.py) | Read-only | No (`pyusb`) | Double-fetches `nflasha10` over stage2 fastboot and asserts 100% matching SHA-256 |
| [`tools/inspect_nflasha10.py`](tools/inspect_nflasha10.py) | Read-only | No | Parses FAT12 BPB/root entries; distinguishes active `/ld.so.preload` from inert backup strings & verifies stock font |
| [`tools/patch_nflasha10_preload.py`](tools/patch_nflasha10_preload.py) | Offline default / `nflasha10` only | No (`pyusb`) | Removes active `/ld.so.preload` (typically 4 bytes), builds a `4,136 B` libsparse patch, and optionally flashes only block 0 |

## Acknowledgements

- **Special thanks to Alex Scapillati** ([`zv-e10-toolkit#6`](https://github.com/dino2048/zv-e10-toolkit/issues/6)) for sharing his complete **Sony ILCE-6100** bench unbrick notes and wiring photos—2-wire open-drain Pico (`GP28` + `GND`), reversed `1–10` breakout silkscreen, Micro-USB cable swap + 2 s replug `VBUS` trick, and `nflasha5` (`WBI1`) `/usr/sdmnt` lessons.
- **Special thanks to Zikang (子康)** for real-hardware **Sony ILCE-6600 (A6600)** full unbrick verification (`8.25 MB/s`), uncovering the purple single-row Multi breakout **`A5-GND` + Pin `7`** wiring requirement, and inspiring the pure-`pyusb` 4 KiB surgical `/ld.so.preload` patcher.
- **Special thanks to Ajie (阿杰)** and community testers for verifying the A6400 45 s VBUS wait, 5 s bulk grace period, and FAT12 `LD.SO.PRELOA` 8.3 truncation on real hardware.
- See [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) for upstream MIT attributions (`dino2048/zv-e10-toolkit`, `nolan2628/ZVE10-Astra-Public`).
