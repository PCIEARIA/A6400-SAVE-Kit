# Sony A6400 / A6600 BootROM Fastboot 實機踩坑實錄

本文件彙整自多台真實 Sony ILCE-6400（FW 2.00）與 Sony ILCE-6600（A6600）實機救磚與備份實測，避開下面 9 個坑可一次過關：

## 坑 1：提前換線導致枚舉失敗（必須「等滿 45 秒」）
- `stage1.bin` 啟動後會進入 `wait_for_handoff()`（30 秒迴圈，每 2 秒閃一次相機紅燈）等待 VBUS 邊沿。
- 在 **A6400** 上，ZV-E10 的 `OTG_USB_ID_EXT` VBUS 檢測不會提早觸發退出；若一看到紅燈閃就立刻拔線容易打斷或卡住。
- **正解**：看到紅燈 2 秒一閃後，**保持 Multi 小板插著，數滿 45 秒**讓 `wait_for_handoff` 30 秒超時結束並完成 DWC3 初始化，再拔小板換插標準 Micro-USB 資料線（必要時相機端拔下等 2 秒重插一次）。

## 坑 2：枚舉後立刻發指令遇到 Bulk `Pipe error`（必須「靜等 5 秒」）
- `stage1` 收到 `SET_CONFIGURATION` 時只置位 `bulk_enable_pending` 標誌，需等主迴圈執行完 `bulk_endpoints_enable()` 才會真正啟用 Bulk 端點 `0x01`/`0x81`。
- 主機動作太快會撞進這個空窗導致 `Pipe error`。
- **正解**：看到 `ZVE10-fastboot` 出現後，**靜等 5 秒**再執行第一條 `fastboot getvar version` 或 `bootstrap.py`。

## 坑 3：`stage1` 約 4 分鐘自動復位
- `stage1` 階段尚未啟動 Power-MCU 保活，約 4 分鐘後相機會自動斷電復位。
- **正解**：枚舉並確認 `version: 0.4` 後立刻載入 `stage2-flash.bin`（`host/bootstrap.py --usb-only`），`stage2` 入口會自動送出 Darwin `0x16` 保活讀，之後長會話永不自動重啟。

## 坑 4：macOS 27（Apple Silicon）20 秒 EP0 超時與 `0xe00002d8`
- 實測在 Apple Silicon Mac（`macOS 27.0` / `AppleT8142USBXHCI`）上，原版 ZV-E10 `prebuilt/stage1.bin`（`8573b5d1`）雖能穩定枚舉出 `18d1:4ee0`（USB 2.0 480 Mbps），但回完 18B `Device Descriptor` 後會在 `GET_CONFIG`/`GET_STRING` 連續超時 20.0 秒，最終停在 `active config=0` 並報 `USBDeviceOpen: 0xe00002d8 (kIOReturnNotReady)`（與 `sudo`、Hub 或「允許配件連接 = 永遠」無關）。
- **正解**：Mac 只用來刷 Pico `.uf2`；Fastboot 讀寫改用 **原生 Linux（樹莓派 / Orange Pi，實測 0.001 s 免驅動、`8.13 MB/s`）** 或 **Windows + Zadig WinUSB**。

## 坑 5：Ubuntu / Debian 舊版 `fastboot 28.0.2` 沒有 `fetch` 指令
- 許多 Linux SBC 套件庫內建的 `fastboot 28.0.2` 執行 `fastboot fetch` 會報 `unknown command fetch`。
- **正解**：使用本倉庫的 `tools/fetch_partition.py`（直接走 `pyusb` 送 `fetch:<part>:0x<off>:0x<len>`，並內建兩次讀取 SHA-256 自動比對）。

## 坑 6：`nflasha10` FAT12 8.3 檔名截斷與殘留字串誤判
- A6400 / A6600 的 `nflasha10` 為 **FAT12**（`512 B/sector × 32 sectors/cluster`，12 MiB），部分情況下 `/etc/ld.so.preload` 會出現在根目錄並被 8.3 截斷為 **`LD.SO.PRELOA`** 或短名 `LDSO~1.PRE`。
- 離線修復刪除活動 `/ld.so.preload` 後，舊備份檔名（如 `ld.so.preload.pre-v3c-backup`）或舊日誌仍可能在磁碟原始位元組留有字串；請以 `python3 tools/inspect_nflasha10.py <backup.bin>` 輸出的 **`Active /ld.so.preload FAT entry (BOOT HOOK ACTIVE)`** 為唯一準繩。

## 坑 7：紫色單排 MULTI 15-pin 小板 `Pad 2` 非可用地 ＋ `0x0a` 採樣邊界（A6600 實機血淚）
- 不同批次 MULTI 15-pin 小板走線差異極大：市售**紫色單排排針測試板（正序 `1..10, A1..A5`）**的 `Pad 2` 在 A6600 實測連續 7 輪全無法喚起 `stage1`，改接板載標註的 **`A5-GND` ＋ `7 號`** 後連兩輪一發入魂進入紅燈每 2 秒慢閃。
- Pico 固件唯讀命令 `0x0a` 雖可用於檢測線纜通斷與 50 Hz 懸空干擾，但 **Pico 3.3 V GPIO 無法可靠判別相機端弱 1.8 V 上拉電平**，切勿單憑 `0x0a` 讀數猜測「紫板反序」而亂改去碰電源腳；最終一律以萬用表通斷＋實際開漏發波紅燈慢閃為準。

## 坑 8：Windows 必須「手動打開 Zadig」連接 Fastboot（否則無法枚舉）＋ 免裝 `fastboot.exe`
- **為什麼 Windows 掃不到相機？** 實機常見：相機紅燈明明已每 2 秒慢閃、也滿 45 秒換好 Micro-USB，但 `pyusb`／終端仍回報「找不到 `18D1:4EE0`」。這是因為未綁定 `WinUSB` 前，Windows 不會把 `18D1:4EE0` 暴露給 `libusb`/`pyusb`！
- **正解**：務必**手動以系統管理員打開 [Zadig](https://zadig.akeo.ie/)**（建議發波前就先開好待命，且 UAC 管理員視窗 AI 無法代點）→ 勾選 `Options → List All Devices` → 在下拉清單裡看到 **`18D1:4EE0 (ZVE10-fastboot)`**（**切忌誤選 Pico `2E8A:000A`！**）→ 安裝 **`WinUSB`**。驅動一經裝妥會永久留存。
- 驅動裝妥後，即使 Windows 沒裝 `fastboot.exe` / `adb`，`bootstrap.py --usb-only`、`tools/fetch_partition.py` 與 `tools/patch_nflasha10_preload.py` 全程皆走純 `pyusb`，直接通關。

## 坑 9：為何 SD 卡 `disable_hook` 攔不住早期重啟迴圈 ＋ 單塊 4 KiB 精準修復
- 當 `nflasha10` 內的 `/etc/ld.so.preload` 觸發致命探針（例如 A6600 誤讀 A6400 `/dev/mem` ISP 實體位址導致約 7.5 秒硬體復位）時，早期啟動階段 `/mnt` 尚未掛載 SD 卡，因此 SD 卡根目錄的 `disable_hook` / `disable.txt` 無法生效、拔卡亦無效。
- **最安全最小修復**：不需整顆重刷 12 MiB `nflasha10`，只需以 `tools/patch_nflasha10_preload.py` 從本機雙採備份離線生成僅改寫首 4 KiB 元資料塊（典型僅 4 位元組、稀疏檔 `4,136 B`）的補丁寫入 `nflasha10`，再立刻用 `tools/fetch_partition.py` 雙遍回讀驗證 SHA-256 100% 吻合即可復活。
