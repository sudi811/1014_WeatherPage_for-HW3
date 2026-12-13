# 系統架構、元件責任與信任邊界 (`architecture.md`)

## 1. 系統元件與責任對照表

| 元件 / 檔案 | 角色與責任 | 輸入來源 | 輸出對象 | 證據來源 |
| :--- | :--- | :--- | :--- | :--- |
| **外部資料源（CWA Open Data）** | 提供台灣區域一週氣溫預報原始資料（離線匯入層） | 氣象觀測／預報模型 | 本地資料庫匯入程序 | `README.md` 說明（註：匯入腳本未含於本 Repo，屬待確認外部邊界） |
| **`data.db` (`TemperatureForecasts`)** | SQLite 本地持久化儲存（共 18 筆：9 大地區 × 2 日期） | 離線資料建立／ETL | `app.py` 查詢讀取 | 實際檢查 SQLite Schema |
| **`validator.py`** *(本次新增)* | 純函式資料契約驗證模組（檢查必填、白名單、型態、範圍、高低溫順序） | `data.db` 查詢紀錄或 `fixture.json` | 驗證通過布林值與簡短原因代碼 | `validator.py`、`test_validator.py` |
| **`app.py`（Streamlit 應用層）** | 以唯讀連線載入預報資料、執行契約過濾、HTML 輸出跳脫並繪製互動介面 | `data.db`、使用者下拉選單與地圖點擊座標 | 瀏覽器前端 DOM（Folium 地圖、Plotly 折線圖、DataFrame 表格） | `app.py` |
| **使用者瀏覽器（Web UI）** | 呈現台灣區域地圖、氣溫趨勢圖與預報明細表 | 使用者互動操作 | 點擊事件與地區選擇回傳 Streamlit | `app.py`、`README.md` |

## 2. 資料流與信任邊界圖（Mermaid）

```mermaid
flowchart LR
    subgraph External["外部信任邊界（未含於本 Repo）"]
        CWA["CWA 開放資料來源"]
    end

    subgraph Storage["本地資料儲存邊界"]
        DB[("SQLite: data.db\nTemperatureForecasts")]
    end

    subgraph App["Streamlit 應用信任邊界 (app.py)"]
        RO["SQLite URI 唯讀讀取\n(?mode=ro + 錯誤最小化)"]
        VAL["資料契約驗證模組\nvalidator.py (R01~R05)"]
        ESC["HTML 輸出編碼防護\nhtml.escape()"]
    end

    subgraph Client["使用者瀏覽器邊界"]
        UI["Folium 互動地圖 /\nPlotly 趨勢圖 / 資料表"]
    end

    CWA -. "離線匯入 (待確認)" .-> DB
    DB -- "SQL SELECT" --> RO
    RO -- "原始資料列" --> VAL
    VAL -- "合規資料" --> ESC
    ESC -- "安全渲染 HTML/JSON" --> UI
    UI -- "選單切換 / 地圖點擊座標" --> App
```

## 3. 已確認事實與待確認事項
- **已確認事實**：`app.py` 直接由本地 `data.db` 的 `TemperatureForecasts` 表讀取 `regionName`、`dataDate`、`MinT`、`MaxT` 四個欄位，無即時呼叫外部 CWA HTTP API 的程式碼。
- **待確認事項**：`README.md` 提及資料介接自中央氣象署（CWA）開放資料 API，但本 Repo 未包含離線擷取（ETL）腳本；因此資料庫內容仍須視為「跨越信任邊界之不可預設可信輸入」，必須於 `app.py` 讀取時執行資料契約驗證與 HTML 輸出跳脫。
