# 程式碼變更（Diff）審查與需求追溯矩陣 (`diff-review.md`)

## 1. 檔案變更清單與目的

| 檔案路徑 | 變更類型 | 變更目的與最小範圍說明 |
| :--- | :---: | :--- |
| `app.py` | 修改（+59 / -12 行） | 1. 改用 `load_validated_forecasts()` 以 SQLite URI `?mode=ro` 唯讀模式載入資料並確保 `finally` 關閉連線。<br>2. 資料庫例外改以事件代碼（`ERR-DB-001/002`）提示使用者，避免內部細節外洩。<br>3. 接入 `validate_forecast_record()` 過濾不合規資料列。<br>4. 對拼入 `popup_html` 與 `unsafe_allow_html=True` 之動態變數全面套用 `html.escape()`。<br>*(未更動任何 CSS 配色、版面配置或圖表呈現功能)* |
| `validator.py` | 新增 | 獨立純函式氣象資料契約驗證模組（實作 `R01~R05` 規則，無外部 I/O 副作用）。 |
| `test_validator.py` | 新增 | 讀取 `lab-notes/fixture.json` 執行 `T01~T08` 獨立單元測試。 |
| `.gitignore` | 新增 | 排除 `.env`、`.streamlit/secrets.toml`、虛擬環境與暫存檔，防止未來秘密誤入版控。 |
| `.env.example` | 新增 | 提供不含真實金鑰之 `CWA_API_KEY=YOUR_API_KEY_HERE` 安全設定範本。 |

## 2. 需求追溯矩陣（需求 → 程式碼 → 測試／驗證證據）

| 規則 / 需求 ID | 控制要求 | 實作檔案與函式 | 驗證證據 | 審查狀態 |
| :---: | :--- | :--- | :--- | :---: |
| **R01** (`SR-02`) | 必填欄位非空檢查 | `validator.py` (`validate_forecast_record`) | 單元測試 `T06`（缺 `regionName` 拒絕） | **PASS** |
| **R02** (`SR-01/02`) | 地區白名單、日期格式與有限數值型態 | `validator.py` (`_is_valid_number`, `_is_valid_iso_date`) | 單元測試 `T07`（文字溫度拒絕）、`T08`（XSS 標籤地區拒絕） | **PASS** |
| **R03** (`SR-02`) | 合理氣溫範圍（`-20°C ~ 50°C`） | `validator.py` (`TEMP_MIN_LIMIT`, `TEMP_MAX_LIMIT`) | 單元測試 `T02`（下界接受）、`T03`（上界接受）、`T04`（51°C 拒絕） | **PASS** |
| **R04** (`SR-02`) | 跨欄位高低溫一致性（`MinT <= MaxT`） | `validator.py` (`min_t > max_t`) | 單元測試 `T01`（正常接受）、`T05`（`MinT=28 > MaxT=22` 拒絕） | **PASS** |
| **R05** (`SR-04`) | 錯誤資訊最小化 | `validator.py` + `app.py` (`load_validated_forecasts`) | Diff 審查（公開事件代碼 vs. 內部 logger 分離） | **PASS** |
| **SR-01** | HTML 輸出編碼防注入 | `app.py` (`html.escape`) | Diff 審查 + Bandit 複掃 0 告警 | **PASS** |
| **SR-03** | SQLite URI 唯讀最小權限 | `app.py` (`?mode=ro`, `uri=True`) | 唯讀寫入攔截實測（`attempt to write a readonly database`） | **PASS** |
| **SR-05** | 秘密保護與版控忽略規則 | `.gitignore`, `.env.example` | 檔案檢視確認僅含佔位符且無真實秘密 | **PASS** |

## 3. 未覆蓋範圍與副作用檢查
- **副作用檢查**：以真實 `data.db` 全數 18 筆紀錄通過 `validate_forecast_record` 實測（18/18 通過），確認原有 9 大地區地圖與折線圖資料無任何誤殺或退化。
- **未覆蓋項目**：Streamlit UI 互動端對端瀏覽器自動化測試與線上雲端部署設定未納入本機單元測試，已於最終報告誠實標註。
