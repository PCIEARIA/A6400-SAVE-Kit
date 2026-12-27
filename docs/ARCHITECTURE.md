# CXD90045 BootROM 救磚底層原理解析（Architecture & Internals）

本文件說明 `A6400-SAVE-Kit` 如何在**完全不拆機、不焊主機板 eMMC、不依賴相機 Linux 系統存活**的前提下，於硬體最底層奪回控制權並以最小寫入完成救磚。

---

## 一、全鏈路硬體與啟動時序圖

```mermaid
sequenceDiagram
    participant Host as 主機 (Linux / Windows)
    participant Pico as RP2040 Pico (開漏 v15)
    participant Multi as Multi 15-pin (2 線)
    participant SoC as CXD90045 BootROM / SRAM
    participant eMMC as 相機 eMMC (nflasha10)

    Note over Pico,Multi: 嚴格開漏 GP28 (Pin 34) + GND (Pin 38)<br/>絕不推挽輸出 3.3V，避免傷及 1.8V I/O
    Host->>Pico: inject_payload.py (45s 連續發波 --no-reset)
    Pico->>Multi: UART RX 開漏拉低波形 (stage1.bin)
    Note over SoC: 相機由 OFF 撥 ON 上電
    Multi->>SoC: BootROM 視窗捕獲 stage1 並載入片內 SRAM
    SoC-->>SoC: 紅燈每 2 秒慢閃 1 下 (wait_for_handoff 30s)
    Note over Host,SoC: 數滿 45 秒後拔小板，改插標準 Micro-USB 資料線
    SoC->>Host: DWC3 枚舉 USB 18d1:4ee0 (ZVE10-fastboot)
    Note over Host: 靜等 5 秒 (避開 bulk_endpoints_enable 競態)
    Host->>SoC: bootstrap.py --usb-only (載入 stage2-flash.bin)
    SoC-->>SoC: 送出 Darwin 0x16 保活讀 (解除 4 分鐘自動復位)
    Host->>SoC: fetch_partition.py (fetch:nflasha10 兩遍 12 MiB)
    SoC->>eMMC: 8-bit HS eMMC 讀取 (~8.1-8.25 MB/s)
    eMMC-->>Host: 雙遍 SHA-256 100% 一致 (nflasha10_backup.bin)
    Note over Host: 離線 patch_nflasha10_preload.py<br/>只改 4 B 生成 4,136 B 單塊 libsparse
    Host->>SoC: download + flash:nflasha10 (僅覆寫 0x0000..0x0FFF)
    SoC->>eMMC: 僅寫入首 4 KiB 元資料塊 (8 個扇區)
    Host->>SoC: fetch_partition.py 寫後雙遍回讀驗證
    eMMC-->>Host: SHA-256 與離線修復副本 100% 吻合
    Note over SoC: 拔線、拆電池 5-10 秒清空 SRAM → 重啟復活！
```

---

## 二、為何開漏（Open-Drain）固件是不可妥協的硬體紅線

- CXD90045 的 `BOOT_IN / UART_RX` 屬於低壓邏輯域（相機端弱 1.8 V 上拉），而 RP2040（Raspberry Pi Pico）原生 GPIO 電壓為 **3.3 V**。
- 普通推挽（Push-Pull）UART 會在高電位時直接把 3.3 V 強灌進相機 1.8 V 接腳；開漏固件（`-DOPEN_DRAIN`，`push_pull_build=0`）則只在輸出邏輯 `0` 時將腳位切為輸出拉低到 `GND`，在邏輯 `1` 與待機時將腳位設為高阻輸入（Hi-Z，`mode=0, pull_up=0, pull_down=0`），完全借用相機自身上拉電阻，實現安全電平相容。
- 這也是為何 `Pico 0x0a` 採樣命令在懸空／接相機時**不能單獨用來推斷腳位順序**：3.3 V 輸入門檻無法穩定辨別弱 1.8 V 上拉，只能拿來查線纜通斷。

---

## 三、Sony CXD90045 eMMC 分區安全邊界

Sony α6400 / α6600 / α6100 共享同代 CXD90045 記憶體與 eMMC 佈局，其中與救磚最相關的關鍵分區如下：

| 分區名 | 掛載點 / 用途 | 檔案系統 | 大小 | 救磚操作安全邊界 |
| --- | --- | --- | ---: | --- |
| **`nflasha10`** | `/etc` + `/tmp`（設定、字型 `/tmp/images/*.ltt`、開機掛鉤） | **FAT12** | **12 MiB**（`0x00c00000`，起始 `0x0ac00000`） | **✅ 唯一授權讀寫區**：99% 的軟磚根因都在此，僅修此分區即可 3 秒復活 |
| `nflasha5` | `WBI1`（Warm Boot Image 休眠快速開機快照） | 專有映像 | 60 MiB | **⛔ 嚴禁寫入**：含機身校準與實體區塊號綁定，誤刷極易成硬磚 |
| `nflasha15` | `/usr`（原廠唯讀系統主分割區） | ext2/squashfs | 大型系統區 | **⛔ 嚴禁寫入**：軟磚不涉及 `/usr`，切勿嘗試覆蓋 |
| `nflasha1` / `boot0` / `boot1` | 引導載入器、分區表、原廠加密參數 | Raw | — | **⛔ 絕對禁區**：碰壞會失去 BootROM 以外的整機啟動能力 |

**為什麼嚴禁「借別台相機的 `nflasha10`」整區互刷？**
每台機身的 `nflasha10` 內含有與本機 `Backup` / 韌體狀態 / 機身設定連動的本機檔案與目錄結構；從**同一台相機**雙採讀出、只做最小外科手術、再寫回**同一台相機**，才是零副作用的唯一黃金標準。

---

## 四、Sony Multi 15-pin 兩套編號倒序與綠板／紫板對照

許多教學之所以讓人看花眼，是因為 Sony Multi 15 針存在「整體 15 針編號」與「Sony 專用 10 針編號」兩套說法；對專用 10 針段而言，兩者實為精確倒序（`15-pin N = 16 − 10-pin`）：

| 訊號名稱 | 整體 15 針編號 | Sony 專用 10 針編號 | 救磚用途 / 危險等級 |
| --- | :---: | :---: | --- |
| `XPWR_ON` | 15 | 1 | ⛔ 電源開關腳，嚴禁碰觸 |
| `GND`（控制段地） | 14 | 2 | 🟢 **綠色雙面板常用地**（紫單排版上未必導通！） |
| `VIDEO` | 13 | 3 | 懸空 |
| `LINEOUT_L / SHUTTER` | 12 | 4 | 懸空 |
| `LINEOUT_R / FOCUS` | 11 | 5 | 懸空（部分小板絲印近電源區，勿碰） |
| `AD_JACK_IN / SELECT` | 10 | 6 | 懸空 |
| **`UART_RX / BOOT_IN`** | **9** | **7** | 🔵 **核心訊號腳 → 接 Pico `Pin 34 (GP28_A2)`** |
| `UART_TX / LANC` | 8 | 8 | 懸空 |
| `XRESET_REQ` | 7 | 9 | ⛔ 復位請求腳，不接（本工具組採 `--no-reset`） |
| **`MULTI_DC (+3.3V)`** | **6** | **10** | ⛔ **3.3 V 低阻電源輸出（~50 Ω），嚴禁接 Pico！** |
| `USB A1–A4`（VBUS/D-/D+/ID） | 1–4 | A1–A4 | 懸空（換標準 Micro-USB 線通訊更穩） |
| **`USB A5 (GND)`** | **5** | **A5** | 🟢 **USB 公共地 — 紫色單排板實機唯一可靠接地腳！** |

---

## 五、為什麼 `patch_nflasha10_preload.py` 只需寫入 4 KiB（實際只改 4 個位元組）？

傳統救磚動輒重刷整顆 12 MiB 分區（`3,072` 個 4 KiB 區塊），傳輸量大且寫入面廣。本工具組的 `tools/patch_nflasha10_preload.py` 採用「外科手術級」最小修改策略：

1. **只解除動態連結器入口**：Linux `ld.so` 開機只看 `/etc/ld.so.preload`（即 `nflasha10` 根目錄下的 `ld.so.preload` / `LD.SO.PRELOA`）。只要將它在 FAT12 根目錄中移除，原本掛在裡面的壞 `.so` 立即變成無人引用的惰性普通檔案，不再載入任何行程。
2. **標準 FAT12 最小語意修改（實機 A6600 僅改 4 個位元組）**：
   - 將該檔的長檔名（LFN）目錄項首字節改為 `0xE5`（例如偏移 `0x0d20`: `0x41 → 0xE5`）。
   - 將其 8.3 短檔名目錄項（`LDSO~1.PRE`）首字節改為 `0xE5`（例如偏移 `0x0d40`: `0x4C → 0xE5`）。
   - 在 FAT12 配置表中將其獨佔的 12-bit 簇號由結尾標記 `0xFFF` 歸零為 `0x000`（例如簇 `532` 位於 `0x051e–0x051f`: `FF 5F → 00 50`），保持檔案系統一致無孤立簇。
3. **單塊 Android libsparse 封裝（`4,136 B`）**：
   - 由於 FAT12 配置表（起始於 `0x0200`）與根目錄前段（起始於 `0x0800`）正好全部落在 `nflasha10` 的 **第 0 個 4 KiB 區塊（`0x0000–0x0FFF`）** 內，工具只打包 `28 B` sparse header ＋ `12 B` `CHUNK_RAW` header ＋ `4,096 B` 資料 = **`4,136 B`**。
   - `stage2-flash-20261026` 收到 `flash:nflasha10` 後，**只寫入 eMMC 最前面 8 個 512 B 扇區**，`0x1000` 至 `0x00BFFFFF`（包含原廠繁體字型與所有使用者設定）完全紋絲不動！
