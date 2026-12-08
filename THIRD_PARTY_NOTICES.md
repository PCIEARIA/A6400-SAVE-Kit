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

3. **Community Hardware Rescue Experience**
   - A6400 Multi 15-pin 2-wire electrical verification protocol, 45-second VBUS handoff timing, 5-second bulk endpoint grace wait, and FAT12 8.3 (`ld.so.preloa`) findings verified on real Sony ILCE-6400 FW 2.00 cameras by community testers and `PCIEARIA`.
