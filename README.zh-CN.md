<div align="center">

# A6400-SAVE-Kit

### Sony α6400 / α6600 / α6100（CXD90045）免拆机 BootROM Fastboot 救砖与 `nflasha10` 备份工具包

<p>
  <img src="https://img.shields.io/badge/Target-ILCE--6400%20%2F%206600%20%2F%206100%20(CXD90045)-0ea5e9?style=flat-square" alt="Target" />
  <img src="https://img.shields.io/badge/Hardware-RP2040%20Pico%20%2B%20Multi%2015--pin%20(2--Wire)-10b981?style=flat-square" alt="Hardware" />
  <img src="https://img.shields.io/badge/Verified-A6400%20%26%20A6600%20Unbrick%208.25%20MB%2Fs-f97316?style=flat-square" alt="Verified" />
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-6366f1?style=flat-square" alt="MIT License" /></a>
</p>

<p>
  <a href="README.md">繁體中文</a> &nbsp;·&nbsp; <b>简体中文</b> &nbsp;·&nbsp; <a href="README.en.md">English</a>
</p>

<p>
  <a href="docs/RECOVERY_RUNBOOK.md"><b>🚑 完整救砖作战手册</b></a> &nbsp;|&nbsp;
  <a href="docs/HARDWARE_WIRING.md"><b>🔌 2 线接线与防烧指南</b></a> &nbsp;|&nbsp;
  <a href="docs/A6400_PITFALLS.md"><b>🧯 实机 9 大踩坑实录</b></a> &nbsp;|&nbsp;
  <a href="docs/ARCHITECTURE.md"><b>🧠 底层原理解析</b></a> &nbsp;|&nbsp;
  <a href="docs/CASE_STUDIES.md"><b>📋 4 台真机实战案例</b></a> &nbsp;|&nbsp;
  <a href="skills/a6400-save-kit/SKILL.md"><b>🤖 AI 救砖 Skill</b></a>
</p>

</div>

> [!TIP]
> **🤖 在用 AI 编程助手（Claude Code / Antigravity / Cursor / Codex / Hermes）？**
> 直接把 [`skills/a6400-save-kit/SKILL.md`](skills/a6400-save-kit/SKILL.md) 丢给 AI，让它逐步核对起飞自检、万用表阻值、Pico 开漏固件、45 秒＋5 秒黄金时序、双采 `nflasha10` 与 4 KiB 外科精准修复。

> [!CAUTION]
> **救砖安全铁律（动手前必读）**
> 1. **零专有固件**：本仓库**不包含**任何索尼专有固件、字体文件或机身 eMMC 镜像。
> 2. **严禁跨机刷 `nflasha10`**：每台相机只能还原**同机亲采**的备份，或离线修复从本机双采读出的 `nflasha10`。
> 3. **绝不碰 `nflasha5`（`WBI1`）与 `nflasha15`（`/usr`）**：误改 `/etc/ld.so.preload`、跨机型 `/dev/mem` 探针或写爆 `nflasha10` 损坏字体造成的循环重启（仅枚举 `054C:0994` HID）全部位于 12 MiB 的 **`nflasha10`**，只需精准读写该分区即可 3 秒复活。
> 4. **先刷开漏固件、先测万用表，再接相机**：未验证 `push_pull_build=0` 并避开 `50 Ω` 3.3 V 电源脚前，严禁把 Pico 连到相机。

---

## 一、它解决什么问题？能救什么砖？

在折腾 Sony α6400 / α6600 / α6100 插件（如 [`A6400-Extra-Menu`](https://github.com/PCIEARIA/A6400-Extra-Menu) 或其他实验）时，如果不慎改坏 `/etc/ld.so.preload` 或写爆 `nflasha10` 导致**开机每 2～7.5 秒循环重启、黑屏无法进入系统与 PMCA**，**无需拆机、无需飞线焊主板 eMMC**——只需一块十几元的 **Raspberry Pi Pico（RP2040）＋ 一片 Sony Multi 15-pin 公头小板（仅接 2 根线）**，即可从 CXD90045 硬件 BootROM 直接唤起 **USB Fastboot（`18d1:4ee0`）**，以 **`8+ MB/s`** 备份并外科式修复 `nflasha10`。

```mermaid
flowchart LR
    A["0. 零硬件自检<br/>preflight_check.py"] --> B["1. Pico 开漏 v15<br/>inspect_pico.py<br/>push_pull_build=0"]
    B --> C["2. 2 线接线＋万用表<br/>绿板 2+7 / 紫板 A5+7"]
    C --> D["3. 开漏发波 45s<br/>拨 ON → 红灯 2 秒一闪<br/>数满 45 秒换 Micro-USB"]
    D --> E["4. 18d1:4ee0 枚举<br/>静等 5 秒 → bootstrap.py<br/>加载 stage2 保活"]
    E --> F["5. 双采 nflasha10<br/>fetch_partition.py<br/>8+ MB/s 双遍 SHA-256"]
    F --> G["6. 离线体检／外科补丁<br/>inspect_nflasha10.py<br/>patch_nflasha10_preload.py"]
    G --> H["7. 受控写回 4 KiB<br/>双遍回读一致<br/>拔电池 10s 重启复活"]
```

---

## 二、支持机型与主机实测兼容性

| 机型 | Multi 接口位置 | `nflasha10` 偏移 / 大小 | 实机验证记录（详见 [`docs/CASE_STUDIES.md`](docs/CASE_STUDIES.md)） |
| --- | --- | --- | --- |
| **Sony α6400 (`ILCE-6400`)** | 左侧盖中间 | `0x0ac00000` / 12 MiB | 多机全通关：Orange Pi 3B 双采 **`8.13 MB/s`**；Windows + Zadig 救活 2 秒循环软砖 |
| **Sony α6600 (`ILCE-6600`)** | 左侧盖**最上方** | `0x0ac00000` / 12 MiB | 实机救砖通关：紫板 **`A5-GND + 7 号`**，Windows 免 `fastboot.exe` 纯 `pyusb` **`8.25 MB/s`**，4 字节补丁救活 |
| **Sony α6100 (`ILCE-6100`)** | 左侧盖 | `0x0ac00000` / 12 MiB | 社区实机验证：2 线开漏 + Micro-USB 换线 + `~7–8 MB/s` |

| 主机环境 | Fastboot 实测结果 | 说明 |
| --- | --- | --- |
| **原生 Linux / 树莓派 / Orange Pi** | **★ 强烈推荐（`0.001 s` 通关）** | 零驱动，Orange Pi 3B 实测读取 `nflasha10` 达 **`8.13 MB/s`（1.48 s/次）** |
| **Windows 10 / 11 ＋ Zadig WinUSB** | **A6400 / A6600 实机救砖通关** | 管理员打开 [Zadig](https://zadig.akeo.ie/) 为 `18D1:4EE0` 安装 **WinUSB**；全程纯 `pyusb`（**免装 `fastboot.exe`**），实测 A6600 达 **`8.25 MB/s`** |
| **macOS 27（Apple Silicon）** | **不建议用于 Fastboot** | 可刷 Pico `.uf2`，但原版 `stage1.bin` 在 macOS 27 会出现 20 s EP0 超时（`active config=0` / `0xe00002d8`）；Fastboot 阶段请改用 Linux / SBC 或 Windows |

---

## 三、端到端操作步骤（平时备份 & 紧急救砖）

0. **起飞前零硬件自检（先别接相机）**：
   ```bash
   # Linux: sudo apt-get install -y python3-serial python3-usb libusb-1.0-0 fastboot
   # Windows (免 fastboot.exe): pip install pyserial pyusb libusb-package
   python3 tools/preflight_check.py
   ```
1. **刷入开漏版 Pico 固件（仍不接相机）**：按住 RP2040 Pico 的 **`BOOTSEL`** 插 USB，把 [`firmware/zve10_pico_od_reset.ino.uf2`](firmware/zve10_pico_od_reset.ino.uf2) 拷入 `RPI-RP2`，用 `inspect_pico.py` 确认 `"firmware": "zve10_uart_od 15"` 且 **`"push_pull_build": 0`**。
2. **极简 2 线接线 ＋ 万用表防烧裁决**（详见 [`docs/HARDWARE_WIRING.md`](docs/HARDWARE_WIRING.md)）：
   - **绿色双面小板**：背面 **`2` 号（`GND`）** ↔ Pico `Pin 38 (GND)`；**`7` 号（`BOOT_IN`）** ↔ Pico `Pin 34 (GP28_A2)`
   - **紫色单排排针板（正序 `1..10, A1..A5`）**：实测 `2` 号非可用地，请改接 **`A5-GND` 排针** ↔ Pico `Pin 38 (GND)`；**`7` 号排针（`BOOT_IN`）** ↔ Pico `Pin 34 (GP28_A2)`
   - 拔掉相机电池确认所接 GND 脚对 **Multi 金属外壳** 为 `0 Ω`、`7` 号对 GND 为高阻（严禁碰 `1 / 5 / 9 / 10` 等电源脚）。

| 绿板实物焊接（仅焊 `2` 与 `7`） | Pico H 背面接线（红 `GND` Pin 38 · 蓝 `GP28_A2` Pin 34） |
| :---: | :---: |
| <img src="docs/images/multi-15pin-solder-2-7.jpg" alt="Multi 15-pin 焊盘 2 与 7 实物焊接" width="380"> | <img src="docs/images/pico-h-wiring-gnd-gp28.jpg" alt="Pico H 背面 GND 与 GP28_A2 接线" width="380"> |

| 紫色单排排针板实物正面（正序 `1–10, A1–A5`） | 紫色单排排针板实物背面（`A1–A5` 走线） |
| :---: | :---: |
| <img src="docs/images/multi-15pin-purple-front.jpg" alt="Sony Multi 15-pin 紫色单排排针板实物正面（1-10 与 A1-A5）" width="380"> | <img src="docs/images/multi-15pin-purple-back.jpg" alt="Sony Multi 15-pin 紫色单排排针板实物背面（A1-A5 走线）" width="380"> |

| 紫色单排排针板接线图（`A5-GND` + `7 号` · A6600 / A6400 实机验证） |
| :---: |
| <img src="docs/images/multi-15pin-purple-wiring.png" alt="Sony Multi 15-pin 紫色单排排针板 2 线开漏接线图（A5-GND 与 7 号接 Pico Pin 38 与 Pin 34）" width="780"> |

3. **45 秒换线 ＋ Windows 手动打开 Zadig 连接 Fastboot ＋ 5 秒静待进 `stage2` 保活**：
   > [!IMPORTANT]
   > **Windows 用户必读**：相机进入 Fastboot 换插 Micro-USB 后，**必须手动以管理员身份打开 [Zadig](https://zadig.akeo.ie/)**（`Options → List All Devices` → 选中 **`18D1:4EE0` / `ZVE10-fastboot`**，**绝不要选 Pico `2E8A:000A`** → 安装 **`WinUSB`**），否则 Windows 与 `pyusb` 无法枚举出相机 Fastboot 设备！建议发波前先手动打开 Zadig 待命（管理权限窗口 AI 无法代点）。
   ```bash
   sudo python3 -u vendor/toolkit_fastboot/pico/inject_payload.py \
     --port /dev/ttyACM0 --file vendor/toolkit_fastboot/prebuilt/stage1.bin \
     --duration 45 --record-gap 0.002 --no-reset
   # 看到 group 1 -> 拨相机 ON -> 红灯 2 秒一闪后【保持小板插着数满 45 秒】
   # 满 45 秒 -> 拔小板换插数据线（必要时相机端拔下等 2 秒重插）-> Windows 手动在 Zadig 给 18D1:4EE0 装 WinUSB
   # 枚举并装好驱动后【静等 5 秒】立即加载 stage2 保活（解除 4 分钟自动重启）：
   sudo python3 vendor/toolkit_fastboot/host/bootstrap.py \
     --file vendor/toolkit_fastboot/prebuilt/stage2-flash.bin --usb-only
   ```
4. **双采备份 `nflasha10` ＋ FAT12 体检（100% 纯只读）**：
   ```bash
   sudo python3 tools/fetch_partition.py --partition nflasha10 --out nflasha10_backup.bin
   python3 tools/inspect_nflasha10.py nflasha10_backup.bin
   ```
5. **（仅限 `ld.so.preload` 软砖救机）外科 4 KiB 清除补丁 ＋ 写后双遍回读**：
   ```bash
   python3 tools/patch_nflasha10_preload.py nflasha10_backup.bin
   sudo python3 tools/patch_nflasha10_preload.py nflasha10_backup.bin --flash-nflasha10 --confirm-same-camera
   sudo python3 tools/fetch_partition.py --partition nflasha10 --out nflasha10_after_write.bin
   # 确认回读 SHA-256 与离线修复副本 100% 一致后，拔线拆电池等 10 秒重启！
   ```

---

## 四、工具脚本与文档索引

- **脚本工具**：[`tools/preflight_check.py`](tools/preflight_check.py)（起飞自检）· [`tools/fetch_partition.py`](tools/fetch_partition.py)（纯 `pyusb` 双采）· [`tools/inspect_nflasha10.py`](tools/inspect_nflasha10.py)（FAT12 活动目录体检）· [`tools/patch_nflasha10_preload.py`](tools/patch_nflasha10_preload.py)（4 KiB 稀疏外科补丁与受控写回）
- **深度文档**：[`docs/RECOVERY_RUNBOOK.md`](docs/RECOVERY_RUNBOOK.md)（完整救砖手册与灯号速查）· [`docs/HARDWARE_WIRING.md`](docs/HARDWARE_WIRING.md)（网购选型与万用表 4 步裁决）· [`docs/A6400_PITFALLS.md`](docs/A6400_PITFALLS.md)（9 大真机踩坑）· [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md)（BootROM / FAT12 / libsparse 原理解析）· [`docs/CASE_STUDIES.md`](docs/CASE_STUDIES.md)（4 台真机复盘）

## 五、特别致谢

- **上游 MIT 引擎**：[`dino2048/zv-e10-toolkit`](https://github.com/dino2048/zv-e10-toolkit) 与 [`nolan2628/ZVE10-Astra-Public`](https://github.com/nolan2628/ZVE10-Astra-Public)（详见 [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)）。
- **特别致谢 Alex Scapillati**（[`zv-e10-toolkit#6`](https://github.com/dino2048/zv-e10-toolkit/issues/6)）：贡献 **Sony ILCE-6100** 实机救砖笔记——极简 2 线开漏 Pico 方案、Multi 15-pin 焊盘反序与避开 `XPWR_ON`、改换标准 Micro-USB 线与拔插等 2 秒触发 `VBUS` 技巧，以及 `nflasha5`（`WBI1`）块布局排雷经验。
- **特别致谢 子康（Zikang）**：贡献 **Sony α6600（`ILCE-6600`）** 实机救砖全链路验证（`8.25 MB/s`）、定位紫色单排板必接 **`A5-GND` + `7 号`**，并促成 4 KiB 纯 `pyusb` 外科清除 `/ld.so.preload` 补丁工具。
- **特别致谢 阿杰** 与社区测试者：在真机 A6400 上验证 45 秒换线、5 秒静待与 `LD.SO.PRELOA` 8.3 截断等实战铁律。
