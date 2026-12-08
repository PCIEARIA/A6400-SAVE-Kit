---
name: a6400-save-kit
description: Safely guide a Sony ILCE-6400 / ILCE-6100 (CXD90045) owner through hardware BootROM Fastboot rescue setup using a Raspberry Pi Pico (RP2040 open-drain), Sony Multi 15-pin 2-wire cable, and Linux/SBC or Windows host. Use when wiring Pico, flashing open-drain UF2, entering ZVE10-fastboot, backing up nflasha10, or recovering a bricked nflasha10 partition.
---

# A6400-SAVE-Kit — Hardware BootROM Fastboot Rescue Skill

> **Cross-Agent Skill** (Claude Code · Antigravity · Cursor · Codex · Hermes · OpenClaw)  
> Repo: https://github.com/PCIEARIA/A6400-SAVE-Kit  
> Hardware-verified on Sony `ILCE-6400` (FW 2.00) with **Raspberry Pi Pico H (RP2040)** + **Sony Multi 15-pin 2-wire breakout** + **Linux SBC (Orange Pi 3B)** / **Windows + Zadig WinUSB**.

---

## Hard Safety Rules (NEVER Violate)

1. **NEVER touch `nflasha5` (`WBI1`) or `nflasha15` (`/usr`)** for a Level-2 `nflasha10` brick (looping reboot / `054C:0994` HID only). Only inspect/repair/restore `nflasha10` (12 MiB, offset `0x0ac00000`).
2. **NEVER flash another camera's `nflasha10` dump** onto a different camera body. Only restore a verified backup fetched from the **same physical camera**, or repair the live camera's own double-fetched `nflasha10` offline.
3. **NEVER connect Pico `GP28` to the camera before**:
   - Flashing `-DOPEN_DRAIN` firmware (`firmware/zve10_pico_od_reset.ino.uf2`) and verifying `inspect_pico.py` reports `"firmware": "zve10_uart_od 15"` and `"push_pull_build": 0`.
   - Verifying with a multimeter (camera battery **REMOVED**) that the `GND` pad has `0 Ω` to the **Multi metal connector shell** (do NOT trust the tripod socket — anodizing can read `OL`), and that the `BOOT_IN` pad is high impedance (`~10 kΩ` to `MΩ` depending on meter), **NOT** the `~50 Ω` `MULTI_DC` (+3.3V) power pin (pad 5/9).
4. **ALWAYS double-fetch (`tools/fetch_partition.py`)** and assert **100% identical SHA-256** before doing any offline edit or eMMC write.
5. **NEVER execute `fastboot flash` / `restore_rescue.py`** without explicit user confirmation after all offline gates pass.

---

## Host OS Choice (Critical)

| Host OS | Status for A6400 `stage1.bin` | Notes |
| --- | --- | --- |
| **Native Linux / Raspberry Pi / Orange Pi** | **BEST (Recommended)** | Zero driver install, `0.001s` `getvar version = 0.4`, `8+ MB/s` `fetch` |
| **Windows 10/11 + Zadig WinUSB** | **Verified OK** | Install WinUSB on `18D1:4EE0` via Zadig (`Options -> List All Devices`) |
| **macOS 27 (Apple Silicon)** | **NOT Recommended for Fastboot** | `stage1.bin` enumerates `18d1:4ee0` then hits a 20 s EP0 timeout (`active config=0` / `0xe00002d8 kIOReturnNotReady`). Use Mac to flash Pico UF2 only, then use Linux/SBC or Windows for Fastboot. |

---

## Step 1 — Flash & Self-Check Pico (DO NOT Connect to Camera Yet)

1. Hold **BOOTSEL** on Raspberry Pi Pico (RP2040), plug into USB, copy `firmware/zve10_pico_od_reset.ino.uf2` (SHA-256 `07a804d9...`) to `RPI-RP2`.
2. Run self-check:
   ```bash
   python3 vendor/toolkit_fastboot/pico/inspect_pico.py --port /dev/ttyACM0  # or COM3 / /dev/cu.usbmodem*
   ```
3. Require exact match: `"firmware": "zve10_uart_od 15"`, `"push_pull_build": 0`, `"mode": 0`, `"pull_up": 0`, `"pull_down": 0`.

---

## Step 2 — Multi 15-pin Minimal 2-Wire Pinout & Multimeter Gate

On standard Sony Multi 15-pin male PCB (`9 8 7 6 5 4 3 2` silkscreen side):
- **Pad `2` (`GND`)** ↔ **Pico Pin 38 (`GND`)**
- **Pad `7` (`BOOT_IN / UART_RX`)** ↔ **Pico Pin 34 (`GP28_A2`)**
- Leave ALL other pins disconnected (`GP27`, `GP29`, `3V3`, `VSYS`, `VBUS` untouched).

Before connecting to Pico, **remove camera battery**, plug Multi breakout into camera, and confirm:
1. Pad `2` ↔ Multi plug metal shell = **`0 Ω`** (continuity beep).
2. Pad `2` wire ↔ Pad `2` solder, Pad `7` wire ↔ Pad `7` solder = both **`0 Ω`**.
3. Pad `7` wire ↔ Pad `2` wire = **high impedance** (`~10 kΩ` or `MΩ` range — NEVER `0 Ω` or `~50 Ω`!).

---

## Step 3 — Enter `ZVE10-fastboot` (A6400 45s + 5s Golden Timing)

1. Insert battery into A6400, keep power switch **OFF**, plug in Multi 15-pin cable, connect Pico to Linux/Windows host.
2. Start BootROM wave (`--no-reset`):
   ```bash
   sudo python3 -u vendor/toolkit_fastboot/pico/inject_payload.py \
     --port /dev/ttyACM0 \
     --file vendor/toolkit_fastboot/prebuilt/stage1.bin \
     --duration 45 --record-gap 0.002 --no-reset
   ```
3. As soon as `group 1:` prints → **flip camera switch ON**.
4. When the camera red LED blinks **once every 2 seconds** (`stage1` alive) → **KEEP Multi plugged in and count a full 45 seconds** (do NOT swap early — A6400's VBUS edge register does not trigger early exit, so `stage1` relies on the 30 s timeout).
5. After 45 seconds → unplug Multi breakout → plug a **known-good data Micro-USB cable** from host into camera (unplug camera end for 2 s and replug once if needed).
6. Once `ZVE10-fastboot` enumerates → **WAIT 5 FULL SECONDS** before sending the first command (avoids A6400 bulk-endpoint enable race):
   ```bash
   sudo fastboot devices
   sudo fastboot getvar version   # Expect: version: 0.4
   ```

---

## Step 4 — Load `stage2` (Keepalive) & Double-Fetch `nflasha10` (100% Read-Only)

```bash
# 1. Load stage2 (enables Darwin 0x16 keepalive — disables 4-minute auto-reset)
sudo python3 vendor/toolkit_fastboot/host/bootstrap.py \
  --file vendor/toolkit_fastboot/prebuilt/stage2-flash.bin --usb-only

# 2. Verify stage2 & inspect partition table
sudo fastboot getvar version-bootloader   # stage2-flash-20261026
sudo fastboot oem partition

# 3. Double-fetch 12 MiB nflasha10 & verify bit-exact SHA-256
sudo python3 tools/fetch_partition.py --partition nflasha10 --out nflasha10_backup.bin

# 4. Inspect FAT12 health (read-only)
python3 tools/inspect_nflasha10.py nflasha10_backup.bin
```

To exit cleanly without modifying eMMC: unplug USB and pull the camera battery for 5 seconds.
