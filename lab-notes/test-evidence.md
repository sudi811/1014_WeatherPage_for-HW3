# 安全單元測試與驗證證據紀錄 (`test-evidence.md`)

## 1. 固定合成資料測試矩陣（`T01–T08`）

基準樣本來源：`lab-notes/fixture.json`（`{"regionName": "中部地區", "dataDate": "2026-11-23", "MinT": 22, "MaxT": 28}`，標記 `synthetic: true`）。

| 案例編號 | 對應需求 | 單一變動輸入條件 | 預期結果 | 實際執行結果 | 驗收判定 |
| :---: | :---: | :--- | :---: | :--- | :---: |
| **T01** | `R01~R04` | 原始合法合成樣本（無修改） | 接受 (`True, "OK"`) | `True, "OK"` | **PASS** |
| **T02** | `R03` 下界 | `MinT = -20`（合理氣溫下界端點） | 接受 (`True, "OK"`) | `True, "OK"` | **PASS** |
| **T03** | `R03` 上界 | `MaxT = 50`（合理氣溫上界端點） | 接受 (`True, "OK"`) | `True, "OK"` | **PASS** |
| **T04** | `R03` 範圍 | `MaxT = 51`（超出合理上界） | 拒絕 (`ERR_R03_TEMP_RANGE`) | `False, "ERR_R03_TEMP_RANGE..."` | **PASS** |
| **T05** | `R04` 一致性 | `MinT = 28, MaxT = 22`（最低溫高於最高溫） | 拒絕 (`ERR_R04_TEMP_ORDER`) | `False, "ERR_R04_TEMP_ORDER..."` | **PASS** |
| **T06** | `R01` 必填 | 移除 `regionName` 欄位 | 拒絕 (`ERR_R01_MISSING_FIELD`) | `False, "ERR_R01_MISSING_FIELD..."` | **PASS** |
| **T07** | `R02` 型態 | `MinT = "22"`（文字字串取代數值） | 拒絕 (`ERR_R02_INVALID_TYPE`) | `False, "ERR_R02_INVALID_TYPE..."` | **PASS** |
| **T08** | `R02` / `SR-01` | `regionName = "<script>alert(1)</script>"` | 拒絕 (`ERR_R02_INVALID_REGION`) | `False, "ERR_R02_INVALID_REGION..."` | **PASS** |

> 註：拒絕不合法測試資料（`T04~T08`）本身即為防禦控制之預期正確行為，因此測試斷言相符判定為 **PASS**。

## 2. 單元測試原始輸出（`lab-notes/unittest-output.txt`）

```text
test_T01_valid_baseline_fixture (test_validator.TestWeatherValidator.test_T01_valid_baseline_fixture)
T01: 原始合法合成樣本 -> 預期接受 (R01-R04)。 ... ok
test_T02_lower_boundary_temperature (test_validator.TestWeatherValidator.test_T02_lower_boundary_temperature)
T02: 最低溫等於合理下界 -20°C -> 預期接受 (R03 下界)。 ... ok
test_T03_upper_boundary_temperature (test_validator.TestWeatherValidator.test_T03_upper_boundary_temperature)
T03: 最高溫等於合理上界 50°C -> 預期接受 (R03 上界)。 ... ok
test_T04_out_of_range_temperature (test_validator.TestWeatherValidator.test_T04_out_of_range_temperature)
T04: 最高溫 51°C 超出合理上界 -> 預期拒絕 (R03 數值範圍)。 ... ok
test_T05_min_temp_greater_than_max_temp (test_validator.TestWeatherValidator.test_T05_min_temp_greater_than_max_temp)
T05: MinT=28 > MaxT=22 跨欄位矛盾 -> 預期拒絕 (R04 溫度一致性)。 ... ok
test_T06_missing_required_region_name (test_validator.TestWeatherValidator.test_T06_missing_required_region_name)
T06: 缺少必要欄位 regionName -> 預期拒絕 (R01 必填檢查)。 ... ok
test_T07_string_temperature_type_mismatch (test_validator.TestWeatherValidator.test_T07_string_temperature_type_mismatch)
T07: MinT 為字串 '22' 型態不符 -> 預期拒絕 (R02 型態檢查)。 ... ok
test_T08_malicious_html_region_rejected (test_validator.TestWeatherValidator.test_T08_malicious_html_region_rejected)
T08: regionName 含惡意 HTML/XSS 標籤不在白名單 -> 預期拒絕 (R02 白名單與防注入)。 ... ok

----------------------------------------------------------------------
Ran 8 tests in 0.084s

OK
```

## 3. SQLite 唯讀最小權限與本地資料相容性實測

```text
Total rows in data.db: 18, Passed contract: 18
Read-only enforcement confirmed: attempt to write a readonly database
```
- **既有功能不退化證明**：本地 `data.db` 共 18 筆區域預報資料全數通過新資料契約（18/18 通過）。
- **最小權限證明**：透過 URI `?mode=ro` 開啟連線後，嘗試執行寫入／刪除操作即由 SQLite 核心強制拒絕（`attempt to write a readonly database`）。
