# 氣象網站安全評估與修補總結報告 (`final-security-report.md`)

- **作業項目**：人工智慧與資安 HW3 — 氣象網站弱點掃描與安全修補報告
- **原始專案（HW1）**：`https://github.com/sudi811/1014_WeatherPage`
- **作業獨立副本（HW3）**：`https://github.com/sudi811/1014_WeatherPage_for-HW3`（基準版本：`commit 9e99aae`）
- **線上展示網址（僅列架構背景，未對外執行探測）**：`https://1014weatherpage-qwymqshg45fatz9vprv8ap.streamlit.app/`
- **測試與驗證環境**：WSL Kali Linux（Python 3.14.7、`Bandit 1.9.4`、`pip-audit 2.10.1`、`unittest`）

---

## 一、五階段 AI-assisted Secure SDLC 閉環總覽

本次作業依循課程白皮書之 **SCAN → PROPOSE → FIX → RE-SCAN → VERIFY** 五階段安全開發閉環執行，所有證據皆保存於 `lab-notes/` 目錄：

| 階段 | 執行內容摘要 | 產出與證據檔案 | 狀態判定 |
| :--- | :--- | :--- | :---: |
| **1. SCAN**<br>弱點掃描與人工審查 | 1. Kali `Bandit 1.9.4` 掃描 `app.py`（135 行有效程式碼）：0 告警。<br>2. Kali `pip-audit 2.10.1` 掃描 `requirements.txt`：0 已知 CVE。<br>3. 人工安全審查發現 **4 項邏輯與架構防禦缺口（F01~F04）**。 | `bandit-before.txt`<br>`pip-audit-before.txt`<br>`sast-review.md` | **完成** |
| **2. PROPOSE**<br>安全需求與最小計畫 | 依 CIA、最小權限、秘密保護訂定 `SR-01~SR-06` 與資料契約 `R01~R05`；先提交計畫經人工審查決議後才動手修改。 | `scope.md`, `architecture.md`<br>`data-contract.md`<br>`security-plan.md`, `review.md` | **PASS（人工核准）** |
| **3. FIX**<br>最小防禦修補 | 1. `app.py`：動態 HTML 輸出全面加上 `html.escape()`、SQLite 改用 `?mode=ro` URI 唯讀連線與事件代碼錯誤最小化、接入資料契約過濾。<br>2. 新增純函式 `validator.py` 與 `test_validator.py`。<br>3. 新增 `.gitignore` 與 `.env.example`。 | `app.py` (+59/-12 行)<br>`validator.py`<br>`test_validator.py`<br>`diff-review.md` | **完成** |
| **4. RE-SCAN**<br>修補後靜態複掃 | 重新以 `Bandit 1.9.4` 掃描全專案 3 個 `.py` 檔（共 307 行有效程式碼）及 `pip-audit 2.10.1` 複查套件，確認 **0 告警、未引入新弱點**。 | `bandit-after.txt`<br>`pip-audit-after.txt` | **PASS** |
| **5. VERIFY**<br>功能與安全單元測試 | 1. 執行固定合成樣本 `T01~T08` 單元測試（8/8 OK）。<br>2. 驗證現有 `data.db` 18 筆資料 100% 通過契約且唯讀連線成功阻擋寫入。 | `fixture.json`<br>`unittest-output.txt`<br>`test-evidence.md` | **PASS** |

---

## 二、發現之防禦缺口與修補前後對照

| 編號 | 問題類別 | 修補前狀態（`commit 9e99aae`） | 修補後防禦控制 | 驗證結果 |
| :---: | :--- | :--- | :--- | :---: |
| **F01** | HTML Injection / XSS 防護 | `selected_region` 與預報欄位未跳脫直接拼入 `unsafe_allow_html=True` 及 Folium `popup_html` | 全面套用 `html.escape()` 輸出編碼，並由白名單驗證阻擋異常地區字串 | **已修補並驗證**<br>(`T08` + Diff) |
| **F02** | 氣象資料契約與完整性 | 直接信任 SQLite 查詢結果，未檢查缺欄位、字串型態或 `MinT > MaxT` 矛盾 | 新增 `validator.py` 純函式檢查 `R01~R04`，不合規紀錄予以攔截並記錄內部警告 | **已修補並驗證**<br>(`T01~T07` PASS) |
| **F03** | 最小權限與錯誤資訊最小化 | `sqlite3.connect("data.db")` 預設可讀寫且無 `try/finally`；異常直接暴露內部細節 | 改用 `?mode=ro` URI 唯讀連線、`finally` 確保關閉，前端僅回傳簡短事件代碼（`ERR-DB-001/002`） | **已修補並驗證**<br>(唯讀攔截實測) |
| **F04** | 秘密管理與版控衛生 | 無 `.gitignore` 與 `.env.example`；`requirements.txt` 未鎖定精確版本號 | 新增 `.gitignore`（排除 `.env`、`secrets.toml` 等）與 `.env.example` 佔位範本；版本鎖定議題列為部署限制 | **已補強版控**<br>(部署端列限制) |

---

## 三、實驗限制、待確認事項與剩餘風險（反思與誠實揭露）

1. **為何 SAST 0 告警不等於系統已完全安全？**
   - `Bandit` 屬於語法與已知危險 API 規則型掃描工具，能有效確認無 `eval()`、`shell=True` 或硬編碼密碼，但無法自動理解 Streamlit `unsafe_allow_html=True` 的上下文風險，也無法判斷「最低溫不可高於最高溫」等業務資料契約。因此必須結合**工具掃描 + 人工規格審查 + 單元測試**才能形成完整證據鏈。
2. **RE-SCAN 與 VERIFY 的互補角色**：
   - `RE-SCAN`（Bandit 複掃 307 行 0 告警）確認修補與新增的驗證程式碼**沒有引入新的靜態安全告警**；`VERIFY`（`T01~T08` 單元測試與 18 筆資料實測）則證明防禦控制**確實按資料契約運作且未破壞原有正常資料讀取**。
3. **未納入測試範圍與剩餘風險（Out-of-Scope / HOLD）**：
   - **線上部署環境未納入**：依課程安全規範，未對 `streamlit.app` 線上實例進行外部探測，雲端平台層之 HTTPS Header、速率限制（Rate Limiting）與容器設定不在此報告保證範圍內。
   - **離線資料匯入（ETL）鏈路待確認**：本專案僅含本地 `data.db` 與展示端 `app.py`，未包含向 CWA API 抓取資料之腳本；未來若整合自動化 ETL，應於匯入寫入資料庫前同樣套用 `validator.py` 並透過環境變數管理 `CWA_API_KEY`。
   - **相依套件版本鎖定建議**：目前 `requirements.txt` 為未鎖版本名稱，`pip-audit` 僅代表掃描當下解析版本無已知 CVE；正式環境建議補充 `requirements.lock` 或固定版本號以提升供應鏈可重現性。
