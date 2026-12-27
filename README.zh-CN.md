<div align="center">

# A6400-SAVE-Kit

### Sony α6400 / α6600 / α6100（CXD90045）免拆机 BootROM Fastboot 救砖与 `nflasha10` 备份工具包

<p>
  <img src="https://img.shields.io/static/v1?label=Target&message=ILCE-6400%20%C2%B7%206600%20%C2%B7%206100%20(CXD90045)&color=0ea5e9&style=flat-square" alt="Target" />
  <img src="https://img.shields.io/badge/Hardware-RP2040%20Pico%20%2B%20Multi%2015--pin%20(2--Wire)-10b981?style=flat-square" alt="Hardware" />
  <img src="https://img.shields.io/badge/Verified-A6400%20%26%20A6600%20Unbrick%208.25%20MB%2Fs-f97316?style=flat-square" alt="Verified" />
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-6366f1?style=flat-square" alt="MIT License" /></a>
</p>

<p>
  <a href="README.md">繁體中文</a> &nbsp;·&nbsp; <b>简体中文</b> &nbsp;·&nbsp; <a href="README.en.md">English</a>
</p>

<p>
  <a href="docs/HARDWARE_WIRING.md"><b>🔌 2 线接线与万用表防烧指南</b></a> &nbsp;|&nbsp;
  <a href="docs/A6400_PITFALLS.md"><b>🧯 A6400 实机踩坑实录</b></a> &nbsp;|&nbsp;
  <a href="skills/a6400-save-kit/SKILL.md"><b>🤖 AI Agent 救砖 Skill</b></a> &nbsp;|&nbsp;
  <a href="THIRD_PARTY_NOTICES.md"><b>🙏 上游致谢</b></a>
</p>

</div>

> [!TIP]
> **🤖 在用 AI 编程助手（Claude Code / Antigravity / Cursor / Codex / Hermes）？**
> 直接把 [`skills/a6400-save-kit/SKILL.md`](skills/a6400-save-kit/SKILL.md) 丢给 AI，让它按步骤核对你的万用表阻值、自检 Pico 开漏固件、走 45 秒＋5 秒 A6400 黄金时序进 Fastboot 并完成双采 `nflasha10` 备份。

> [!CAUTION]
> **救砖安全铁律（动手前必读）**
> 1. **零专有固件**：本仓库**不包含**任何索尼专有固件、字体文件或机身 eMMC 镜像。
> 2. **严禁跨机刷 `nflasha10`**：每台相机只能还原**同机亲采**的备份，或离线修复从本机双采读出的 `nflasha10`。
> 3. **绝不碰 `nflasha5`（`WBI1`）与 `nflasha15`（`/usr`）**：误改 `/etc/ld.so.preload` 或写爆 `nflasha10` 损坏字体造成的循环重启（仅枚举 `054C:0994` HID）全部位于 12 MiB 的 **`nflasha10`**，只需读写该分区即可 3 秒复活。
> 4. **先刷开漏固件、先测万用表，再接相机**：未验证 `push_pull_build=0` 并避开 `50 Ω` 3.3V 电源脚前，严禁把 Pico 连到相机。

---

## 主机系统实测兼容性

| 主机环境 | A6400 Fastboot 实测结果 | 说明 |
| --- | --- | --- |
| **原生 Linux / 树莓派 / Orange Pi** | **★ 强烈推荐（0.001 s 通关）** | 零驱动，Orange Pi 3B 实测读取 `nflasha10` 达 **`8.13 MB/s`（1.48 s/次）** |
| **Windows 10 / 11 ＋ Zadig WinUSB** | **A6400 / A6600 实机救砖通关** | 用 [Zadig](https://zadig.akeo.ie/) 为 `18D1:4EE0` 安装 **WinUSB**；全程纯 `pyusb`（**免装 `fastboot.exe`**），实测 A6600 达 **`8.25 MB/s`** |
| **macOS 27（Apple Silicon）** | **不建议用于 Fastboot** | 可刷 Pico `.uf2`，但原版 `stage1.bin` 在 macOS 27 会出现 20 s EP0 超时（`active config=0` / `0xe00002d8`）；Fastboot 阶段请改用 Linux / SBC 或 Windows |

---

## 快速上手（备份本机纯净原厂 `nflasha10`）

1. **刷入开漏版 Pico 固件（先别接相机）**：按住 RP2040 Pico 的 **`BOOTSEL`** 插 USB，把 [`firmware/zve10_pico_od_reset.ino.uf2`](firmware/zve10_pico_od_reset.ino.uf2) 拷入 `RPI-RP2`，再用 `inspect_pico.py` 确认 `"firmware": "zve10_uart_od 15"` 且 `"push_pull_build": 0`。
2. **极简 2 线焊接 ＋ 万用表防烧裁决**（详见 [`docs/HARDWARE_WIRING.md`](docs/HARDWARE_WIRING.md)）：
   - **绿色双面小板**：背面 **`2` 号（`GND`）** ↔ Pico `Pin 38 (GND)`；**`7` 号（`BOOT_IN`）** ↔ Pico `Pin 34 (GP28_A2)`
   - **紫色单排排针板（正序 `1..10, A1..A5`）**：实测 `2` 号非可用地，请改接 **`A5-GND` 排针** ↔ Pico `Pin 38 (GND)`；**`7` 号排针（`BOOT_IN`）** ↔ Pico `Pin 34 (GP28_A2)`
   - 拔掉相机电池确认所接 GND 脚对 **Multi 金属外壳** 为 `0 Ω`、`7` 号对 GND 为高阻（避开 `1 / 5 / 9 / 10` 等电源脚）。

| Multi 15-pin 实物焊接（仅焊 `2` 与 `7`） | Pico H 背面接线（红 `GND` Pin 38 · 蓝 `GP28_A2` Pin 34） |
| :---: | :---: |
| <img src="docs/images/multi-15pin-solder-2-7.jpg" alt="Multi 15-pin 焊盘 2 与 7 实物焊接" width="380"> | <img src="docs/images/pico-h-wiring-gnd-gp28.jpg" alt="Pico H 背面 GND 与 GP28_A2 接线" width="380"> |
3. **45 秒换线 ＋ 5 秒静待进 Fastboot**（Linux 示例）：
   ```bash
   sudo apt-get install -y fastboot python3-serial python3-usb libusb-1.0-0
   sudo python3 -u vendor/toolkit_fastboot/pico/inject_payload.py \
     --port /dev/ttyACM0 --file vendor/toolkit_fastboot/prebuilt/stage1.bin \
     --duration 45 --record-gap 0.002 --no-reset
   # 看到 group 1 -> 拨相机 ON -> 红灯 2 秒一闪后【保持小板插着数满 45 秒】
   # 满 45 秒 -> 拔小板换插好数据线 -> 枚举出 ZVE10-fastboot 后【静等 5 秒】：
   sudo fastboot devices
   sudo fastboot getvar version   # 预期：version: 0.4
   ```
4. **加载 `stage2` 保活 ＋ 双采备份 `nflasha10`（100% 纯只读）**：
   ```bash
   sudo python3 vendor/toolkit_fastboot/host/bootstrap.py \
     --file vendor/toolkit_fastboot/prebuilt/stage2-flash.bin --usb-only
   sudo python3 tools/fetch_partition.py --partition nflasha10 --out nflasha10_stock.bin
   python3 tools/inspect_nflasha10.py nflasha10_stock.bin
   ```
5. **（仅限 `ld.so.preload` 软砖救机）外科 4 KiB 清除补丁**：使用 `python3 tools/patch_nflasha10_preload.py nflasha10_backup.bin` 离线仅删除活动 `/ld.so.preload`（典型仅改 4 字节、稀疏补丁 `4,136 B`），核对无误后再以 `--flash-nflasha10 --confirm-same-camera` 纯 `pyusb` 写回并用 `fetch_partition.py` 双遍回读校验。

## 特别致谢

- **特别致谢 Alex Scapillati**（[`zv-e10-toolkit#6`](https://github.com/dino2048/zv-e10-toolkit/issues/6)）：感谢他慷慨分享 **Sony ILCE-6100** 实机救砖的完整工作台笔记与实拍——包括 **极简 2 线开漏 Raspberry Pi Pico（`GP28` Pin 34 + `GND` Pin 38）** 接法、Multi 15-pin 小板 `1–10` 焊盘反序提醒（`2 = GND`、`7 = BOOT_IN`、严禁触碰 `1 = XPWR_ON`）、`A1–A5` 接触不可靠改换标准 Micro-USB 数据线的实战建议、拔插 Micro-USB 等 2 秒触发 `VBUS` 枚举技巧，以及 `nflasha5`（`WBI1`）块布局与 `/usr/sdmnt` 的宝贵排雷经验。
- **特别致谢 子康（Zikang）**：贡献 **Sony α6600（`ILCE-6600`）** 实机救砖全链路验证（`8.25 MB/s`）、定位紫色单排板需改接 **`A5-GND` + `7 号`**，并促成 4 KiB 纯 `pyusb` 外科清除 `/ld.so.preload` 补丁工具。

详细接线、A6400 / A6600 实机避坑与上游 MIT 致谢见 [`docs/HARDWARE_WIRING.md`](docs/HARDWARE_WIRING.md)、[`docs/A6400_PITFALLS.md`](docs/A6400_PITFALLS.md) 与 [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)。
