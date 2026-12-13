"""氣象預報資料契約驗證模組（純函式設計，無外部副作用）。

對應安全需求：
- R01 必填欄位檢查：regionName, dataDate, MinT, MaxT 均須存在且非空。
- R02 型態與格式檢查：地區須屬合法白名單、日期須符合 YYYY-MM-DD、溫度須為有限實數（排除字串與布林值）。
- R03 數值合理範圍檢查：台灣地面氣溫預報合理範圍限定為 -20°C ~ 50°C（含端點）。
- R04 跨欄位一致性檢查：最低溫 MinT 不得高於最高溫 MaxT（MinT <= MaxT）。
- R05 錯誤資訊最小化：僅回傳固定規則代碼與簡短說明，不揭露系統內部結構或原始例外。
"""

from datetime import date
import math
import numbers
from typing import Any, Mapping, Tuple

REQUIRED_FIELDS: Tuple[str, ...] = ("regionName", "dataDate", "MinT", "MaxT")

ALLOWED_REGIONS = frozenset({
    "北部地區",
    "中部地區",
    "南部地區",
    "東北部地區",
    "東部地區",
    "東南部地區",
    "澎湖地區",
    "金門地區",
    "馬祖地區",
})

TEMP_MIN_LIMIT: float = -20.0
TEMP_MAX_LIMIT: float = 50.0


def _is_valid_number(value: Any) -> bool:
    """檢查值是否為有限數值，明確排除 bool（因 Python 中 bool 為 int 子類別）與字串。"""
    if isinstance(value, bool):
        return False
    if not isinstance(value, numbers.Real):
        return False
    return math.isfinite(float(value))


def _is_valid_iso_date(value: Any) -> bool:
    """檢查日期是否為非空字串且符合 YYYY-MM-DD 標準格式。"""
    if not isinstance(value, str) or len(value) != 10:
        return False
    try:
        date.fromisoformat(value)
        return True
    except ValueError:
        return False


def validate_forecast_record(record: Mapping[str, Any]) -> Tuple[bool, str]:
    """依資料契約驗證單筆氣象預報紀錄，回傳 (是否通過, 簡短代碼與原因)。"""
    if not isinstance(record, Mapping):
        return False, "ERR_R02_INVALID_CONTAINER: 資料格式須為鍵值映射"

    # R01: 必填欄位檢查
    for field in REQUIRED_FIELDS:
        if field not in record or record[field] is None:
            return False, f"ERR_R01_MISSING_FIELD: 缺少必要欄位 {field}"
        if isinstance(record[field], str) and not record[field].strip():
            return False, f"ERR_R01_EMPTY_FIELD: 必要欄位 {field} 不可為空白"

    # R02: 地區白名單與日期、溫度型態檢查
    region = record["regionName"]
    if not isinstance(region, str) or region not in ALLOWED_REGIONS:
        return False, "ERR_R02_INVALID_REGION: 地區名稱不在允許白名單內"

    if not _is_valid_iso_date(record["dataDate"]):
        return False, "ERR_R02_INVALID_DATE: 日期格式須為 YYYY-MM-DD"

    min_raw = record["MinT"]
    max_raw = record["MaxT"]
    if not _is_valid_number(min_raw) or not _is_valid_number(max_raw):
        return False, "ERR_R02_INVALID_TYPE: 溫度欄位須為有限數值"

    min_t = float(min_raw)
    max_t = float(max_raw)

    # R03: 氣溫合理上下界檢查 (-20°C <= T <= 50°C)
    if not (TEMP_MIN_LIMIT <= min_t <= TEMP_MAX_LIMIT) or not (
        TEMP_MIN_LIMIT <= max_t <= TEMP_MAX_LIMIT
    ):
        return False, "ERR_R03_TEMP_RANGE: 溫度數值超出合理範圍 (-20~50°C)"

    # R04: 跨欄位溫度順序一致性檢查 (MinT <= MaxT)
    if min_t > max_t:
        return False, "ERR_R04_TEMP_ORDER: 最低溫不得高於最高溫"

    return True, "OK"
