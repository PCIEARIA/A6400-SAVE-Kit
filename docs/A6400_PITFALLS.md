# Sony A6400 BootROM Fastboot 實機踩坑實錄

本文件彙整自多台真實 Sony ILCE-6400（FW 2.00）實機救磚與備份實測，避開下面 6 個坑可一次過關：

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

## 坑 6：`nflasha10` FAT12 8.3 檔名截斷（`ld.so.preloa`）
- A6400 的 `nflasha10` 為 **FAT12**（`512 B/sector × 32 sectors/cluster`，12 MiB），部分情況下 `/etc/ld.so.preload` 會出現在根目錄並被 8.3 截斷為 **`LD.SO.PRELOA`**（少一個 `d`）。
- 離線診斷與修復前請先執行 `python3 tools/inspect_nflasha10.py <backup.bin>` 列出實際目錄項。
