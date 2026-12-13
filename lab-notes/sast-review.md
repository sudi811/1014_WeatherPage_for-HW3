# SAST 與 SCA 弱點掃描報告判讀 (`sast-review.md`)

## 1. Kali 工具掃描摘要（修補前 vs. 修補後）

| 掃描工具與版本 | 檢查類型 | 修補前（`commit 9e99aae`） | 修補後（含加固後全模組） | 原始證據檔案 |
| :--- | :--- | :--- | :--- | :--- |
| **Bandit 1.9.4**<br>(Kali / Python 3.14.7) | SAST（Python 靜態安全規則） | 掃描 `app.py`（135 行有效程式碼）：<br>**0 筆告警**（Low/Med/High = 0） | 掃描 `app.py`, `validator.py`, `test_validator.py`（307 行有效程式碼）：<br>**0 筆告警**（Low/Med/High = 0） | `bandit-before.txt`<br>`bandit-after.txt` |
| **pip-audit 2.10.1**<br>(Kali Python venv) | SCA（相依套件已知 CVE 弱點） | 依 `requirements.txt` 解析套件：<br>**No known vulnerabilities found** | 依 `requirements.txt` 解析套件：<br>**No known vulnerabilities found** | `pip-audit-before.txt`<br>`pip-audit-after.txt` |

## 2. 深度判讀：為何「工具 0 告警」仍需人工防禦審查？

依課程白皮書投影片 24 規範，工具告警不等於漏洞已證實，**「0 告警」亦不代表系統無安全風險**。逐項判讀如下：

| 編號 | 檢查面向 | 工具結果 | 人工上下文判讀狀態 | 理由與防禦改善行動 |
| :---: | :--- | :---: | :---: | :--- |
| **A01** | Python 常見危險函式（`eval`, `exec`, `shell=True`, 硬編碼密碼） | Bandit 0 告警 | **已確認安全（範圍內）** | 核對 `app.py` 全文與 Git 歷史，確認無系統指令呼叫與硬編碼 API Key。 |
| **A02** | Streamlit `unsafe_allow_html=True` 與 Folium Popup 動態字串插值 | Bandit 未偵測（漏報／規則外） | **已確認防禦缺口（F01）→ 已修補** | Bandit 內建規則主要針對 Flask/Jinja2/Django，未涵蓋 Streamlit HTML Sink；已補上 `html.escape()` 與地區白名單驗證。 |
| **A03** | 氣象資料業務完整性（必填、型態、溫度範圍、`MinT <= MaxT`） | SAST 工具無法判斷業務邏輯 | **已確認防禦缺口（F02）→ 已修補** | 規則型工具無法得知最低溫不可高於最高溫；已新增 `validator.py` 與 `T01–T08` 單元測試驗證。 |
| **A04** | SQLite 連線最小權限（唯讀）與例外錯誤最小化 | Bandit 未告警 | **已確認防禦缺口（F03）→ 已修補** | 預設 `sqlite3.connect("data.db")` 具寫入權限且無例外攔截；已改為 `?mode=ro` URI 唯讀連線與事件代碼錯誤處理。 |
| **A05** | 版控秘密防護與相依套件可重現性 | `pip-audit` 0 已知 CVE | **部分待確認／限制（F04）→ 已補強版控** | 已補齊 `.gitignore` 與 `.env.example`；惟 `requirements.txt` 未鎖定精確版本號，線上實際執行版本仍列為環境限制。 |
