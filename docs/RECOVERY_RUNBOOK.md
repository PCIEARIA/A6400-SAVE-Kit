# Sony α6400 / α6600 / α6100 完整救磚作戰手冊（Recovery Runbook）

> **用途**：當相機發生循環重啟、黑屏無法進系統或需要預先備份同機純淨 `nflasha10` 時，照本手冊的「先分級 → 起飛自檢 → 進 Fastboot → 雙採備份 → 離線體檢／修復 → 雙遍回讀收尾」六階段順序執行，全程每步都有明確門禁。

---

## 一、變磚分級自測（先確認你的相機能不能靠本工具組救活）

| 等級 | 典型現場症狀 | USB 枚舉表現 | 根因所在分區 | 本工具組處理方式 |
| --- | --- | --- | --- | --- |
| **Level 1（可急停）** | 能亮屏進系統但插件異常或選單卡死 | 仍可切 Mass Storage / MTP | `/tmp_bt` 或模組腳本 | 直接插 SD 卡急停檔或用 PMCA 腳本回滾，**無需拆動硬體** |
| **Level 2（`nflasha10` 軟磚 — 最常見）** | 開機紅燈閃一下、約 **2～7.5 秒循環重啟**、螢幕黑屏或一閃即滅、無法進任何選單／PMCA | 主機每隔幾秒僅短閃 **`054c:0994`**（HID/Charger，約 30–100 ms） | **12 MiB `nflasha10`（FAT12）**：壞 `/etc/ld.so.preload`、踩雷開機探針、或誤損 `/tmp/images/*.ltt` 字型 | **本工具組主力戰場**：BootROM 喚起 Fastboot，只讀寫 **`nflasha10`**，3 秒滿血復活，**絕不碰 `nflasha5`/`nflasha15`** |
| **Level 3（系統分區損毀）** | 曾手動改寫 `/usr`（`nflasha15`）或 `WBI1`（`nflasha5`）後黑屏不啟動 | 完全不出現 `054c:0994` 或無法進 Linux | `nflasha5` / `nflasha15` 等唯讀系統分區 | BootROM 仍可拉起 `stage2` 讀取分區，但需嚴格核對同機備份與 ext2/WBI 磁區對齊，切忌盲刷 |

---

## 二、支援機型與實機驗證矩陣

| 機型 | SoC / 介面 | 機身 Multi 接口位置 | `nflasha10` 起始偏移與大小 | 實機驗證狀態與實測讀速 |
| --- | --- | --- | --- | --- |
| **Sony α6400 (`ILCE-6400`)** | CXD90045 / Multi 15-pin | 左側蓋中間（下方為 HDMI） | `0x0ac00000` · `12,582,912 B`（12 MiB） | **多機全鏈路通關**（Linux Orange Pi 3B **`8.13 MB/s`**；Windows + Zadig 救活 `gen5in.so` 軟磚） |
| **Sony α6600 (`ILCE-6600`)** | CXD90045 / Multi 15-pin | 左側蓋**最上方**（下方為 HDMI） | `0x0ac00000` · `12,582,912 B`（12 MiB） | **實機救磚通關**（Windows 免 `fastboot.exe` 純 `pyusb` **`8.25 MB/s`**；紫板 **`A5-GND + 7 號`**） |
| **Sony α6100 (`ILCE-6100`)** | CXD90045 / Multi 15-pin | 左側蓋（與 A6400 同佈局） | `0x0ac00000` · `12,582,912 B`（12 MiB） | **社群實機驗證通關**（Alex Scapillati 工作台紀錄，2 線開漏 + `~7–8 MB/s`） |

---

## 三、LED 燈號與 USB `VID:PID` 現場判據速查表

| 觀察到的燈號 / USB 狀態 | 精確含義 | 下一步動作 |
| --- | --- | --- |
| `2e8a:000a`（`/dev/ttyACM0` / `COMx`） | Raspberry Pi Pico 運作中 | 先執行 `inspect_pico.py` 確認 `push_pull_build: 0` |
| `054c:0994` 每 2～7.5 秒短閃 | 相機未接住 `stage1`，仍落在原系統重啟迴圈 | 斷電核對小板 GND（紫板必用 **`A5-GND`**，綠板用 **`2 號`**）與插頭是否插到底 |
| 相機紅燈 **每 2 秒規律慢閃 1 下** | **`stage1.bin` 已在 SRAM 存活！** | **立刻看錶，保持小板插著數滿 45 秒！絕不要提前拔線！** |
| 相機紅燈 **1 長閃 + 4/5/6 短閃循環** | `stage1` USB 初始化錯誤 | 停止操作並記錄閃碼，切勿強寫 |
| `18d1:4ee0`（`ZVE10-fastboot`）出現 | Fastboot 就緒（但約 4 分鐘會自動復位） | **靜等 5 秒**避開 Bulk 競態，立刻載入 `stage2-flash.bin` 開啟長會話保活 |
| `Pipe error` / `AdbWriteEndpointSync failed` | 過早發送指令或 Windows 驅動未綁對 | 等滿 5 秒重試；Windows 確認 Zadig 已把 `18D1:4EE0` 設為 **WinUSB** |
| macOS 報 `active config=0` / `0xe00002d8` | macOS 27 `AppleT8142USBXHCI` 20 秒 EP0 超時 | 換用 **Linux / 樹莓派 / Orange Pi** 或 **Windows 10/11** 跑 Fastboot |

---

## 四、標準救磚六階段操作流程（Linux / Windows 雙路線）

### 階段 0：起飛前零硬體自檢（絕不接相機）
```bash
# Linux / 樹莓派 / Orange Pi 安裝一次依賴
sudo apt-get update && sudo apt-get install -y python3-serial python3-usb libusb-1.0-0 fastboot

# Windows PowerShell 安裝一次依賴（無需 fastboot.exe！）
pip install pyserial pyusb libusb-package

# 零寫入起飛自檢（自動核對 3 個二進位檔 SHA-256 與相依套件）
python3 tools/preflight_check.py
```
必須看到 **`PREFLIGHT_OK`** 再往下走。

### 階段 1：刷寫並自檢 Pico 開漏固件（仍不接相機）
1. 按住 RP2040 Pico 的 **`BOOTSEL`** 插上電腦，將 [`firmware/zve10_pico_od_reset.ino.uf2`](../firmware/zve10_pico_od_reset.ino.uf2) 拖進 `RPI-RP2` 磁碟。
2. 執行自檢：
   ```bash
   python3 vendor/toolkit_fastboot/pico/inspect_pico.py --port /dev/ttyACM0   # Windows 改 COMx
   ```
   **強制門禁**：必須全部吻合 `"firmware": "zve10_uart_od 15"`、`"push_pull_build": 0`、`"mode": 0`、`"pull_up": 0`、`"pull_down": 0`。
3. 若走 **Windows 路線**：請在此刻**先以系統管理員開啟 [Zadig](https://zadig.akeo.ie/) 待命**，避免進入 `stage1` 後手忙腳亂浪費 4 分鐘窗口。

### 階段 2：2 線接線與萬用表防燒裁決（相機拔電池）
詳見 [`HARDWARE_WIRING.md`](HARDWARE_WIRING.md)：
- **綠色雙面板**：`2 號` ↔ Pico Pin 38 (`GND`)，`7 號` ↔ Pico Pin 34 (`GP28_A2`)。
- **紫色單排排針板**：**`A5-GND`** ↔ Pico Pin 38 (`GND`)，`7 號` ↔ Pico Pin 34 (`GP28_A2`)（`2 號` 不可用！）。
- 萬用表確認所接 GND 對 Multi 金屬殼為 `0 Ω`、拔電池插機時 `7 號` 對 GND 為高阻（非 `0 Ω`、非 `~50 Ω`）。

### 階段 3：發波注入 → 45 秒換線 → 5 秒靜待進 `stage2` 保活
1. 相機裝電池、開關保持 **`OFF`**、插緊 Multi 小板；另一條**確認能傳資料的 Micro-USB 線**一端先插電腦。
2. 啟動發波：
   ```bash
   # Linux（Windows 把 /dev/ttyACM0 換成 COMx，免 sudo）
   sudo python3 -u vendor/toolkit_fastboot/pico/inject_payload.py \
     --port /dev/ttyACM0 \
     --file vendor/toolkit_fastboot/prebuilt/stage1.bin \
     --duration 45 --record-gap 0.002 --no-reset
   ```
3. 終端印出 `group 1` → **立刻撥相機開關 `ON`**。
4. 看到相機紅燈 **每 2 秒慢閃一次** → **保持小板插著、盯時鐘數滿 45 秒**。
5. 滿 45 秒 → 拔掉小板 → 插上 Micro-USB 資料線（若 5 秒內無枚舉，把**相機端** Micro-USB 拔下等 2 秒再插回一次）。
6. **Windows 必須「手動打開 Zadig」建立 Fastboot 連接（否則無法枚舉！）**：
   > [!IMPORTANT]
   > 在 Windows 上，相機剛進入 Fastboot 換插 Micro-USB 後，若沒透過 Zadig 綁定驅動，命令列與 `pyusb` **會完全掃不到 `18D1:4EE0`**！請**務必手動以系統管理員打開 Zadig**（AI 無法操作管理員權限視窗）→ 點 `Options → List All Devices` → 下拉框選取 **`18D1:4EE0`（`ZVE10-fastboot`）**（**嚴禁誤選 Pico `2E8A:000A`！**）→ 目標驅動選 **`WinUSB`** → 點 `Install Driver` / `Replace Driver`。一旦出現 `Driver Installation: SUCCESS` 即永久保留，之後 `pyusb` 立刻就能枚舉到相機。
7. 看到 `18d1:4ee0` 枚舉後 **靜等 5 秒**，立刻載入 `stage2` 開啟長會話保活（解除 4 分鐘自動重啟）：
   ```bash
   sudo python3 vendor/toolkit_fastboot/host/bootstrap.py \
     --file vendor/toolkit_fastboot/prebuilt/stage2-flash.bin --usb-only
   ```
   預期輸出包含 `stage2-flash-20261026`，從此刻起連線穩定不重啟，可從容讀寫。

### 階段 4：雙採備份本機 `nflasha10` 與離線體檢（100% 純唯讀）
```bash
# 兩次完整讀取 12 MiB 並自動核對兩遍 SHA-256 100% 一致
sudo python3 tools/fetch_partition.py --partition nflasha10 --out nflasha10_backup.bin

# 唯讀 FAT12 體檢
python3 tools/inspect_nflasha10.py nflasha10_backup.bin
```
確認輸出 **`DOUBLE_READ_MATCH_OK`**，並妥善保存 `nflasha10_backup.bin` 與 `.sha256`！
- **若你的目的只是做平時防身備份**：到此即可直接拔線、拔相機電池 5 秒裝回開機，全程 0 位元組寫入。

### 階段 5：依體檢結果選擇對應修復路線

#### 情境 A：活動 `/ld.so.preload` 導致循環重啟（最常見）
`inspect_nflasha10.py` 顯示 `Active /ld.so.preload FAT entry (BOOT HOOK ACTIVE) : True` 且原廠繁體字型 `MYingHeiC` 仍為 `True`：
```bash
# 1. 先純離線生成 4 KiB 單塊稀疏補丁（0 USB/eMMC 寫入）
python3 tools/patch_nflasha10_preload.py nflasha10_backup.bin

# 2. 複檢離線修復後的完整鏡像，確認活動 preload 已變為 False
python3 tools/inspect_nflasha10.py nflasha10_backup_remove_preload.bin

# 3. 人工核對印出的「僅改動 4 個位元組」明細與雜湊無誤後，執行受控單塊寫入（純 pyusb，免 fastboot.exe）
sudo python3 tools/patch_nflasha10_preload.py nflasha10_backup.bin \
  --flash-nflasha10 --confirm-same-camera
```
此步驟只會寫入 `nflasha10` 最開頭的 4 KiB 元資料塊（典型僅改 4 個位元組，稀疏包 `4,136 B`），其餘 `.so`、腳本與備份留在盤上會成為完全惰性檔案，開機不再載入。

#### 情境 B：`nflasha10` 寫爆導致原廠字型 `MYingHeiC` 損毀／遺失
- **有同機純淨備份時**：使用官方 `vendor/toolkit_fastboot/host/restore_rescue.py` 將**同機親採**的純淨 `nflasha10`（12 MiB）切分 sparse 還原回 `nflasha10`。
- **無純淨備份時**：嚴禁拿別台機身的 `nflasha10` 整區硬刷；應從同型號同韌體版本合法取得原廠字型檔，僅在本機 `nflasha10_backup.bin` 副本上以標準 FAT 工具離線修復字型檔案並驗過 `fsck.vfat` 後再回寫 `nflasha10`。

### 階段 6：寫後雙遍回讀驗收與斷電重啟（不可省略！）
寫完**不要急著拔電池**，趁 `stage2` 還在運行立即做獨立整分區回讀：
```bash
sudo python3 tools/fetch_partition.py --partition nflasha10 --out nflasha10_after_write.bin
```
1. 確認 **`DOUBLE_READ_MATCH_OK`**。
2. 核對 **`nflasha10_after_write.bin` 的 SHA-256 與 `nflasha10_backup_remove_preload.bin`（或目標修復檔）64 碼 100% 相同**。
3. 確認無誤後：拔掉 Micro-USB（與 Pico）→ **取出相機電池等待 5–10 秒清空 SRAM 中的 stage1/stage2** → 裝回電池 → 撥開關 `ON`，驗證相機徹底脫離重啟迴圈並正常亮屏進系統！

---

## 五、救活後的後續清理建議

若你是因壞掛鉤救活並已順利進正常系統，日後可透過穩定的檔案通道（或重新安裝已驗證的正式版插件）視需要清理 `nflasha10` 上殘留的惰性舊檔（`a6400-autoexec.so`、`autoexec.sh`、`a6400-film-boot-v15.tar` 等），釋放這顆 12 MiB 分區的寶貴剩餘空間；但在確認系統穩定前，保留它們不會造成任何開機風險。
