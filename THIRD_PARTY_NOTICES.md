# Third-Party Notices and Attribution

This repository contains **ZERO** Sony proprietary firmware, eMMC dumps, fonts, shared libraries, or private keys. All Sony assets remain the intellectual property of Sony Group Corporation.

## Bundled Open-Source Components

1. **zv-e10-toolkit (`vendor/toolkit_fastboot/`)**
   - Upstream: https://github.com/dino2048/zv-e10-toolkit
   - License: MIT License (Copyright (c) 2024 dino2048)
   - Usage: Bare-metal CXD90045 BootROM `stage1.bin` USB Fastboot bootstrap, `stage2-flash.bin` long-session (`Darwin 0x16` keepalive) eMMC read/write engine, RP2040 open-drain injector firmware (`zve10_pico_od_reset.ino`), and Python host tools (`inject_payload.py`, `inspect_pico.py`, `bootstrap.py`, `restore_rescue.py`).

2. **ZVE10-Astra-Public**
   - Upstream: https://github.com/nolan2628/ZVE10-Astra-Public
   - License: MIT License (Copyright (c) 2026 ZVE10-ASTRA-Port Contributors)
   - Usage: Packaged `toolkit_fastboot` reference & CXD90045 BootROM rescue engineering methodology.

3. **Special Thanks — Alex Scapillati (`ILCE-6100` Multi-Port Bench Notes)**
   - Reference: https://github.com/dino2048/zv-e10-toolkit/issues/6
   - Contributions: Verified out-of-the-box `stage1.bin` / `stage2-flash.bin` (`darwin_kick()` + 8-bit HS eMMC ~7–8 MB/s) on CXD90045 15-pin Multi bodies; pioneered the minimal 2-wire open-drain Raspberry Pi Pico (`GP28` Pin 34 + `GND` Pin 38) + standard Micro-USB cable-swap setup; documented the reversed `1–10` breakout silkscreen (`Pad 2 = GND`, `Pad 7 = BOOT_IN`, avoid `Pad 1 = XPWR_ON`), `A1–A5` contact caveat, 2-second Micro-USB replug `VBUS` trick, WSL2 `usbipd` polling quirk, and `nflasha5` (`WBI1`) `/usr/sdmnt` ext2 block-layout lesson.

4. **Community Hardware Rescue Experience**
   - A6400 Multi 15-pin 2-wire electrical verification protocol, 45-second VBUS handoff timing, 5-second bulk endpoint grace wait, and FAT12 8.3 (`ld.so.preloa`) findings verified on real Sony ILCE-6400 FW 2.00 cameras by community testers and `PCIEARIA`.
   - Real-hardware **Sony ILCE-6600 (A6600)** unbrick verification (`8.25 MB/s` `nflasha10` readback, purple single-row breakout `A5-GND + Pin 7` wiring, Windows pure-`pyusb` 4 KiB surgical `/ld.so.preload` sparse recovery) contributed by **Zikang (子康)**.
