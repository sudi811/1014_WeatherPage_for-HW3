"""氣象資料契約純函式單元測試（T01–T08 固定合成測試矩陣）。

只讀取 lab-notes/fixture.json 固定合成樣本，每次僅變動單一條件，
不連線外部 API，亦不寫入或修改正式 data.db。
"""

import json
from pathlib import Path
import unittest

from validator import validate_forecast_record

FIXTURE_PATH = Path(__file__).resolve().parent / "lab-notes" / "fixture.json"


class TestWeatherValidator(unittest.TestCase):
    """對照白皮書投影片 18–21 建立之可重現單元測試。"""

    def setUp(self) -> None:
        with FIXTURE_PATH.open("r", encoding="utf-8") as fh:
            payload = json.load(fh)
        self.base_record = dict(payload["sample_record"])

    def test_T01_valid_baseline_fixture(self) -> None:
        """T01: 原始合法合成樣本 -> 預期接受 (R01-R04)。"""
        ok, reason = validate_forecast_record(self.base_record)
        self.assertTrue(ok)
        self.assertEqual(reason, "OK")

    def test_T02_lower_boundary_temperature(self) -> None:
        """T02: 最低溫等於合理下界 -20°C -> 預期接受 (R03 下界)。"""
        case = dict(self.base_record, MinT=-20)
        ok, reason = validate_forecast_record(case)
        self.assertTrue(ok)
        self.assertEqual(reason, "OK")

    def test_T03_upper_boundary_temperature(self) -> None:
        """T03: 最高溫等於合理上界 50°C -> 預期接受 (R03 上界)。"""
        case = dict(self.base_record, MaxT=50)
        ok, reason = validate_forecast_record(case)
        self.assertTrue(ok)
        self.assertEqual(reason, "OK")

    def test_T04_out_of_range_temperature(self) -> None:
        """T04: 最高溫 51°C 超出合理上界 -> 預期拒絕 (R03 數值範圍)。"""
        case = dict(self.base_record, MaxT=51)
        ok, reason = validate_forecast_record(case)
        self.assertFalse(ok)
        self.assertIn("ERR_R03_TEMP_RANGE", reason)

    def test_T05_min_temp_greater_than_max_temp(self) -> None:
        """T05: MinT=28 > MaxT=22 跨欄位矛盾 -> 預期拒絕 (R04 溫度一致性)。"""
        case = dict(self.base_record, MinT=28, MaxT=22)
        ok, reason = validate_forecast_record(case)
        self.assertFalse(ok)
        self.assertIn("ERR_R04_TEMP_ORDER", reason)

    def test_T06_missing_required_region_name(self) -> None:
        """T06: 缺少必要欄位 regionName -> 預期拒絕 (R01 必填檢查)。"""
        case = dict(self.base_record)
        del case["regionName"]
        ok, reason = validate_forecast_record(case)
        self.assertFalse(ok)
        self.assertIn("ERR_R01_MISSING_FIELD", reason)

    def test_T07_string_temperature_type_mismatch(self) -> None:
        """T07: MinT 為字串 '22' 型態不符 -> 預期拒絕 (R02 型態檢查)。"""
        case = dict(self.base_record, MinT="22")
        ok, reason = validate_forecast_record(case)
        self.assertFalse(ok)
        self.assertIn("ERR_R02_INVALID_TYPE", reason)

    def test_T08_malicious_html_region_rejected(self) -> None:
        """T08: regionName 含惡意 HTML/XSS 標籤不在白名單 -> 預期拒絕 (R02 白名單與防注入)。"""
        case = dict(self.base_record, regionName="<script>alert(1)</script>")
        ok, reason = validate_forecast_record(case)
        self.assertFalse(ok)
        self.assertIn("ERR_R02_INVALID_REGION", reason)


if __name__ == "__main__":
    unittest.main()
