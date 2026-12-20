# 台灣區域天氣預報網站：靜態安全審查與修補報告 (`final-security-report.md`)

- **學號與姓名**：5115050001 李珮華
- **專案名稱**：台灣區域天氣預報互動式地圖（`1014_WeatherPage`）
- **原始專案（HW1）**：`https://github.com/sudi811/1014_WeatherPage`
- **作業獨立副本（HW3）**：`https://github.com/sudi811/1014_WeatherPage_for-HW3`
- **唯讀靜態審查基準版本**：`commit 9e99aae`（`9e99aae7fd5ec77c1ad447e16e40215dd6804ca4`）
- **線上部署網址（僅列架構背景，未執行網路測試）**：`https://1014weatherpage-qwymqshg45fatz9vprv8ap.streamlit.app/`
- **審查環境與工具鏈**：WSL Kali Linux（Python 3.14.7、`Bandit 1.9.4`、`pip-audit 2.10.1`、`unittest`）+ OWASP Top 10 (2021) 人工原始碼審查

![一頁式中文安全掃描資訊圖表](security-infographic.png)

---

## Executive Summary（執行摘要）

本次安全評估針對授權擁有之氣象網站作業獨立副本（基準版本 `commit 9e99aae`）執行完整的**唯讀靜態安全審查（SAST + SCA + 人工架構與商業邏輯審查）**，嚴格遵守不探測外部線上網站、不捏造漏洞與行號之規範；並於完成基準審查後，在作業副本實作最小防禦修補與單元測試驗證（Step 3）。

1. **自動化工具掃描結果**：於 WSL Kali Linux 執行 `Bandit 1.9.4` 掃描基準版 `app.py`（共 149 行檔案、135 行有效程式碼）及 `pip-audit 2.10.1` 掃描 `requirements.txt`，均回報 **0 筆已知語法告警與 0 筆已知套件 CVE 弱點**。
2. **人工深度靜態審查結果**：對照 OWASP Top 10 (2021) 逐行檢視後，發現規則型工具未能覆蓋之 **6 項防禦缺口**（**Medium 2 項、Low 3 項、Informational 1 項**；無 Critical / High 漏洞），主要集中於：
   - **前端 HTML 輸出未跳脫（`F-01`, Medium, CWE-79）**：資料庫欄位直接以 f-string 拼入 `st.markdown(..., unsafe_allow_html=True)` 與 Folium `Popup` HTML。
   - **缺乏氣象資料契約與商業邏輯驗證（`F-02`, Medium, CWE-20 / CWE-840）**：未檢查缺欄位、型態異常、合理溫度值域及 `MinT <= MaxT` 高低溫邏輯一致性。
   - **資料庫最小權限、錯誤最小化、快取與版控衛生（`F-03` ~ `F-06`, Low / Info）**：SQLite 預設以讀寫模式開啟、缺少 `try/finally` 與事件代碼錯誤處理、每次互動重複全表 I/O 未設快取、缺少 `.gitignore` 與套件版本鎖定。
3. **修補與複掃驗證成果**：已於作業副本完成 `F-01 ~ F-05` 最小安全修補（新增純函式 `validator.py`、`test_validator.py`、`.gitignore`、`.env.example` 及加固 `app.py`），經 `Bandit 1.9.4` 複掃全專案 308 行程式碼確認 **0 告警**，且 `T01–T08` 合成資料單元測試 **8/8 全數 PASS**。

---

## 第一階段：系統理解

### 1.1 專案目錄結構與技術框架
基準版本（`commit 9e99aae`）共包含 5 個檔案，採單體式 Python 資料視覺化 Web 架構：

| 檔案路徑 | 檔案大小 / 行數 | 技術框架與用途說明 |
| :--- | :---: | :--- |
| `app.py` | 149 行（有效程式碼 135 行） | **Streamlit** Web 主程式；使用 `sqlite3` 與 **Pandas** 讀取預報、**Folium (Leaflet.js)** 繪製互動地圖、**Plotly** 繪製氣溫折線圖 |
| `data.db` | 12,288 bytes | **SQLite 3** 本地檔案型資料庫；內含資料表 `TemperatureForecasts`（共 18 筆紀錄：台灣 9 大地理區 × 2 日期） |
| `requirements.txt` | 5 行 | Python 第三方相依套件清單：`streamlit`, `pandas`, `plotly`, `folium`, `streamlit-folium` |
| `README.md` | 10 行 | 專案說明文件、線上 Streamlit Cloud 展示網址與資料來源（中央氣象署 CWA 開放資料）說明 |
| `thumbnail.png` | 340,008 bytes | README 靜態網頁畫面預覽截圖 |

### 1.2 系統架構圖與資料流圖

```mermaid
flowchart LR
    subgraph TB1["外部資料與第三方圖磚邊界 (Untrusted / External)"]
        CWA["中央氣象署 CWA API\n(離線資料源，本 Repo 未含擷取腳本)"]
        OSM["OpenStreetMap 圖磚伺服器\n& Leaflet/JS 前端靜態資源"]
    end

    subgraph TB2["本地儲存邊界 (Local Storage)"]
        DB[("SQLite: data.db\n表: TemperatureForecasts\n(id, regionName, dataDate, MaxT, MinT)")]
    end

    subgraph TB3["Streamlit 伺服器應用邊界 (app.py)"]
        LOAD["資料庫查詢模組\nsqlite3 + pd.read_sql_query"]
        STATE["地區選擇與座標比對邏輯\nst.selectbox / last_object_clicked"]
        RENDER["視覺化與 HTML 渲染器\nst.markdown(unsafe_allow_html)\nFolium Popup / Plotly / st.dataframe"]
    end

    subgraph TB4["使用者瀏覽器邊界 (Client Browser)"]
        USER["一般訪客瀏覽器\n(下拉選單切換 / 地圖圓圈點擊)"]
    end

    CWA -. "離線匯入 (NOT TESTED)" .-> DB
    DB -- "SQL SELECT 全表資料" --> LOAD
    LOAD -- "DataFrame" --> STATE
    USER -- "輸入1: selected_region\n輸入2: 點擊經緯度 lat/lng" --> STATE
    STATE -- "篩選地區預報資料" --> RENDER
    RENDER -- "HTML / WebSocket 狀態更新" --> USER
    OSM -. "瀏覽器端載入地圖底圖" .-> USER
```

### 1.3 API、資料庫、外部服務及信任邊界盤點

| 類別 | 名稱與位置 | 互動方式與信任邊界說明 |
| :--- | :--- | :--- |
| **對外 / 對內 API** | 無自建 REST API；採用 Streamlit 內建 WebSocket 狀態同步介面 | 瀏覽器與 Streamlit Server 之間透過框架封裝協定傳遞元件狀態（信任邊界：外部用戶端 → 伺服器端） |
| **本地資料庫** | `data.db` → `TemperatureForecasts` 表（欄位：`id`, `regionName`, `dataDate`, `MaxT`, `MinT`） | SQLite 採動態型別（未設 `STRICT`）；資料庫內容源自外部匯入，進入應用層時屬**跨信任邊界資料**，不可預設完全可信 |
| **外部服務 1** | **OpenStreetMap** 圖磚服務（`app.py:85` `tiles="OpenStreetMap"`） | 由使用者瀏覽器端透過 Folium / Leaflet 向外部圖磚伺服器請求底圖資源 |
| **外部服務 2** | **中央氣象署（CWA）開放資料平台**（記載於 `README.md:7`） | 基準版程式碼中**無**即時呼叫 CWA API 之程式碼，屬於離線預先匯入 `data.db` 之外部上游邊界 |

### 1.4 使用者輸入、敏感資料及管理功能辨識
- **使用者輸入點（User Inputs）**：
  1. **下拉選單輸入**（`app.py:80`）：`selected_region = st.selectbox("請選擇欲查詢的地理區：", region_names)`。
  2. **地圖點擊座標輸入**（`app.py:116–121`）：讀取 `st_map["last_object_clicked"]["lat"]` 與 `["lng"]`，與 `region_coords` 進行 `abs(...) < 0.15` 數值比對後切換 `selected_region`。
- **敏感資料盤點（Sensitive Data）**：
  - 現有 `data.db` 僅存放公開區域氣溫預報（無個人隱私資料 PII、無帳密雜湊）。
  - 經檢視 `app.py` 全文與 Git 全部 4 筆歷史 Commit，**確認無硬編碼 API Key 或 Token**；惟未來若整合 CWA API 自動化更新腳本，將涉及 `CWA_API_KEY` 機密保護。
- **管理功能與權限角色（Admin Functions）**：
  - 本系統為純公開氣象資訊查詢網站，**無使用者註冊／登入機制、無管理員後台、亦無前端資料新增／修改／刪除功能**。

---

## 第二階段：安全掃描（Kali 工具檢測與 OWASP Top 10 審查）

### 2.1 Kali Linux 靜態掃描實測數據
- **SAST（`Bandit 1.9.4`，Python 3.14.7）**：掃描基準版 `app.py`（135 行有效程式碼），**0 筆告警**（詳見 [`bandit-before.txt`](bandit-before.txt)）。
- **SCA（`pip-audit 2.10.1`）**：檢查 `requirements.txt` 解析之相依套件，回報 **`No known vulnerabilities found`**（詳見 [`pip-audit-before.txt`](pip-audit-before.txt)）。

### 2.2 OWASP Top 10 (2021) 與八大安全面向完整檢核表

| 檢查項目 | 對應 OWASP Top 10 | 基準版 (`9e99aae`) 審查結論 | 證據位置 / 關聯 Finding |
| :--- | :--- | :--- | :--- |
| **1. SQL Injection** | `A03:2021 Injection` | **未發現弱點（Pass）**：`query_all` 為固定常數字串，未拼接任何使用者輸入；地區篩選於記憶體內以 Pandas 布林索引完成。 | `app.py:60`, `app.py:87`, `app.py:123` |
| **2. XSS / HTML Injection** | `A03:2021 Injection` | **檢出弱點 → `F-01` (Medium)**：`selected_region` 與資料庫預報欄位未經 HTML 跳脫即以 f-string 拼入 `unsafe_allow_html=True` 與 Folium `Popup`。 | `app.py:92–99`, `app.py:147` |
| **3. CSRF（跨站請求偽造）** | `A01:2021` / `A08:2021` | **不適用 / 無風險（N/A）**：應用無 Cookie 身分驗證會話，亦無任何修改伺服器狀態之表單或寫入 API。 | 全專案唯讀查詢架構 |
| **4. SSRF（伺服器端請求偽造）** | `A10:2021 SSRF` | **未發現弱點（Pass）**：後端 Python 未引入 `requests`/`urllib` 對外發送網路請求（地圖圖磚係由瀏覽器端載入）。 | `app.py:1–6`, `app.py:85` |
| **5. 身分驗證與存取控制** | `A01:2021` / `A07:2021` | **應用層無需登入；資料庫層檢出 → `F-03` (Low)**：`sqlite3.connect("data.db")` 預設開啟讀寫建立權限，違反最小權限原則。 | `app.py:59` |
| **6. API Key、Token 與秘密管理** | `A02:2021` / `A05:2021` | **現無外洩；預防控管檢出 → `F-04` (Low)**：無硬編碼金鑰，但專案缺少 `.gitignore` 與 `.env.example` 安全範本。 | 專案根目錄、`README.md:7` |
| **7. 輸入驗證、Rate Limiting、資源耗盡** | `A04:2021 Insecure Design` | **應用層檢出 → `F-02` (Medium) & `F-05` (Low)**：缺資料契約驗證，且每次互動皆重連 SQLite 全表查詢無快取；網路層 Rate Limiting 標記 **`NOT TESTED`**。 | `app.py:59–62`, `app.py:116–121` |
| **8. 錯誤處理、日誌與資料庫安全** | `A05:2021` / `A09:2021` | **檢出弱點 → `F-03` (Low)**：無 `try/except/finally` 保護連線關閉與錯誤資訊最小化，且無安全事件日誌紀錄。 | `app.py:59–61`, `app.py:149` |
| **9. 第三方套件與部署設定** | `A06:2021` / `A05:2021` | **`pip-audit` 0 CVE；檢出 → `F-06` (Info)**：`requirements.txt` 未鎖定版本號；線上雲端部署設定標記 **`NOT TESTED`**。 | `requirements.txt:1–5` |
| **10. 商業邏輯安全問題** | `A04:2021 Insecure Design` | **檢出弱點 → `F-02` (Medium)**：未驗證 `MinT <= MaxT`（最低溫不得高於最高溫）及台灣合理氣溫上下界，髒資料將直接誤導氣象呈現。 | `app.py:60–62`, `app.py:89–91` |

---

## 第三階段：證據驗證（完整漏洞清單 `F-01` ～ `F-06`）

> 註：以下行號與原始碼證據均嚴格對應唯讀審查基準版本 `commit 9e99aae`。

### 【F-01】動態 HTML 輸出未跳脫導致潛在 HTML Injection / Stored XSS
- **Finding ID**：`F-01`
- **風險等級**：`Medium`（中風險）
- **CWE / OWASP 分類**：`CWE-79 (Improper Neutralization of Input During Web Page Generation)` ｜ `OWASP A03:2021 - Injection`
- **檔案路徑及行號**：`app.py` 第 `92–99` 行、`110` 行 及 第 `147` 行
- **原始碼證據**（`commit 9e99aae`）：
  ```python
  # app.py 第 92-99 行
  popup_html = f"""
  <div style='font-family: sans-serif; font-size: 13px; line-height: 1.5;'>
      <b style='color:#2C5E7A;'>{region}</b><br>
      預報日期: {latest_row['dataDate']}<br>
      <span style='color: #4A90E2;'>❄️ 最低溫: {min_t}°C</span><br>
      <span style='color: #E25C5C;'>🔥 最高溫: {max_t}°C</span>
  </div>
  """
  # app.py 第 147 行
  st.markdown(f"<div class='card'><h3 class='section-title'>📊 {selected_region} 一週預報詳細數據表</h3></div>", unsafe_allow_html=True)
  ```
- **可能影響及成立條件**：
  - *成立條件*：`selected_region` 取自 `df_all["regionName"].unique()`（第 62、80 行）。若上游匯入程序或本地 `data.db` 遭到污染，寫入包含 `<script>` 或 `<img src=x onerror=...>` 之字串。
  - *可能影響*：因第 147 行明確開啟 `unsafe_allow_html=True` 且 Folium `Popup` 以原始 HTML 渲染，惡意腳本將於訪客瀏覽器端執行（Stored XSS），可篡改氣象警示畫面或竊取前端狀態。
- **修補建議及修補範例**：對所有拼入 HTML 模板之變數一律使用 Python 標準庫 `html.escape(str(...))` 進行輸出編碼，並搭配地區白名單雙重防禦：
  ```python
  safe_selected_region = html.escape(str(selected_region))
  st.markdown(
      f"<div class='card'><h3 class='section-title'>📊 {safe_selected_region} 一週預報詳細數據表</h3></div>",
      unsafe_allow_html=True,
  )
  ```
- **驗證方法**：檢視修補後 `app.py` Git Diff 確認所有動態 HTML 插值均已呼叫 `html.escape()`；執行 `test_validator.py` 案例 `T08` 確認含 `<script>alert(1)</script>` 之地區輸入遭拒絕；執行 `Bandit` 複掃確認 0 告警。
- **判斷信心程度**：`High`（高）

---

### 【F-02】缺乏氣象資料契約與商業邏輯完整性驗證
- **Finding ID**：`F-02`
- **風險等級**：`Medium`（中風險）
- **CWE / OWASP 分類**：`CWE-20 (Improper Input Validation)`、`CWE-840 (Business Logic Errors)` ｜ `OWASP A04:2021 - Insecure Design`
- **檔案路徑及行號**：`app.py` 第 `59–62` 行、`87–91` 行、`123` 行
- **原始碼證據**（`commit 9e99aae`）：
  ```python
  # app.py 第 59-62 行
  conn = sqlite3.connect("data.db")
  query_all = "SELECT regionName, dataDate, MinT, MaxT FROM TemperatureForecasts"
  df_all = pd.read_sql_query(query_all, conn)
  region_names = df_all["regionName"].unique()
  ```
- **可能影響及成立條件**：
  - *成立條件*：SQLite 資料表未啟用 `STRICT` 模式（允許於 `INTEGER` 欄位存入文字或 `NULL`），當外部匯入異常產生缺漏值、字串溫度（如 `"22"`）、超界數值（如 `500°C`）或 **`MinT > MaxT`（最低溫高於最高溫）** 之矛盾資料時。
  - *可能影響*：應用程式無任何驗證即直接繪圖展示，破壞氣象預報資料完整性（Integrity），甚至導致 Plotly 繪圖型態錯誤中斷服務。
- **修補建議及修補範例**：實作獨立純函式模組 `validator.py`（`validate_forecast_record`），強制檢核必填非空（`R01`）、9 大地區白名單與日期／有限實數型態（`R02`）、`-20°C ~ 50°C` 合理範圍（`R03`）與 `MinT <= MaxT` 順序一致性（`R04`）：
  ```python
  if not (-20.0 <= min_t <= 50.0) or not (-20.0 <= max_t <= 50.0):
      return False, "ERR_R03_TEMP_RANGE: 溫度數值超出合理範圍 (-20~50°C)"
  if min_t > max_t:
      return False, "ERR_R04_TEMP_ORDER: 最低溫不得高於最高溫"
  ```
- **驗證方法**：使用固定合成樣本 `lab-notes/fixture.json` 執行 `python3 -m unittest test_validator.py -v`（案例 `T01–T08`），並對本地 `data.db` 18 筆真實預報紀錄執行相容性測試（確認 18/18 合規通過）。
- **判斷信心程度**：`High`（高）

---

### 【F-03】資料庫連線未採唯讀最小權限，且缺乏錯誤資訊最小化與安全日誌
- **Finding ID**：`F-03`
- **風險等級**：`Low`（低風險）
- **CWE / OWASP 分類**：`CWE-250 (Execution with Unnecessary Privileges)`、`CWE-209 (Generation of Error Message Containing Sensitive Information)`、`CWE-404 (Improper Resource Shutdown)` ｜ `OWASP A05:2021` & `A09:2021`
- **檔案路徑及行號**：`app.py` 第 `59–61` 行 及 第 `149` 行
- **原始碼證據**（`commit 9e99aae`）：
  ```python
  # app.py 第 59-61 行
  conn = sqlite3.connect("data.db")
  query_all = "SELECT regionName, dataDate, MinT, MaxT FROM TemperatureForecasts"
  df_all = pd.read_sql_query(query_all, conn)
  # ... 中間約 85 行 UI 邏輯 ...
  # app.py 第 149 行
  conn.close()
  ```
- **可能影響及成立條件**：
  - *成立條件*：`data.db` 檔案不存在、權限異常或資料表損毀時。
  - *可能影響*：(1) `sqlite3.connect("data.db")` 預設具寫入與自動建檔權限，缺檔時會誤建 0-byte 空檔案再觸發查詢崩潰；(2) 中途發生例外將無法執行第 149 行 `conn.close()`；(3) 未攔截例外會向前端洩露內部例外結構，且缺乏內部安全事件紀錄。
- **修補建議及修補範例**：改用 SQLite URI 唯讀模式（`?mode=ro`）搭配 `try...except...finally`；公開訊息僅顯示事件代碼，錯誤類別寫入內部 `logger`：
  ```python
  db_uri = f"{target.resolve().as_uri()}?mode=ro"
  conn = sqlite3.connect(db_uri, uri=True)
  try:
      raw_df = pd.read_sql_query(query_all, conn)
  except (sqlite3.Error, pd.errors.DatabaseError) as exc:
      logger.error("ERR-DB-002: Database query failed (%s)", type(exc).__name__)
      st.error("氣象資料讀取異常，請稍後再試（事件代碼：ERR-DB-002）。")
      st.stop()
  finally:
      if conn is not None:
          conn.close()
  ```
- **驗證方法**：開啟 `?mode=ro` 連線並嘗試執行 `DELETE FROM TemperatureForecasts`，驗證 SQLite 核心拋出 `OperationalError: attempt to write a readonly database` 強制阻擋寫入。
- **判斷信心程度**：`High`（高）

---

### 【F-04】版本控制缺少 `.gitignore` 與敏感金鑰設定範本
- **Finding ID**：`F-04`
- **風險等級**：`Low`（低風險）
- **CWE / OWASP 分類**：`CWE-540 (Inclusion of Sensitive Information in Source Code)` ｜ `OWASP A05:2021 - Security Misconfiguration`
- **檔案路徑及行號**：專案根目錄（缺少 `.gitignore`、`.env.example`）；對照 `README.md` 第 `7` 行
- **原始碼證據**（`commit 9e99aae`）：
  ```text
  # 基準版根目錄檔案清單（無 .gitignore）
  app.py  data.db  README.md  requirements.txt  thumbnail.png
  ```
- **可能影響及成立條件**：
  - *成立條件*：`README.md` 第 7 行載明資料介接自中央氣象署（CWA）API；當開發者後續新增自動擷取腳本並於本機建立 `.env` 或 `.streamlit/secrets.toml` 存放 `CWA_API_KEY` 時。
  - *可能影響*：執行 `git add .` 極易將真實金鑰誤推至公開 GitHub Repo，造成 API 授權碼外洩與額度盜用。
- **修補建議及修補範例**：新增 `.gitignore` 排除 `.env*`、`.streamlit/secrets.toml`、虛擬環境與暫存檔，並新增僅含假值佔位符之 `.env.example`（`CWA_API_KEY=YOUR_API_KEY_HERE`）。
- **驗證方法**：檢查 `git status` 與檔案內容，確認敏感路徑已被 Git 忽略且儲存庫無任何真實憑證。
- **判斷信心程度**：`High`（高）

---

### 【F-05】每次前端互動重複開啟資料庫全表查詢，缺乏資料快取機制
- **Finding ID**：`F-05`
- **風險等級**：`Low`（低風險）
- **CWE / OWASP 分類**：`CWE-400 (Uncontrolled Resource Consumption)` ｜ `OWASP A04:2021 - Insecure Design`
- **檔案路徑及行號**：`app.py` 第 `59–61` 行、`80` 行、`113–121` 行
- **原始碼證據**（`commit 9e99aae`）：
  ```python
  # app.py 第 59-61 行（位於頂層全域腳本，每次互動重跑皆重新執行磁碟連線與查詢）
  conn = sqlite3.connect("data.db")
  query_all = "SELECT regionName, dataDate, MinT, MaxT FROM TemperatureForecasts"
  df_all = pd.read_sql_query(query_all, conn)
  ```
- **可能影響及成立條件**：
  - *成立條件*：Streamlit 於使用者每次點擊地圖或切換下拉選單時均會從第 1 行重新執行腳本；若遭遇自動化腳本高頻互動或多人同時點擊。
  - *可能影響*：無快取保護下每次重繪皆觸發重複的檔案 I/O 與 SQLite 查詢，增加伺服器 I/O 負載與資源耗盡（DoS）風險。
- **修補建議及修補範例**：將資料載入與契約驗證函式加上 `@st.cache_data(ttl=600, show_spinner=False)` 快取裝飾器，降低重複磁碟讀取：
  ```python
  @st.cache_data(ttl=600, show_spinner=False)
  def load_validated_forecasts(db_path: str = "data.db") -> pd.DataFrame:
      ...
  ```
- **驗證方法**：檢視 `app.py` 確認裝飾器設定正確，並執行 `Bandit 1.9.4` 複掃確認無告警。
- **判斷信心程度**：`High`（高）

---

### 【F-06】第三方相依套件未鎖定精確版本號（供應鏈版本漂移風險）
- **Finding ID**：`F-06`
- **風險等級**：`Informational`（資訊提醒）
- **CWE / OWASP 分類**：`CWE-1104 (Use of Unmaintained / Unpinned Third Party Components)` ｜ `OWASP A06:2021 - Vulnerable and Outdated Components`
- **檔案路徑及行號**：`requirements.txt` 第 `1–5` 行
- **原始碼證據**（`commit 9e99aae`）：
  ```text
  streamlit
  pandas
  plotly
  folium
  streamlit-folium
  ```
- **可能影響及成立條件**：
  - *成立條件*：於不同時間點重新建置環境或部署至雲端平台時。
  - *可能影響*：雖目前 `pip-audit 2.10.1` 檢測解析版本為 **0 已知 CVE**，但未鎖定精確版本號（如 `==x.y.z`）將導致未來部署版本不可重現，或意外拉取含相容性／安全瑕疵之新版套件。
- **修補建議及修補範例**：於正式生產環境使用 `pip freeze` 或 `pip-compile` 鎖定經 `pip-audit` 驗證通過之精確版本號（如 `streamlit==1.40.2`），並納入定期自動化 SCA 檢查。
- **驗證方法**：以 `pip-audit -r requirements.txt` 定期稽核（本次保留原部署清單以避免影響雲端展示相容性，列為持續改善建議）。
- **判斷信心程度**：`High`（高）

---

## 第四階段：統計、修補優先順序、未測試清單與驗證成果

### 4.1 安全問題統計表

| 風險等級 (Severity) | 發現數量 | Finding IDs | Step 3 修補狀態 |
| :--- | :---: | :--- | :--- |
| **Critical（嚴重）** | `0` | — | — |
| **High（高風險）** | `0` | — | — |
| **Medium（中風險）** | `2` | `F-01`, `F-02` | **2 項皆已修補並通過驗證** |
| **Low（低風險）** | `3` | `F-03`, `F-04`, `F-05` | **3 項皆已修補並通過驗證** |
| **Informational（資訊）** | `1` | `F-06` | 已執行 `pip-audit`（0 CVE）並提供鎖版規範建議 |
| **總計** | **`6`** | `F-01` ~ `F-06` | **5 項程式碼／版控已修補 + 1 項供應鏈建議** |

### 4.2 修補優先順序規劃

| 優先級 | Finding ID | 修補項目 | 排序理由 |
| :---: | :---: | :--- | :--- |
| **P1（最高優先）** | `F-01` | `app.py` 動態 HTML 輸出全面套用 `html.escape()` | 直接消除 `unsafe_allow_html=True` 與 Folium Popup 之前端 XSS 注入執行面 |
| **P1（最高優先）** | `F-02` | 建立 `validator.py` 氣象資料契約與 `T01–T08` 單元測試 | 確保跨信任邊界資料之必填、白名單、範圍與 `MinT <= MaxT` 商業邏輯完整性 |
| **P2（次高優先）** | `F-03` | SQLite 改用 `?mode=ro` URI 唯讀連線與錯誤資訊最小化 | 落實最小權限原則、確保連線關閉並防止系統內部 Traceback 外洩 |
| **P3（中優先）** | `F-04`, `F-05` | 補齊 `.gitignore` / `.env.example` 及 `@st.cache_data` 快取 | 預防未來 `CWA_API_KEY` 誤入公開版控，並降低高頻互動重複磁碟 I/O |
| **P4（持續維護）** | `F-06` | 部署環境鎖定 `requirements.txt` 套件版本並定期跑 `pip-audit` | 強化長期軟體供應鏈可重現性 |

### 4.3 尚未測試的項目（明確標記 `NOT TESTED`）

依安全審查誠實揭露原則，下列超出本機靜態原始碼範圍之項目一律標記為 **`NOT TESTED`**：

| 項目編號 | 尚未測試項目 | 狀態標記 | 未測試原因與邊界說明 |
| :---: | :--- | :---: | :--- |
| **NT-01** | 線上部署實例（`https://1014weatherpage-...streamlit.app/`）動態滲透與弱點掃描（DAST） | **`NOT TESTED`** | 遵守授權邊界與課程規範，嚴禁對第三方託管平台（Streamlit Community Cloud）發動未授權網路測試 |
| **NT-02** | 雲端平台層 HTTP 安全標頭（CSP、HSTS、X-Frame-Options）與網路層 Rate Limiting / WAF | **`NOT TESTED`** | 屬雲端反向代理與託管基礎設施執行期設定，無法由本機 Python 原始碼靜態推論 |
| **NT-03** | 中央氣象署（CWA）API 離線資料擷取與匯入（ETL）腳本安全性 | **`NOT TESTED`** | 基準版儲存庫僅含匯入後之 `data.db`，未包含上游 ETL 原始碼（待取得該腳本後方可審查其 TLS 驗證與 Timeout 設定） |
| **NT-04** | 瀏覽器端載入外部 OpenStreetMap 圖磚與 Leaflet 第三方 CDN 資源之執行期完整性（SRI） | **`NOT TESTED`** | 本次僅進行靜態程式碼審查，未啟動瀏覽器攔截外部網路封包 |

### 4.4 Step 3 實際修補後複掃與單元測試驗證摘要（RE-SCAN & VERIFY）

- **Bandit 1.9.4 修補後複掃（[`bandit-after.txt`](bandit-after.txt)）**：掃描 `app.py`、`validator.py`、`test_validator.py` 共 **308 行有效程式碼**，結果為 **0 筆告警**（Low/Med/High = 0）。
- **單元測試驗證（[`test-evidence.md`](test-evidence.md) / [`unittest-output.txt`](unittest-output.txt)）**：執行固定合成樣本 `T01–T08` 共 8 項邊界、型態、跨欄位矛盾與 XSS 標籤攔截測試，**8/8 全數 `OK` (PASS)**。
- **唯讀最小權限與既有資料相容性實測**：本地 `data.db` 全數 18 筆預報紀錄 **18/18 通過資料契約**；嘗試對 `?mode=ro` 連線執行寫入操作成功觸發 `OperationalError: attempt to write a readonly database` 強制攔截。
