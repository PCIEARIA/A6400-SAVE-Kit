# 真實相機硬體救磚實戰案例彙編（Case Studies）

本頁記錄 `A6400-SAVE-Kit` 背後 **4 台真實 Sony CXD90045 相機**的硬體驗證與救磚復盤（已去除任何個人資訊與機身專有二進位檔），供遭遇相似症狀的機主直接對照排查。

---

## 案例 1：Sony α6600（`ILCE-6600`，子康實機）— 紫板 `A5-GND` 破冰 ＋ 4 位元組外科救活（2026-12-26）

- **主機環境**：Windows 10 x64、Python 3.12（`pyusb 1.3.1` + `libusb-package` + `pyserial`，**無 `fastboot.exe`**）、Raspberry Pi Pico（開漏 v15）、淘寶**紫色單排 15-pin 測試板**。
- **事故經過**：在 A6600 上測試跨機型唯讀探針包，探針最後一步以唯讀 `mmap("/dev/mem")` 觸碰 A6400 ISP FLUT 實體位址，在 A6600 上立即觸發 SoC 硬體復位，相機落入 **約 7.3～7.5 秒重啟迴圈**，主機端只週期性短閃 `054c:0994`（30–100 ms）。因開機早期 `/mnt` 尚未掛載，SD 卡根目錄的 `disable_hook` / `disable.txt` 與拔卡皆無法攔截。
- **關鍵排雷**：
  1. 前 7 輪沿用 A6400 綠板習慣接 **`Pad 2 + Pad 7`** 全部失敗（連換電池冷上電、重刷 Pico 固件都無效）；且實測發現 Pico `0x0a` 採樣受限於 3.3 V GPIO 門檻，無法據此反推相機 1.8 V 弱上拉腳位。
  2. 核對紫板賣家官方圖確認 `1~10` 為正序且板載明標 **`A5-GND`**；斷電改接 **黑線 `A5-GND` ＋ 橙線 `7 號`** 並插緊 A6600 最上方 Multi 口後，**連續兩輪一發入魂進入紅燈每 2 秒規律慢閃（`stage1`）**！
  3. 管理員預開 Zadig，第二輪滿 45 秒換 Micro-USB 重插一次即枚舉 `18D1:4EE0`，立刻安裝 `WinUSB`，隨後純 `pyusb` 載入 `stage2-flash-20261026`。
- **外科級修復與雙遍驗收**：
  - 寫前雙採 `nflasha10`（`12,582,912 B`，`1.45 s`/次，**`8.25 MB/s`**），兩遍 SHA-256 均為 `da12d5cc...1b76`。
  - 離線僅刪除活動 `/ld.so.preload`（23 B），生成 `4,136 B` 單塊稀疏補丁（`882d0a29...`），全分區僅變動 **4 個位元組**（`0x051e: ff→00`、`0x051f: 5f→50`、`0x0d20: 41→e5`、`0x0d40: 4c→e5`）。
  - 寫後立刻整分區雙遍回讀，兩遍皆為 `ecd3b038...3065`（**`DOUBLE_READ_MATCH_OK`**，與離線副本逐位元組全同，且驗證本倉庫 `tools/patch_nflasha10_preload.py` 可 100% 比特復現此修復檔與稀疏補丁）。
  - 拔線拆電池 10 秒裝回開機，徹底復活。

---

## 案例 2：Sony α6400（`ILCE-6400`，阿杰實機）— 壞 `ld.so.preload` 2 秒循環重啟救活（2026-12）

- **主機環境**：Windows ＋ Zadig WinUSB、Raspberry Pi Pico（開漏 v15）、綠色雙面 Multi 15-pin 焊接板（`Pad 2 + Pad 7`）。
- **事故經過**：實驗階段將未經實機測試的 `.so` 寫入 `/etc/ld.so.preload`，導致所有動態連結行程啟動即 `pc=0` 崩潰，相機陷入約 **2 秒亮屏 → 黑屏 → 重啟** 死迴圈，僅枚舉 `054c:0994`。
- **核心貢獻（奠定本工具組 4 大鐵律）**：
  1. **實證 A6400「數滿 45 秒換線」**：確認 ZV-E10 的 `OTG_USB_ID_EXT` 邊沿檢測在 A6400 不觸發提早退出，必須維持紅燈慢閃等滿 45 秒讓 `wait_for_handoff()` 自然超時完成 USB 初始化。
  2. **實證「枚舉後靜等 5 秒」**：避開 `SET_CONFIGURATION` 後 `bulk_endpoints_enable()` 尚未執行的競態視窗，徹底根除 `Pipe error`。
  3. **實證 FAT12 8.3 截斷 `LD.SO.PRELOA`**：提醒離線檢驗工具不可只比對完整長檔名。
  4. **確立「先煙霧測試再進 `/etc/ld.so.preload`」防磚鐵律**：任何新 `.so` 寫入 preload 前必先過 `LD_PRELOAD=/path/test.so /bin/busybox true`。

---

## 案例 3：Sony α6400（`ILCE-6400` FW 2.00，專案維護者本機）— Orange Pi 3B 救磚站 ＋ macOS 27 排雷（2026-12-08）

- **主機環境**：Apple Silicon Mac（`macOS 27.0`）對照 **Orange Pi 3B**（Linux `5.10.160` `aarch64`）、Pico H ＋ 綠色雙面 Multi 15-pin（封熱熔膠定型 2 線：`2 = GND`、`7 = GP28_A2`）。
- **核心驗證**：
  1. **實測封裝前電性基準**：`2 號 ↔ Multi 金屬殼 = 0 Ω`（三腳架螺孔因陽極氧化量出 `OL`，確立「只信 Multi 金屬殼／鏡頭卡口」規範）；拔電池插機 `7 號 ↔ 2 號 = ~5.3 MΩ`（避開 `5 號` 低阻電源腳）。
  2. **確診 macOS 27 相容性坑**：原生 `stage1.bin` 在 Apple Silicon `macOS 27.0`（`AppleT8142USBXHCI`）回完 18 B `Device Descriptor` 後固定在 EP0 超時 20 秒落入 `active config=0` / `0xe00002d8`。
  3. **Orange Pi 3B Linux 0.001 s 通關**：換至 Linux SBC 後零驅動，`fastboot getvar version` 僅耗 `0.001 s`，並寫出純 `pyusb` 的 `tools/fetch_partition.py` 解決 Debian/Ubuntu 舊版 `fastboot 28.0.2` 無 `fetch` 問題，以 **`8.13 MB/s`**（`1.48 s`/次）完成純淨原廠 `nflasha10` 雙採封存。

---

## 案例 4：Sony α6100（`ILCE-6100`，Alex Scapillati 社群貢獻）— 奠定 2 線開漏與防磚基石

- **參考來源**：[`dino2048/zv-e10-toolkit#6`](https://github.com/dino2048/zv-e10-toolkit/issues/6)
- **核心貢獻**：
  - 率先在 CXD90045 Multi 15-pin 機身實證 **極簡 2 線開漏 Pico（`GP28` + `GND`）** 搭配拔插換標準 Micro-USB 線（避開小板 `A1–A5` 凹槽接觸不良）與「相機端拔下等 2 秒重插」觸發 `VBUS` 枚舉技巧。
  - 驗證 `stage1.bin` 與 `stage2-flash.bin` 開箱直通 8-bit HS eMMC（`~7–8 MB/s`），並留下 `nflasha5`（`WBI1`）與 `/usr/sdmnt` 區塊佈局的關鍵安全警示。
