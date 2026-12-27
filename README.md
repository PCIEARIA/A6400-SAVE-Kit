<div align="center">

# A6400-SAVE-Kit

### Sony α6400 / α6600 / α6100（CXD90045）免拆機 BootROM Fastboot 救磚與 `nflasha10` 備份工具組

<p>
  <img src="https://img.shields.io/static/v1?label=Target&message=ILCE-6400%20%C2%B7%206600%20%C2%B7%206100%20(CXD90045)&color=0ea5e9&style=flat-square" alt="Target" />
  <img src="https://img.shields.io/badge/Hardware-RP2040%20Pico%20%2B%20Multi%2015--pin%20(2--Wire)-10b981?style=flat-square" alt="Hardware" />
  <img src="https://img.shields.io/badge/Verified-A6400%20%26%20A6600%20Unbrick%208.25%20MB%2Fs-f97316?style=flat-square" alt="Verified" />
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-6366f1?style=flat-square" alt="MIT License" /></a>
</p>

<p>
  <b>繁體中文</b> &nbsp;·&nbsp; <a href="README.zh-CN.md">简体中文</a> &nbsp;·&nbsp; <a href="README.en.md">English</a>
</p>

<p>
  <a href="docs/HARDWARE_WIRING.md"><b>🔌 2 線接線與萬用表防燒指南</b></a> &nbsp;|&nbsp;
  <a href="docs/A6400_PITFALLS.md"><b>🧯 A6400 實機踩坑實錄</b></a> &nbsp;|&nbsp;
  <a href="skills/a6400-save-kit/SKILL.md"><b>🤖 AI Agent 救磚 Skill</b></a> &nbsp;|&nbsp;
  <a href="THIRD_PARTY_NOTICES.md"><b>🙏 上游致謝</b></a>
</p>

</div>

> [!TIP]
> **🤖 有用 AI 工具（Claude Code / Antigravity / Cursor / Codex / Hermes）？**
> 直接把 [`skills/a6400-save-kit/SKILL.md`](skills/a6400-save-kit/SKILL.md) 交給你的 AI，讓 AI 逐步核對你的萬用表阻值、驗證 Pico 開漏固件、執行 45 秒＋5 秒 A6400 黃金時序進 Fastboot 並雙採備份 `nflasha10`。

> [!CAUTION]
> **救磚安全鐵律（操作前必讀）**
> 1. **零專有韌體**：本倉庫**不包含**任何 Sony 專有韌體、字型檔或機身 eMMC 備份。
> 2. **嚴禁跨機刷 `nflasha10`**：每台相機僅能還原**同機親採**的備份，或離線修復從本機雙採讀出的 `nflasha10`。
> 3. **絕不碰 `nflasha5`（`WBI1`）與 `nflasha15`（`/usr`）**：誤寫 `/etc/ld.so.preload` 或損毀 `/tmp/images/*.ltt` 導致的循環重啟（僅見 `054C:0994` HID）全部都在 12 MiB 的 **`nflasha10`**，只需讀取／修復 `nflasha10` 即可 3 秒復活。
> 4. **先刷開漏固件、先量萬用表，再接相機**：未驗證 `push_pull_build=0` 與避開 `50 Ω` 3.3V 電源腳前，嚴禁把 Pico 接到相機。

---

## 它解決什麼問題？

在折騰 Sony α6400 / α6100（如 [`A6400-Extra-Menu`](https://github.com/PCIEARIA/A6400-Extra-Menu) 或其他開發實驗）時，萬一誤改 `/etc/ld.so.preload` 或寫爆 `nflasha10` 損壞字型導致**開機每幾秒循環重啟、無法進入 PMCA / 系統**（Level-2 軟磚），不用拆機、不用飛線焊 eMMC，只要一塊 **十幾塊的 Raspberry Pi Pico（RP2040）＋ 一片 Sony Multi 15-pin 公頭小板（僅焊 2 根線）**，就能從硬體 BootROM 直接喚起 **Fastboot（`18d1:4ee0`）**，以 **`8+ MB/s`** 備份／修復 12 MiB 的 `nflasha10` 滿血復活。

本專案整合並驗證了 **Sony A6400 專屬實戰細節**：
- 實機驗證的 **極簡 2 線開漏接法**（不碰 `GP27`、`3V3`、`5V`）與**斷電萬用表防燒裁決表**
- 編譯好並經實機自檢的 **開漏版 Pico 固件**（`firmware/zve10_pico_od_reset.ino.uf2`，`zve10_uart_od 15`）
- 實機驗證的 **A6400 45 秒換線 ＋ 5 秒靜待黃金時序**
- 跨平台純唯讀 **雙採 SHA-256 備份工具**（`tools/fetch_partition.py`，純 `pyusb`，解決舊版 `fastboot` 無 `fetch` 或 Windows 無 `fastboot.exe` 問題）、**FAT12 活動目錄體檢工具**（`tools/inspect_nflasha10.py`）與 **4 KiB 單塊外科清除 `/ld.so.preload` 補丁工具**（`tools/patch_nflasha10_preload.py`，已在真實 A6600 救磚中驗證 100% 比特復現）

---

## 主機作業系統相容性（實測結果）

| 主機環境 | A6400 Fastboot 實測狀態 | 說明 |
| --- | --- | --- |
| **原生 Linux / 樹莓派 / Orange Pi** | **★ 最佳推薦（實測 0.001 s 通關）** | 免裝驅動、零干擾，實測 Orange Pi 3B 讀取 `nflasha10` 達 **`8.13 MB/s`（1.48 s/次）** |
| **Windows 10 / 11 ＋ Zadig WinUSB** | **A6400 / A6600 實機救磚通關** | 需用 [Zadig](https://zadig.akeo.ie/) 對 `18D1:4EE0` 安裝 **WinUSB** 驅動；本工具組全程純 `pyusb`（**免裝 `fastboot.exe`**），實測 A6600 達 **`8.25 MB/s`** |
| **macOS 27（Apple Silicon）** | **不建議用於 Fastboot** | 可用來刷 Pico `.uf2`，但原版 `stage1.bin` 在 macOS 27 會於 `Device Descriptor` 後卡死 20 秒超時（`active config=0` / `0xe00002d8`）；建議 Fastboot 階段改用 Linux / SBC 或 Windows |

---

## 5 分鐘快速上手（備份你的純淨原廠 `nflasha10`）

### 第 1 步：準備材料與刷入 Pico 開漏固件（先不要接相機！）
- 材料：**Raspberry Pi Pico / Pico H（RP2040）** ×1、**Sony Multi 15-pin 公頭焊接板** ×1、OK 線 2 條、萬用表、確定能傳資料的 Micro-USB 線。
- 按住 Pico 正面 **`BOOTSEL`** 鍵插上電腦 → 將 [`firmware/zve10_pico_od_reset.ino.uf2`](firmware/zve10_pico_od_reset.ino.uf2) 拷進 `RPI-RP2` 磁碟。
- 執行自檢確認開漏模式正常：
  ```bash
  python3 vendor/toolkit_fastboot/pico/inspect_pico.py --port /dev/ttyACM0   # Windows 改 COM3
  ```
  必須看到 `"firmware": "zve10_uart_od 15"` 與 **`"push_pull_build": 0`**。

### 第 2 步：極簡 2 線焊接 ＋ 萬用表防燒裁決
詳見 [`docs/HARDWARE_WIRING.md`](docs/HARDWARE_WIRING.md)。依小板類型接線（**紫板與綠板 GND 腳位不同，必讀！**）：
- **綠色雙面小板（`9..2` 面）**：小板 **`2` 號焊盤（`GND`）** ↔ Pico `Pin 38 (GND)`；**`7` 號焊盤（`BOOT_IN`）** ↔ Pico `Pin 34 (GP28_A2)`
- **紫色單排排針板（正序 `1..10, A1..A5`）**：實測 `2` 號非可用地，請改接板載 **`A5-GND` 排針** ↔ Pico `Pin 38 (GND)`；**`7` 號排針（`BOOT_IN`）** ↔ Pico `Pin 34 (GP28_A2)`
- **⚠️ 嚴禁接錯**：上機前務必**拔掉相機電池**，用萬用表確認所接 GND 腳對 **Multi 插頭金屬外殼** 為 `0 Ω` 長響、`7` 號對 GND 為高阻（`kΩ`～`MΩ` 級），徹底避開 `1 / 5 / 9 / 10` 等電源腳！

| Multi 15-pin 實物焊接（僅焊 `2` 與 `7`） | Pico H 背面接線（紅 `GND` Pin 38 · 藍 `GP28_A2` Pin 34） |
| :---: | :---: |
| <img src="docs/images/multi-15pin-solder-2-7.jpg" alt="Multi 15-pin 焊盤 2 與 7 實物焊接微距照" width="380"> | <img src="docs/images/pico-h-wiring-gnd-gp28.jpg" alt="Raspberry Pi Pico H 背面 Pin 38 GND 與 Pin 34 GP28_A2 實物接線" width="380"> |

### 第 3 步：發波注入 ＋ 45 秒換線 ＋ 5 秒靜待
1. 在 Linux（如樹莓派 / Orange Pi）裝一次依賴：
   ```bash
   sudo apt-get install -y fastboot python3-serial python3-usb libusb-1.0-0
   ```
2. 相機裝電池、電源開關保持 **`OFF`**、插上 Multi 15-pin 小板、Pico 插上電腦，啟動發波：
   ```bash
   sudo python3 -u vendor/toolkit_fastboot/pico/inject_payload.py \
     --port /dev/ttyACM0 \
     --file vendor/toolkit_fastboot/prebuilt/stage1.bin \
     --duration 45 --record-gap 0.002 --no-reset
   ```
3. 看到 `group 1` → **立刻撥相機開關 `ON`**。
4. 看到相機紅燈 **每 2 秒閃一下** → **保持小板插著、盯著時鐘數滿 45 秒**（絕不要提前拔！詳見 [`docs/A6400_PITFALLS.md`](docs/A6400_PITFALLS.md)）。
5. 滿 45 秒 → 拔掉小板 → 換插確定能傳資料的 Micro-USB 線連電腦（必要時相機端拔下等 2 秒重插）。
6. 看到 `ZVE10-fastboot` 後 **靜等 5 秒**，驗證回應：
   ```bash
   sudo fastboot devices
   sudo fastboot getvar version     # 應回傳 version: 0.4
   ```

### 第 4 步：載入 `stage2` 保活 ＋ 雙採備份 `nflasha10`（100% 純唯讀）
```bash
# 1. 載入 stage2（啟用 Darwin 0x16 保活，解除 4 分鐘自動重啟）
sudo python3 vendor/toolkit_fastboot/host/bootstrap.py \
  --file vendor/toolkit_fastboot/prebuilt/stage2-flash.bin --usb-only

# 2. 兩次完整讀取 12 MiB nflasha10 並自動比對 SHA-256 100% 一致
sudo python3 tools/fetch_partition.py --partition nflasha10 --out nflasha10_stock.bin

# 3. 唯讀 FAT12 體檢（檢查原廠字型與活動 /ld.so.preload 狀態）
python3 tools/inspect_nflasha10.py nflasha10_stock.bin
```
完成後直接拔線、拔相機電池 5 秒即可正常開機（全程零寫入 eMMC）。

### 第 5 步（僅限 `ld.so.preload` 循環重啟救磚）：4 KiB 外科精準清除
```bash
# 1. 離線生成只改動活動 /ld.so.preload（典型僅 4 位元組、稀疏檔 4,136 B）之補丁並複驗
python3 tools/patch_nflasha10_preload.py nflasha10_stock.bin

# 2. 人工核對位元組差異無誤後，純 pyusb 僅寫入 nflasha10 首 4 KiB 補丁（免 fastboot.exe）
sudo python3 tools/patch_nflasha10_preload.py nflasha10_stock.bin --flash-nflasha10 --confirm-same-camera

# 3. 立即整分區雙遍回讀，確認 SHA-256 與離線修復副本 100% 一致再拔電池重啟
sudo python3 tools/fetch_partition.py --partition nflasha10 --out nflasha10_after_write.bin
```

---

## 致謝與授權

- 本專案底層 BootROM Fastboot 引擎（`vendor/toolkit_fastboot/`）源自 [`dino2048/zv-e10-toolkit`](https://github.com/dino2048/zv-e10-toolkit)（MIT）並參考 [`nolan2628/ZVE10-Astra-Public`](https://github.com/nolan2628/ZVE10-Astra-Public)（MIT），詳見 [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)。
- **特別致謝 Alex Scapillati**（[`zv-e10-toolkit#6`](https://github.com/dino2048/zv-e10-toolkit/issues/6)）：感謝他無私分享其 **Sony ILCE-6100** 實機救磚的完整工作台筆記與接線實拍——包含 **極簡 2 線開漏 Raspberry Pi Pico（`GP28` Pin 34 + `GND` Pin 38）** 方案、Multi 15-pin 轉接板 `1–10` 焊盤反序（`2 = GND`、`7 = BOOT_IN`、避開 `1 = XPWR_ON`）、`A1–A5` 凹槽接觸不良因而改用 Micro-USB 換線的關鍵建議、相機端拔插 Micro-USB 等 2 秒觸發 `VBUS` 枚舉技巧、`stage1.bin` / `stage2-flash.bin` 開箱直通驗證，以及 `nflasha5`（`WBI1`）與 `/usr/sdmnt` 磁區對齊的寶貴經驗，直接奠定了本工具組的 2 線硬體設計。
- **特別致謝 子康（Zikang）**：實機驗證 **Sony α6600（`ILCE-6600`）** 完整救磚鏈路（`8.25 MB/s`）、踩雷定位市售紫色單排 15-pin 板需改接 **`A5-GND` + `7 號`**（而非 `Pad 2`）並促成純 `pyusb` 4 KiB 單塊外科清除 `/ld.so.preload` 補丁工具。
- 感謝社群前輩於真機 A6400 救磚過程中驗證出 45 秒 VBUS 繞過、5 秒 Bulk 靜待與 FAT12 8.3 `ld.so.preloa` 等關鍵細節。
- 本專案以 **MIT License** 開源（見 [`LICENSE`](LICENSE)）。
