<div align="center">

# A6400-SAVE-Kit

### Solderless-Body BootROM Fastboot Rescue & `nflasha10` Backup Kit for Sony α6400 / α6600 / α6100 (CXD90045)

<p>
  <img src="https://img.shields.io/static/v1?label=Target&message=ILCE-6400%20%C2%B7%206600%20%C2%B7%206100%20(CXD90045)&color=0ea5e9&style=flat-square" alt="Target" />
  <img src="https://img.shields.io/badge/Hardware-RP2040%20Pico%20%2B%20Multi%2015--pin%20(2--Wire)-10b981?style=flat-square" alt="Hardware" />
  <img src="https://img.shields.io/badge/Verified-A6400%20%26%20A6600%20Unbrick%208.25%20MB%2Fs-f97316?style=flat-square" alt="Verified" />
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-6366f1?style=flat-square" alt="MIT License" /></a>
</p>

<p>
  <a href="README.md">繁體中文</a> &nbsp;·&nbsp; <a href="README.zh-CN.md">简体中文</a> &nbsp;·&nbsp; <b>English</b>
</p>

<p>
  <a href="docs/HARDWARE_WIRING.md"><b>🔌 2-Wire Pinout & Multimeter Gate</b></a> &nbsp;|&nbsp;
  <a href="docs/A6400_PITFALLS.md"><b>🧯 A6400 Hardware Pitfalls</b></a> &nbsp;|&nbsp;
  <a href="skills/a6400-save-kit/SKILL.md"><b>🤖 AI Agent Rescue Skill</b></a> &nbsp;|&nbsp;
  <a href="THIRD_PARTY_NOTICES.md"><b>🙏 Attribution</b></a>
</p>

</div>

> [!TIP]
> **🤖 Using an AI Coding Agent (Claude Code, Antigravity, Cursor, Codex, Hermes)?**
> Pass [`skills/a6400-save-kit/SKILL.md`](skills/a6400-save-kit/SKILL.md) to your AI so it guides you step-by-step through multimeter verification, Pico open-drain firmware validation, the A6400 45 s + 5 s Fastboot timing, and read-only double-fetch `nflasha10` backup.

> [!CAUTION]
> **Hard Safety Rules**
> 1. **Zero Proprietary Sony Files**: This repository contains NO Sony firmware, fonts, or eMMC dumps.
> 2. **Never Cross-Flash `nflasha10`**: Only restore a verified backup dumped from the **same physical camera**, or repair that camera's own double-fetched `nflasha10` offline.
> 3. **Never Touch `nflasha5` (`WBI1`) or `nflasha15` (`/usr`)**: Boot-loop soft bricks caused by `/etc/ld.so.preload` or corrupted `/tmp/images/*.ltt` live strictly inside the 12 MiB **`nflasha10`** FAT12 partition.
> 4. **Open-Drain + Multimeter First**: Verify `"push_pull_build": 0` on Pico AND confirm `GND` / high-Z `BOOT_IN` (avoiding the `~50 Ω` `MULTI_DC` +3.3V power pin) before ever connecting Pico to your camera.

---

## Host OS Compatibility (Hardware-Verified)

| Host OS | A6400 Fastboot Status | Notes |
| --- | --- | --- |
| **Native Linux / Raspberry Pi / Orange Pi** | **★ Recommended (`0.001 s` response)** | Zero drivers required; Orange Pi 3B fetched 12 MiB `nflasha10` at **`8.13 MB/s` (1.48 s)** |
| **Windows 10/11 + Zadig WinUSB** | **A6400 & A6600 Unbrick Verified** | Bind `18D1:4EE0` to **WinUSB** via [Zadig](https://zadig.akeo.ie/); pure `pyusb` tools need **no `fastboot.exe`** (`8.25 MB/s` verified on A6600) |
| **macOS 27 (Apple Silicon)** | **Not Recommended for Fastboot** | Fine for flashing Pico `.uf2`, but stock `stage1.bin` hits a 20 s EP0 timeout (`active config=0` / `0xe00002d8`) on macOS 27; use Linux/SBC or Windows for Fastboot |

---

## Quick Start (Read-Only Stock `nflasha10` Backup)

1. **Flash Pico Open-Drain Firmware (do NOT connect to camera yet)**:
   Hold **BOOTSEL** on an RP2040 Pico, copy [`firmware/zve10_pico_od_reset.ino.uf2`](firmware/zve10_pico_od_reset.ino.uf2) to `RPI-RP2`, then verify:
   ```bash
   python3 vendor/toolkit_fastboot/pico/inspect_pico.py --port /dev/ttyACM0
   # Expect: "firmware": "zve10_uart_od 15", "push_pull_build": 0
   ```
2. **Wire Minimal 2-Wire Multi 15-pin Cable** (see [`docs/HARDWARE_WIRING.md`](docs/HARDWARE_WIRING.md)):
   - **Green dual-sided PCB**: **Pad `2` (`GND`)** ↔ Pico **Pin 38 (`GND`)**; **Pad `7` (`BOOT_IN`)** ↔ Pico **Pin 34 (`GP28_A2`)**
   - **Purple single-row header board (`1..10, A1..A5`)**: Pad `2` is NOT a usable GND — wire **`A5-GND`** ↔ Pico **Pin 38 (`GND`)** and **Pin `7` (`BOOT_IN`)** ↔ Pico **Pin 34 (`GP28_A2`)**
   - With camera battery **removed**, verify your chosen `GND` pad ↔ Multi plug metal shell is `0 Ω` and Pin `7` ↔ `GND` is high-Z (never touch power pins `1 / 5 / 9 / 10`).

| Multi 15-pin Solder Macro (Pads `2` & `7` only) | Pico H Back Pinout (Red `GND` Pin 38 · Blue `GP28_A2` Pin 34) |
| :---: | :---: |
| <img src="docs/images/multi-15pin-solder-2-7.jpg" alt="Multi 15-pin pads 2 and 7 soldered" width="380"> | <img src="docs/images/pico-h-wiring-gnd-gp28.jpg" alt="Pico H Pin 38 GND and Pin 34 GP28_A2 wiring" width="380"> |
3. **Enter `ZVE10-fastboot` (A6400 45 s + 5 s Timing)**:
   ```bash
   sudo apt-get install -y fastboot python3-serial python3-usb libusb-1.0-0
   sudo python3 -u vendor/toolkit_fastboot/pico/inject_payload.py \
     --port /dev/ttyACM0 --file vendor/toolkit_fastboot/prebuilt/stage1.bin \
     --duration 45 --record-gap 0.002 --no-reset
   # Switch camera ON -> wait a FULL 45 s once red LED blinks every 2 s ->
   # unplug Multi & plug known-good data Micro-USB -> wait 5 s after enumeration:
   sudo fastboot devices
   sudo fastboot getvar version   # Expect: version: 0.4
   ```
4. **Load `stage2` (Keepalive) & Double-Fetch `nflasha10`**:
   ```bash
   sudo python3 vendor/toolkit_fastboot/host/bootstrap.py \
     --file vendor/toolkit_fastboot/prebuilt/stage2-flash.bin --usb-only
   sudo python3 tools/fetch_partition.py --partition nflasha10 --out nflasha10_stock.bin
   python3 tools/inspect_nflasha10.py nflasha10_stock.bin
   ```
5. **(Boot-loop rescue only) Surgical 4 KiB `/ld.so.preload` Removal**: Generate and verify the minimal offline sparse patch (`4,136 B`, typically 4 bytes changed) via `python3 tools/patch_nflasha10_preload.py nflasha10_backup.bin`, then write only `nflasha10` with `--flash-nflasha10 --confirm-same-camera` (pure `pyusb`, no `fastboot.exe`) and immediately double-readback verify with `tools/fetch_partition.py`.

## Acknowledgements

- **Special thanks to Alex Scapillati** ([`zv-e10-toolkit#6`](https://github.com/dino2048/zv-e10-toolkit/issues/6)) for generously sharing his complete **Sony ILCE-6100** bench unbrick notes and wiring photos—including the clean **2-wire open-drain Raspberry Pi Pico (`GP28` Pin 34 + `GND` Pin 38)** setup, the reversed `1–10` Multi breakout silkscreen numbering (`Pad 2 = GND`, `Pad 7 = BOOT_IN`, never touch `Pad 1 = XPWR_ON`), the `A1–A5` recessed USB contact caveat favoring a standard Micro-USB cable swap, the 2-second camera-end Micro-USB replug `VBUS` trick, out-of-the-box `stage1.bin` / `stage2-flash.bin` verification, and the critical `nflasha5` (`WBI1`) / `/usr/sdmnt` block-layout lesson.
- **Special thanks to Zikang (子康)** for real-hardware **Sony ILCE-6600 (A6600)** full unbrick verification (`8.25 MB/s`), uncovering the purple single-row Multi breakout **`A5-GND` + Pin `7`** wiring requirement, and inspiring the pure-`pyusb` 4 KiB surgical `/ld.so.preload` patcher.

See [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) for upstream MIT attributions (`dino2048/zv-e10-toolkit`, `nolan2628/ZVE10-Astra-Public`).
