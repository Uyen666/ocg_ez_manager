# OCG EZ Manager - 專案進度與架構日誌 (Current.md)

---

## 📌 專案總覽 (Project Overview)
- **專案名稱**：`ocg_ez_manager` (遊戲王 OCG 實體卡片智能掃描與卡冊管理系統)
- **核心定位**：以**打牌玩家的核心痛點**為第一優先，透過電腦/外接鏡頭進行卡片邊界與四角透視校正、1~5 數字快捷鍵極速入庫、精確記錄卡片存放位置，並能**一鍵匯入 `.ydk` 牌組檔、自動根據「低罕保護/同盒順路/高罕炫耀」策略智能分配實體卡並生成取卡動線導引**。
- **架構特點**：
  1. **無屎山代碼、高維護性模組化設計**：分層清晰 (API 路由 ➔ 業務演算法 Core ➔ 數據訪問 Repository ➔ 數據庫 Connection/Models)。
  2. **獨立虛擬環境 (.venv)**：所有依賴封裝在專案虛擬環境內。
  3. **極致低延遲架構**：原生 OpenCV 背景採集線程 (Buffer=1 防滯後) + WebSocket 即時事件總線。
  4. **三向關聯主庫 (Passcode ↔ SetCode ↔ Rarities)**：突破 CDB 數據鴻溝。

---

## 🧱 系統模組架構與完成狀態

```
ocg_ez_manager/
├── .venv/                         # [已完成] 獨立 Python 虛擬環境
├── backend/                       # [已完成] 後端服務 (FastAPI + OpenCV + SQLite)
│   ├── api/                       # API 路由層
│   │   ├── routes_cards.py        # [已完成] Master 卡庫查詢 (卡密/卡名/卡號/罕貴度)
│   │   ├── routes_deck.py         # [已完成] .ydk 牌組分析、策略分配與取卡動線 API
│   │   ├── routes_inventory.py    # [已完成] 實體庫存與卡冊/卡盒管理 CRUD
│   │   └── routes_scanner.py      # [已完成] 鏡頭 MJPEG 串流、手動快門與 WebSocket 即時 HUD 廣播
│   ├── core/                      # 核心業務與視覺演算法層
│   │   ├── camera_stream.py       # [已完成] 原生 OpenCV 採集線程、虛擬鏡頭降級、穩定性觸發
│   │   ├── card_detector.py       # [已完成] 卡片 4 點透視校正 (Warp Perspective) 與單/多張檢測
│   │   ├── recognizer.py          # [已完成] ROI 特徵提取與卡號/卡圖候選比對
│   │   └── ydk_allocator.py       # [已完成] .ydk 庫存智慧分配器 (LOWEST_RARITY / LOCATION_PROXIMITY / HIGHEST_RARITY)
│   ├── database/                  # 資料庫存取層
│   │   ├── connection.py          # [已完成] SQLite 連線池與自動初始化
│   │   ├── models.py              # [已完成] Pydantic 資料模型與枚舉定義
│   │   ├── repository.py          # [已完成] Repository 模式解耦存取
│   │   └── db_builder.py          # [已完成] Master OCG 主資料庫與預設卡冊建置/種子腳本
│   └── app.py                     # [已完成] FastAPI 應用實例與生命週期管理
├── frontend/                      # [已完成] 現代化前端 (Vue 3 + Web Audio + Dark HUD)
│   ├── index.html                 # [已完成] 智慧掃描 HUD、1~5 快捷鍵彈窗、卡冊九宮格、.ydk 診斷儀表板
│   ├── app.js                     # [已完成] 響應式狀態管理、WebSocket 連接、鍵盤快捷鍵監聽、Web Audio 提示音
│   └── style.css                  # [已完成] 現代電競深色主題 HUD 樣式
├── tests/
│   └── test_core.py               # [已完成] 單元測試 (卡庫查詢、庫存入庫、YDK 策略分配、透視變換)
├── Current.md                     # [已維護] 即時更新日誌與狀態追蹤
└── requirements.txt               # [已完成] 後端依賴清單
```

---

## 📅 開發進度日誌 (Changelog)

### [2026-08-15] - 核心功能全面建置與端到端測試通過
- [x] **建立虛擬環境與安裝依賴**：完成 `.venv` 初始化並配置 FastAPI, OpenCV, Uvicorn, Pillow, WebSockets 等。
- [x] **資料庫架構與關聯庫建構**：
  - 建立 `master_cards` (卡密/卡名/攻防效果) 與 `set_printings` (卡包字軌/罕貴度清單 JSON)。
  - 建立 `storage_containers` (虛擬卡冊/卡盒/散卡箱) 與 `user_inventory` (使用者實體庫存)。
  - 成功執行種子資料注入 (`backend/database/db_builder.py`)，包含主流手坑與 25th 罕貴度版本。
- [x] **視覺引擎與透視校正模組 (`card_detector.py`)**：
  - 支援四點透視拉平 (`order_points` + `warp_perspective` 輸出 400x582 標準比例卡片)。
  - 支援單張穩定性判斷 (Stability Tracker) 與多張桌面檢測。
- [x] **鏡頭串流與 WebSocket 事件總線 (`camera_stream.py`, `routes_scanner.py`)**：
  - 採用多線程無延遲串流 (Buffer=1)，支援無實體鏡頭時自動降級為模擬卡墊串流供除錯。
  - 串接 WebSocket，即時推送辨識事件與候選罕貴度。
- [x] **.ydk 牌組智慧分配策略引擎 (`ydk_allocator.py`)**：
  - 支援三大分配策略：`LOWEST_RARITY` (低罕優先保護收藏)、`LOCATION_PROXIMITY` (同卡冊順路取卡)、`HIGHEST_RARITY` (高罕炫耀)。
  - 自動生成「缺卡/借卡文字清單」與「實體卡冊取卡動線導引 (按卡冊/頁面排序)」。
- [x] **前端 Vue 3 + Dark HUD 介面實作**：
  - 實作 1~5 數字鍵瞬間入庫彈窗，附帶 Web Audio 音效回饋。
  - 實作 9 格卡冊九宮格視覺化視圖 (支援翻頁與卡片移除)。
  - 實作 .ydk 拖曳/貼上/範例一鍵載入與即時統計儀表板。
- [x] **單元測試驗證**：通過 `tests/test_core.py` 4 項核心測試 (0.023s)。

---

## 🚀 啟動與操作指南 (Quick Start)

### 啟動服務
```powershell
.venv\Scripts\uvicorn backend.app:app --host 127.0.0.1 --port 8000 --reload
```
瀏覽器開啟：`http://127.0.0.1:8000`
API 文件：`http://127.0.0.1:8000/docs`

### 核心快捷鍵
- **`空白鍵 (Space)`**：手動觸發鏡頭快門掃描。
- **`數字鍵 1~5`**：辨識出卡片後，1 鍵選取對應罕貴度並自動入庫（格子序號自動 1 ➔ 9 遞增）。
- **`M 鍵`**：切換單張模式 / 多張模式。
- **`ESC 鍵`**：關閉彈窗。
