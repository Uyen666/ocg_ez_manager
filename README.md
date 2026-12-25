<h1 align="center">OCG EZ Manager</h1>

<p align="center">
  <strong>Yu-Gi-Oh! OCG Physical Card Scanner &amp; 9-Pocket Binder Manager (FastAPI + OpenCV + Vue 3)</strong><br />
  專為遊戲王 OCG 牌手打造的實體卡視覺掃描、1~5 鍵秒速入庫與 .ydk 取卡動線管理系統
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB.svg?style=flat-square&logo=python&logoColor=white" alt="Python" />
  <img src="https://img.shields.io/badge/Backend-FastAPI-009688.svg?style=flat-square&logo=fastapi&logoColor=white" alt="FastAPI" />
  <img src="https://img.shields.io/badge/Vision-OpenCV-5C3EE8.svg?style=flat-square&logo=opencv&logoColor=white" alt="OpenCV" />
  <img src="https://img.shields.io/badge/Frontend-Vue%203-4FC08D.svg?style=flat-square&logo=vuedotjs&logoColor=white" alt="Vue 3" />
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-brightgreen.svg?style=flat-square" alt="MIT License" /></a>
</p>

<p align="center">
  <a href="#-english">English</a> · <a href="#-繁體中文">繁體中文</a> · <a href="#-快速開始-quick-start">Quick Start</a>
</p>

<p align="center">
  <img src="assets/screenshot.png" alt="OCG EZ Manager Vue 3 Dark HUD with OpenCV 4-corner card detection" width="800" />
</p>

---

## 🇺🇸 English

### Overview

**OCG EZ Manager** turns any laptop webcam or USB camera into a sub-second physical **Yu-Gi-Oh! OCG** card cataloging workstation and tournament deck-building assistant.

- **Real-Time OpenCV Capture & Perspective Warping**: Zero-lag background frame capture (`BUFFERSIZE = 1`) with automatic 4-corner detection and `1:1.458` perspective rectification (plus single/multi-card modes and a virtual webcam fallback for testing).
- **1–5 Rarity Hotkey Cataloging (<1s/card)**: Recognizes card set codes (e.g., `RC04-JP009`), surfaces official candidate rarities (`N / SR / UR / SER / QCSER`), plays Web Audio confirmation cues, and auto-advances 9-pocket binder slots.
- **`.ydk` Deck Diagnostics & Physical Pickup Routing**: Imports `.ydk` decklists and computes optimal binder pickup routes under three allocation policies (**Low-Rarity First**, **Same-Binder First**, or **Max-Rarity Flex**) alongside copyable missing-card lists.
- **9-Pocket Binder Visualizer**: Visualizes physical binder pages, slot coordinates, and inventory state in a responsive dark Vue 3 HUD.

### Quick Start

```bash
git clone https://github.com/Uyen666/ocg_ez_manager.git
cd ocg_ez_manager
python -m venv .venv
# Activate virtual env, then:
pip install -r requirements.txt
python -m backend.database.db_builder
uvicorn backend.app:app --host 127.0.0.1 --port 8000 --reload
```

Open `http://127.0.0.1:8000` (Swagger API docs at `/docs`).

---

## 🇹🇼 繁體中文

> **專為遊戲王 (Yu-Gi-Oh! OCG) 牌手打造的實體卡智能掃描與卡冊管理神器！**  
> 透過筆電鏡頭或 USB 外接攝影機，實現「即放即掃、四角自動拉平、1~5 數字鍵瞬間入庫」，並支援匯入 `.ydk` 牌組檔案自動規劃實體取卡動線。

## 🌟 核心特色 (Core Features)

### 📷 1. 智慧影像擷取與四角透視校正
- **原生 OpenCV 背景線程**：採用零延遲緩衝管理（`BUFFERSIZE = 1`），告別影像拖影。
- **自動四角校正 (Warp Perspective)**：無論卡片斜放、手持或不同角度，自動抓取 4 個角點拉平成 1:1.458 標準卡面。
- **單張/多張模式無縫切換**：支援單張自動穩定感應入庫，亦可切換為桌面多卡同時檢測模式。
- **虛擬鏡頭降級機制**：未連接實體鏡頭時自動啟動模擬卡墊視訊串流，方便開發除錯。

### ⚡ 2. 候選罕貴度快捷鍵 (1~5 盲打極速入庫)
- 辨識出卡包字軌（如 `RC04-JP009`）後，系統即刻從 Master 庫撈出該版本所有的官方發行罕貴度：
  - `[1] N (普卡)`
  - `[2] SR (亮面)`
  - `[3] UR (金字)`
  - `[4] SER (斜碎)`
  - `[5] QCSER (25週年紅白碎)`
- 支援**單手按數字鍵 `1`~`5` 秒速歸檔**，每張卡片入庫耗時 `< 1 秒`。
- 內建 **Web Audio 音效回饋**，成功入庫即發出清脆確認聲，卡槽序號自動遞增 (1 ➔ 9)。

### 🃏 3. `.ydk` 牌組智能診斷與實體取卡導引 (牌手核心痛點)
- 拖曳匯入或貼上 `.ydk` 牌組檔案。
- **三大庫存消耗策略**：
  - 🛡️ **低罕優先 (預設)**：優先拿普卡/平卡組牌，保護高罕與 25th 珍貴收藏。
  - 📍 **同盒順路優先**：優先取用同一卡冊/同卡盒內的卡片，減少翻找卡冊的次數。
  - 💎 **高罕炫耀優先**：全閃高罕優先，適合比賽玩家一鍵組出最豪華卡組。
- **即時生成實體取卡動線清單**（按卡冊與頁面順序排列，賽前 1 分鐘組好實體牌）。
- **一鍵複製缺卡/借卡文字清單**（可直接貼至 LINE / Discord 群組）。

### 📘 4. 實體卡冊九宮格視覺化 (9-Pocket Binder Visualizer)
- 虛擬卡冊/卡盒收納映射（如「卡冊 A - 第 3 頁 - 第 5 格」）。
- 支援 9 格卡冊翻頁瀏覽、空白卡槽高亮與一鍵移除。

---

## 🏗️ 系統架構圖 (Architecture)

```mermaid
flowchart TD
    Cam[攝影機 / 視訊鏡頭] --> OpenCV[OpenCV 原生採集線程]
    OpenCV --> Detector[CardDetector 四角檢測 & 透視校正]
    Detector --> Recognizer[Recognizer 卡號/卡圖特徵比對]
    
    Recognizer <--> MasterDB[(Master Cards DB\n卡密 ↔ 字軌 ↔ 罕貴度)]
    
    Recognizer --> WS[WebSocket 事件總線]
    WS --> VueHUD[Vue 3 前端 HUD 介面]
    
    VueHUD --> Hotkey[數字鍵 1~5 快捷鍵]
    Hotkey --> UserDB[(User Inventory DB\n實體收納位置)]
    
    YDK[.ydk 牌組檔] --> Allocator[YDK Allocator 策略分配引擎]
    UserDB <--> Allocator
    Allocator --> PickupRoute[實體取卡動線導引]
    Allocator --> MissingList[缺卡代購/借卡清單]
```

---

## 🚀 快速開始 (Quick Start)

### 1. 複製專案
```bash
git clone https://github.com/Uyen666/ocg_ez_manager.git
cd ocg_ez_manager
```

### 2. 建立虛擬環境並安裝依賴
```powershell
# 建立虛擬環境
python -m venv .venv

# 啟用虛擬環境 (Windows PowerShell)
.venv\Scripts\Activate.ps1

# 安裝依賴
pip install -r requirements.txt
```

### 3. 初始化卡片主資料庫與種子資料
```powershell
python -m backend.database.db_builder
```

### 4. 啟動服務
```powershell
uvicorn backend.app:app --host 127.0.0.1 --port 8000 --reload
```

- 🌐 **Web 介面**：開啟瀏覽器造訪 [http://127.0.0.1:8000](http://127.0.0.1:8000)
- 📚 **Swagger API 文件**：[http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

---

## ⌨️ 快捷鍵一覽

| 快捷鍵 | 作用 |
| :--- | :--- |
| **`空白鍵 (Space)`** | 手動觸發鏡頭快門進行掃描 |
| **`數字鍵 1 ~ 5`** | 辨識出卡片後，秒選對應罕貴度並自動存入預設卡槽 |
| **`M 鍵`** | 切換 單張模式 / 桌面多張模式 |
| **`ESC 鍵`** | 關閉候選彈窗 |

---

## 📂 專案目錄結構

```
ocg_ez_manager/
├── backend/                       # 後端服務 (FastAPI + OpenCV + SQLite)
│   ├── api/                       # API 路由 (Scanner, Cards, Inventory, Deck)
│   ├── core/                      # 核心演算法 (Detector, Allocator, Recognizer, Camera)
│   ├── database/                  # 資料庫存取層 (Connection, Models, Repository, Seeder)
│   └── app.py                     # FastAPI 服務主入口
├── frontend/                      # 前端介面 (Vue 3 + Web Audio + Dark HUD)
│   ├── index.html                 # 應用主頁面
│   ├── app.js                     # 狀態管理、WebSocket、快捷鍵與音效邏輯
│   └── style.css                  # 深色主題樣式
├── tests/
│   └── test_core.py               # 單元測試集
├── Current.md                     # 開發日誌與狀態追蹤
├── requirements.txt               # 後端依賴清單
└── README.md
```

---

## 🧪 執行單元測試

```powershell
.venv\Scripts\python -m unittest tests/test_core.py
```

---

## 📄 License
本專案採用 [MIT License](LICENSE) 授權。
