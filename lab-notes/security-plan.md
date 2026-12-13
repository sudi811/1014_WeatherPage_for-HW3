# 安全需求與驗收計畫 (`security-plan.md`)

對照 CIA 資安三要素、最小權限、秘密保護與可稽核性，針對 `1014_WeatherPage_for-HW3` 訂定六項可驗收安全需求：

| 需求編號 | 安全面向 | 安全目的 | 控制規則（防禦設計） | 最低驗收條件與證據 |
| :---: | :--- | :--- | :--- | :--- |
| **SR-01** | **完整性 (Integrity)**<br>輸入與輸出防注入 | 防止資料庫字串於 `unsafe_allow_html=True` 或 Folium Popup 觸發 HTML/XSS 注入 | 所有動態拼入 HTML 之欄位（`regionName`, `dataDate`, `MinT`, `MaxT`）一律經 `html.escape()` 編碼，並搭配地區白名單限制 | `app.py` Diff 檢視 + `T08` 惡意標籤拒絕測試 PASS + Bandit 複掃 0 告警 |
| **SR-02** | **完整性 (Integrity)**<br>氣象資料契約 | 確保呈現之氣溫資料符合必填、型態、合理範圍與高低溫邏輯 | 實作純函式模組 `validator.py`（規則 `R01~R04`），於 `app.py` 讀取後逐筆驗證 | `test_validator.py` 執行 `T01~T08` 全數 PASS + 本地 `data.db` 18 筆合規驗證 |
| **SR-03** | **最小權限 (Least Privilege)** | 前端展示介面僅需查詢預報，不應具備修改或自動建立空白資料庫權限 | `sqlite3.connect` 改採 URI 唯讀模式（`?mode=ro`, `uri=True`），並於 `finally` 確保連線立即關閉 | 執行寫入測試確認觸發 `OperationalError: attempt to write a readonly database` |
| **SR-04** | **可用性 & 機密性**<br>錯誤資訊最小化 | 資料庫缺失或損毀時維持友善提示，不向使用者傾印系統內部 Traceback | 以 `try...except...finally` 攔截資料庫例外；前端僅顯示簡短訊息與事件代碼（如 `ERR-DB-001`），細節寫入內部 `logger` | `app.py` `load_validated_forecasts()` 程式碼與規則 `R05` 審查 |
| **SR-05** | **機密性 (Confidentiality)**<br>秘密與版控衛生 | 避免未來串接 CWA API 時將 `.env` 或 Streamlit `secrets.toml` 誤推上公開 GitHub | 新增 `.gitignore`（排除 `.env*`、`secrets.toml`、暫存檔）與僅含佔位文字之 `.env.example` | 檢視 `.gitignore`、`.env.example` 與 Git 歷史確認無硬編碼金鑰 |
| **SR-06** | **可稽核性 (Auditability)**<br>依賴與證據可重現 | 確保弱點掃描、變更差異與測試結果可由第三方重現核對 | 保存修補前後 `Bandit`、`pip-audit` 原始輸出、固定 `fixture.json` 與單元測試輸出紀錄 | `lab-notes/` 下完整前後對照紀錄檔與 Git Commit 追溯鏈 |
