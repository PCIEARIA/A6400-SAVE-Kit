<div align="center">

# A6400-SAVE-Kit

### Sony α6400 / α6600 / α6100（CXD90045）免拆機 BootROM Fastboot 救磚與 `nflasha10` 備份工具組

<p>
  <img src="https://img.shields.io/badge/Target-ILCE--6400%20%2F%206600%20%2F%206100%20(CXD90045)-0ea5e9?style=flat-square" alt="Target" />
  <img src="https://img.shields.io/badge/Hardware-RP2040%20Pico%20%2B%20Multi%2015--pin%20(2--Wire)-10b981?style=flat-square" alt="Hardware" />
  <img src="https://img.shields.io/badge/Verified-A6400%20%26%20A6600%20Unbrick%208.25%20MB%2Fs-f97316?style=flat-square" alt="Verified" />
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-6366f1?style=flat-square" alt="MIT License" /></a>
</p>

<p>
  <b>繁體中文</b> &nbsp;·&nbsp; <a href="README.zh-CN.md">简体中文</a> &nbsp;·&nbsp; <a href="README.en.md">English</a>
</p>

<p>
  <a href="docs/RECOVERY_RUNBOOK.md"><b>🚑 完整救磚作戰手冊</b></a> &nbsp;|&nbsp;
  <a href="docs/HARDWARE_WIRING.md"><b>🔌 2 線接線與防燒指南</b></a> &nbsp;|&nbsp;
  <a href="docs/A6400_PITFALLS.md"><b>🧯 實機 9 大踩坑實錄</b></a> &nbsp;|&nbsp;
  <a href="docs/ARCHITECTURE.md"><b>🧠 底層原理解析</b></a> &nbsp;|&nbsp;
  <a href="docs/CASE_STUDIES.md"><b>📋 4 台真機實戰案例</b></a> &nbsp;|&nbsp;
  <a href="skills/a6400-save-kit/SKILL.md"><b>🤖 AI 救磚 Skill</b></a>
</p>

</div>

> [!TIP]
> **🤖 有用 AI 工具（Claude Code / Antigravity / Cursor / Codex / Hermes）？**
> 直接把 [`skills/a6400-save-kit/SKILL.md`](skills/a6400-save-kit/SKILL.md) 交給你的 AI，讓 AI 逐步核對你的起飛自檢、萬用表阻值、Pico 開漏固件、A6400/A6600 45 秒＋5 秒黃金時序、雙採備份 `nflasha10` 與 4 KiB 外科精準修復。

> [!CAUTION]
> **救磚安全鐵律（操作前必讀）**
> 1. **零專有韌體**：本倉庫**不包含**任何 Sony 專有韌體、字型檔或機身 eMMC 備份。
> 2. **嚴禁跨機刷 `nflasha10`**：每台相機僅能還原**同機親採**的備份，或離線修復從本機雙採讀出的 `nflasha10`。
> 3. **絕不碰 `nflasha5`（`WBI1`）與 `nflasha15`（`/usr`）**：誤寫 `/etc/ld.so.preload`、跨機型 `/dev/mem` 探針或損毀 `/tmp/images/*.ltt` 導致的循環重啟（僅見 `054C:0994` HID）全部都在 12 MiB 的 **`nflasha10`**，只需精準讀寫 `nflasha10` 即可 3 秒復活。
> 4. **先刷開漏固件、先量萬用表，再接相機**：未驗證 `push_pull_build=0` 與避開 `50 Ω` 3.3 V 電源腳前，嚴禁把 Pico 接到相機。

---

## 一、這是什麼？能救什麼樣的磚？

在開發或安裝 Sony α6400 / α6600 / α6100 插件（如 [`A6400-Extra-Menu`](https://github.com/PCIEARIA/A6400-Extra-Menu) 或其他底層實驗）時，萬一寫壞 `/etc/ld.so.preload`、觸發早期復位迴圈、或寫爆 `nflasha10` 損壞字型導致**開機每 2～7.5 秒循環重啟、黑屏無法進系統／PMCA**，**不用拆機、不用飛線焊主機板 eMMC**——只要一塊十幾元的 **Raspberry Pi Pico（RP2040）＋ 一片 Sony Multi 15-pin 公頭小板（只接 2 根線）**，就能從 CXD90045 硬體 BootROM 直接喚起 **USB Fastboot（`18d1:4ee0`）**，以 **`8+ MB/s`** 備份並外科式修復 `nflasha10`。

### 變磚分級快速自測（詳見 [`docs/RECOVERY_RUNBOOK.md`](docs/RECOVERY_RUNBOOK.md)）

| 等級 | 現場症狀 | USB 表現 | 是否適用本工具組 |
| --- | --- | --- | --- |
| **Level 1** | 能亮屏進系統，僅插件異常 | 可進 Mass Storage / MTP | 無需硬體救磚，直接用 SD 卡急停或 PMCA 回滾 |
| **Level 2（最常見軟磚）** | 紅燈閃一下、每 **2～7.5 秒循環重啟**、黑屏、插 SD 卡 `disable_hook` 也無效 | 每隔幾秒短閃 **`054c:0994`**（30–100 ms） | **✅ 本工具組主力戰場！** 只修 `nflasha10` 首 4 KiB（典型僅改 4 位元組）即可復活 |
| **Level 3** | 曾手動刷改 `/usr`（`nflasha15`）或 `WBI1`（`nflasha5`） | 完全無 `054c:0994` | 可拉起 `stage2` 讀取取證，但須具備同機純淨備份，切忌盲刷 |

### 全鏈路救磚流程圖（詳見 [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md)）

```mermaid
flowchart LR
    A["0. 零硬體自檢<br/>preflight_check.py"] --> B["1. Pico 開漏 v15<br/>inspect_pico.py<br/>push_pull_build=0"]
    B --> C["2. 2 線接線＋萬用表<br/>綠板 2+7 / 紫板 A5+7"]
    C --> D["3. 開漏發波 45s<br/>撥 ON → 紅燈 2 秒一閃<br/>數滿 45 秒換 Micro-USB"]
    D --> E["4. 18d1:4ee0 枚舉<br/>靜等 5 秒 → bootstrap.py<br/>載入 stage2 保活"]
    E --> F["5. 雙採 nflasha10<br/>fetch_partition.py<br/>8+ MB/s 雙遍 SHA-256"]
    F --> G["6. 離線體檢／外科補丁<br/>inspect_nflasha10.py<br/>patch_nflasha10_preload.py"]
    G --> H["7. 受控寫回 4 KiB<br/>雙遍回讀一致<br/>拔電池 10s 重啟復活"]
```

---

## 二、支援機型與實機驗證矩陣（詳見 [`docs/CASE_STUDIES.md`](docs/CASE_STUDIES.md)）

| 機型 | Multi 接口位置 | `nflasha10` 偏移 / 大小 | 實機驗證結果 |
| --- | --- | --- | --- |
| **Sony α6400 (`ILCE-6400`)** | 左側蓋中間 | `0x0ac00000` / 12 MiB | **多機全通關**：Orange Pi 3B 雙採 **`8.13 MB/s`**；Windows + Zadig 實機救活 2 秒循環軟磚 |
| **Sony α6600 (`ILCE-6600`)** | 左側蓋**最上方** | `0x0ac00000` / 12 MiB | **實機救磚通關**：紫板 **`A5-GND + 7 號`**，Windows 免 `fastboot.exe` 純 `pyusb` **`8.25 MB/s`**，4 位元組補丁救活 |
| **Sony α6100 (`ILCE-6100`)** | 左側蓋 | `0x0ac00000` / 12 MiB | **社群實機驗證**：2 線開漏 + Micro-USB 換線 + `stage1/stage2` `~7–8 MB/s` |

---

## 三、主機作業系統相容性（實測結果）

| 主機環境 | Fastboot 實測狀態 | 說明 |
| --- | --- | --- |
| **原生 Linux / 樹莓派 / Orange Pi** | **★ 最佳推薦（`0.001 s` 通關）** | 免裝驅動、零干擾，實測 Orange Pi 3B 讀取 `nflasha10` 達 **`8.13 MB/s`（1.48 s/次）** |
| **Windows 10 / 11 ＋ Zadig WinUSB** | **A6400 / A6600 實機救磚通關** | 管理員開 [Zadig](https://zadig.akeo.ie/) 對 `18D1:4EE0` 裝 **WinUSB**；本工具組全程純 `pyusb`（**免裝 `fastboot.exe`**），實測 A6600 達 **`8.25 MB/s`** |
| **macOS 27（Apple Silicon）** | **不建議用於 Fastboot** | 可用來刷 Pico `.uf2`，但原版 `stage1.bin` 在 macOS 27 會於 `Device Descriptor` 後卡死 20 秒超時（`active config=0` / `0xe00002d8`）；Fastboot 請改用 Linux / SBC 或 Windows |

---

## 四、5 分鐘端到端上手（平時備份 & 緊急救磚）

### 第 0 步：起飛前環境與校驗自檢（先不要接相機！）
```bash
# Linux / 樹莓派 / Orange Pi：
sudo apt-get install -y python3-serial python3-usb libusb-1.0-0 fastboot
# Windows PowerShell（免裝 fastboot.exe）：
pip install pyserial pyusb libusb-package

# 零寫入校驗 3 個二進位檔 SHA-256 與本機相依套件
python3 tools/preflight_check.py
```

### 第 1 步：刷入並自檢 Pico 開漏固件（仍不接相機！）
- 按住 RP2040 Pico 正面 **`BOOTSEL`** 插上電腦 → 把 [`firmware/zve10_pico_od_reset.ino.uf2`](firmware/zve10_pico_od_reset.ino.uf2) 拷進 `RPI-RP2` 磁碟。
- 執行開漏自檢：
  ```bash
  python3 vendor/toolkit_fastboot/pico/inspect_pico.py --port /dev/ttyACM0   # Windows 改 COMx
  ```
  必須看到 `"firmware": "zve10_uart_od 15"` 與 **`"push_pull_build": 0`**。

### 第 2 步：極簡 2 線接線 ＋ 萬用表防燒裁決
詳見 [`docs/HARDWARE_WIRING.md`](docs/HARDWARE_WIRING.md)（含網購搜尋關鍵字與 4 步萬用表裁決表）。**綠板與紫板 GND 腳位不同，必讀！**
- **綠色雙面小板（`9..2` 面）**：**`2` 號焊盤（`GND`）** ↔ Pico `Pin 38 (GND)`；**`7` 號焊盤（`BOOT_IN`）** ↔ Pico `Pin 34 (GP28_A2)`
- **紫色單排排針板（正序 `1..10, A1..A5`）**：實測 `2` 號非可用地，請改接板載 **`A5-GND` 排針** ↔ Pico `Pin 38 (GND)`；**`7` 號排針（`BOOT_IN`）** ↔ Pico `Pin 34 (GP28_A2)`
- **⚠️ 嚴禁接錯**：上機前務必**拔掉相機電池**，用萬用表確認所接 GND 腳對 **Multi 插頭金屬外殼** 為 `0 Ω` 長響、`7` 號對 GND 為高阻（`kΩ`～`MΩ` 級），徹底避開 `1 / 5 / 9 / 10` 等電源腳！

| 綠板實物焊接（僅焊 `2` 與 `7`） | Pico H 背面接線（紅 `GND` Pin 38 · 藍 `GP28_A2` Pin 34） |
| :---: | :---: |
| <img src="docs/images/multi-15pin-solder-2-7.jpg" alt="Multi 15-pin 焊盤 2 與 7 實物焊接微距照" width="380"> | <img src="docs/images/pico-h-wiring-gnd-gp28.jpg" alt="Raspberry Pi Pico H 背面 Pin 38 GND 與 Pin 34 GP28_A2 實物接線" width="380"> |

| 紫色單排排針板實物正面（正序 `1–10, A1–A5`） | 紫色單排排針板實物背面（`A1–A5` 走線） |
| :---: | :---: |
| <img src="docs/images/multi-15pin-purple-front.jpg" alt="Sony Multi 15-pin 紫色單排排針板實物正面（1-10 與 A1-A5）" width="380"> | <img src="docs/images/multi-15pin-purple-back.jpg" alt="Sony Multi 15-pin 紫色單排排針板實物背面（A1-A5 走線）" width="380"> |

| 紫色單排排針板接線圖（`A5-GND` + `7 號` · A6600 / A6400 實機驗證） |
| :---: |
| <img src="docs/images/multi-15pin-purple-wiring.png" alt="Sony Multi 15-pin 紫色單排排針板 2 線開漏接線圖（A5-GND 與 7 號接 Pico Pin 38 與 Pin 34）" width="780"> |

### 第 3 步：發波注入 ＋ 45 秒換線 ＋ 5 秒靜待進 `stage2` 保活
1. 相機裝電池、開關保持 **`OFF`**、插緊 Multi 小板；Windows 用戶請**先以管理員打開 Zadig 待命**。
2. 啟動開漏發波：
   ```bash
   sudo python3 -u vendor/toolkit_fastboot/pico/inject_payload.py \
     --port /dev/ttyACM0 \
     --file vendor/toolkit_fastboot/prebuilt/stage1.bin \
     --duration 45 --record-gap 0.002 --no-reset
   ```
3. 看到 `group 1` → **立刻撥相機開關 `ON`**。
4. 看到相機紅燈 **每 2 秒慢閃一次** → **保持小板插著、盯錶數滿 45 秒**（絕不要提前拔！詳見 [`docs/A6400_PITFALLS.md`](docs/A6400_PITFALLS.md)）。
5. 滿 45 秒 → 拔小板 → 換插確定能傳資料的 Micro-USB 線連電腦（若 5 秒無反應，將相機端拔下等 2 秒重插）。
6. **Windows 用戶關鍵步驟（必看）**：
   > [!IMPORTANT]
   > **進入 Fastboot 後務必「手動」打開 [Zadig](https://zadig.akeo.ie/)（以系統管理員身分執行）完成相機連接與 WinUSB 綁定，否則 Windows／Python（`pyusb`）無法枚舉出 `18D1:4EE0`！**
   > 建議在發波前就先手動打開 Zadig 待命：滿 45 秒換線後，在 Zadig 勾選 `Options → List All Devices` → 下拉選單手動選取 **`18D1:4EE0`（`ZVE10-fastboot`）**（**切忌誤選 Pico `2E8A:000A`！**）→ 驅動選 **`WinUSB`** → 點 `Install Driver`（或 `Replace Driver`）。由於 Zadig 屬管理員權限視窗，AI 代理無法代點，必須由你手動操作；一旦裝好即永久生效。
7. 看到 `18d1:4ee0` 並綁好驅動後 **靜等 5 秒**，立刻載入 `stage2` 保活（解除 4 分鐘自動復位）：
   ```bash
   sudo python3 vendor/toolkit_fastboot/host/bootstrap.py \
     --file vendor/toolkit_fastboot/prebuilt/stage2-flash.bin --usb-only
   ```

### 第 4 步：雙採備份 `nflasha10` 與 FAT12 體檢（100% 純唯讀）
```bash
# 1. 兩次完整讀取 12 MiB nflasha10 並自動比對 SHA-256 100% 一致
sudo python3 tools/fetch_partition.py --partition nflasha10 --out nflasha10_backup.bin

# 2. 唯讀 FAT12 體檢（檢查原廠字型與活動 /ld.so.preload 掛鉤狀態）
python3 tools/inspect_nflasha10.py nflasha10_backup.bin
```
若只是平時防身備份，至此即可拔線、拔相機電池 5 秒裝回開機（全程零寫入 eMMC）。

### 第 5 步（僅限 `ld.so.preload` 軟磚救機）：4 KiB 外科精準清除 ＋ 寫後回讀
```bash
# 1. 純離線生成只改動活動 /ld.so.preload（典型僅 4 位元組、稀疏補丁 4,136 B）之修復檔與補丁
python3 tools/patch_nflasha10_preload.py nflasha10_backup.bin

# 2. 人工核對印出的 4 位元組差異與 SHA-256 無誤後，純 pyusb 僅寫入 nflasha10 首 4 KiB（免 fastboot.exe）
sudo python3 tools/patch_nflasha10_preload.py nflasha10_backup.bin \
  --flash-nflasha10 --confirm-same-camera

# 3. 寫後立即獨立整分區雙遍回讀，確認 SHA-256 == 離線修復副本再拔電池 10 秒重啟！
sudo python3 tools/fetch_partition.py --partition nflasha10 --out nflasha10_after_write.bin
```

---

## 五、專案工具腳本與目錄總覽

| 路徑 | 讀寫屬性 | 需要 `fastboot.exe`？ | 用途說明 |
| --- | :---: | :---: | --- |
| [`tools/preflight_check.py`](tools/preflight_check.py) | 🟢 純唯讀 | 否 | 起飛前自檢 Python / `pyusb` / `libusb` 與 3 份核心二進位 SHA-256（加 `--usb` 可掃描 USB 狀態） |
| [`tools/fetch_partition.py`](tools/fetch_partition.py) | 🟢 純唯讀 | 否（純 `pyusb`） | 雙遍讀取 `nflasha10`（或任意分區）並強制驗證兩遍 SHA-256 100% 一致 |
| [`tools/inspect_nflasha10.py`](tools/inspect_nflasha10.py) | 🟢 純唯讀 | 否 | 解析 FAT12 BPB 與根目錄，精確區分「活動 `/ld.so.preload`」與「磁碟殘留備份字串」及原廠字型 |
| [`tools/patch_nflasha10_preload.py`](tools/patch_nflasha10_preload.py) | 🟡 預設離線<br>🔴 加旗標僅寫 `nflasha10` | 否（純 `pyusb`） | 離線只刪活動 `/ld.so.preload`（典型僅改 4 B），生成 `4,136 B` 單塊 libsparse 並支援受控寫回 |
| [`firmware/zve10_pico_od_reset.ino.uf2`](firmware/zve10_pico_od_reset.ino.uf2) | 韌體 | — | 預編譯並經實機自檢的 RP2040 開漏版固件（`zve10_uart_od 15`，`push_pull_build=0`） |
| [`vendor/toolkit_fastboot/`](vendor/toolkit_fastboot/) | 上游 MIT 引擎 | 僅 `restore_rescue.py` 需要 | 完整打包自 `zv-e10-toolkit`：`stage1.bin`、`stage2-flash.bin`、`inspect_pico.py`、`inject_payload.py`、`bootstrap.py` |
| [`docs/`](docs/) | 文件庫 | — | `RECOVERY_RUNBOOK.md`、`HARDWARE_WIRING.md`、`A6400_PITFALLS.md`、`ARCHITECTURE.md`、`CASE_STUDIES.md` |
| [`skills/a6400-save-kit/SKILL.md`](skills/a6400-save-kit/SKILL.md) | AI Skill | — | 跨平台 AI 救磚指導規範（內建全套硬體門禁與操作流程） |

---

## 六、高頻常見問題（FAQ）

1. **我已經在 SD 卡根目錄放了 `disable_hook` / `disable.txt`，甚至拔掉 SD 卡，為什麼還是每 7 秒循環重啟？**
   因為當壞掉的 `/etc/ld.so.preload` 在 Linux 極早期啟動即觸發崩潰／硬體復位時，`/mnt`（SD 卡掛載點）根本還沒掛載完成，掛鉤讀不到 SD 卡急停檔。此時唯一正解是用本工具組從 BootROM 進 Fastboot 刪除活動 `/ld.so.preload`。
2. **紅燈發波好幾輪一直只在開機閃一下，始終不出現「每 2 秒慢閃」怎麼辦？**
   九成是**小板 GND 腳位接錯**或**插頭未插到底**！特別是淘寶**紫色單排 15-pin 測試板**，`Pad 2` 不是有效共地，請斷電改接 **`A5-GND` + `7 號`** 並用萬用表確認對 Multi 金屬殼 `0 Ω`。
3. **可以借別人的 `nflasha10` 備份直接刷到我這台相機嗎？**
   **絕對不行！** 只允許還原同一台相機親採的備份，或離線修復本機雙採讀出的 `nflasha10`；更絕對不要動 `nflasha5`（WBI1）或 `nflasha15`（`/usr`）。
4. **我在 Windows 電腦上沒有安裝 `fastboot.exe` 可以救磚嗎？**
   **完全可以！** 只要用 Zadig 替 `18D1:4EE0` 裝好 **WinUSB**，`bootstrap.py --usb-only`、`fetch_partition.py` 與 `patch_nflasha10_preload.py` 全程皆走純 `pyusb`，已在真實 A6600 上全程免 `fastboot.exe` 救活驗證。
5. **刪掉 `ld.so.preload` 後，`inspect_nflasha10.py` 裡面的 `Raw preload string anywhere on disk` 還是 `True`，有問題嗎？**
   沒問題。只要 **`Active /ld.so.preload FAT entry (BOOT HOOK ACTIVE)` 為 `False`**，就代表開機連結器不再載入任何掛鉤；`Raw` 為 `True` 只是因為盤上原本的備份檔名（例如 `ld.so.preload.pre-v3c-backup`）或舊日誌文字還留著，屬於完全無害的惰性資料。

---

## 七、致謝與授權

- 本專案底層 BootROM Fastboot 引擎（`vendor/toolkit_fastboot/`）源自 [`dino2048/zv-e10-toolkit`](https://github.com/dino2048/zv-e10-toolkit)（MIT）並參考 [`nolan2628/ZVE10-Astra-Public`](https://github.com/nolan2628/ZVE10-Astra-Public)（MIT），詳見 [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)。
- **特別致謝 Alex Scapillati**（[`zv-e10-toolkit#6`](https://github.com/dino2048/zv-e10-toolkit/issues/6)）：感謝他無私分享 **Sony ILCE-6100** 實機救磚工作台筆記與實拍——極簡 2 線開漏 Pico 方案、Multi 15-pin 焊盤反序與避開 `XPWR_ON`、`A1–A5` 換標準 Micro-USB 線建議、拔插等 2 秒觸發 `VBUS` 技巧，以及 `nflasha5`（`WBI1`）與 `/usr/sdmnt` 磁區對齊經驗。
- **特別致謝 子康（Zikang）**：實機驗證 **Sony α6600（`ILCE-6600`）** 完整救磚鏈路（`8.25 MB/s`）、踩雷定位紫色單排 15-pin 板必接 **`A5-GND` + `7 號`**，並促成純 `pyusb` 4 KiB 單塊外科清除 `/ld.so.preload` 補丁工具。
- **特別致謝 阿杰** 與社群測試前輩：於真機 A6400 救磚過程中驗證出 45 秒 VBUS 繞過、5 秒 Bulk 靜待與 FAT12 8.3 `ld.so.preloa` 等關鍵實戰細節。
- 本專案以 **MIT License** 開源（見 [`LICENSE`](LICENSE)）。
