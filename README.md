# 🗺️ 台灣區域天氣預報互動式地圖

### 🔗 網頁即時預覽 (Live App)
👉 **[https://1014weatherpage-qwymqshg45fatz9vprv8ap.streamlit.app/](https://1014weatherpage-qwymqshg45fatz9vprv8ap.streamlit.app/)**
---

這是一個使用 **Streamlit**、**SQLite** 以及 **Folium (Leaflet)** 地圖技術打造的台灣一週氣溫預報互動式網頁 App。本專案資料介接自中央氣象署 (CWA) 開放資料 API。

### 📸 網頁畫面預覽
![網頁截圖](thumbnail.png)

---

## 🛡️ HW3 資安弱點掃描與安全修補報告（OWASP Top 10 & Secure SDLC）

![一頁式中文安全掃描資訊圖表](lab-notes/security-infographic.png)

- 📕 **完整 PDF 正式報告**：[`lab-notes/HW3_氣象網站安全掃描與修補報告.pdf`](lab-notes/HW3_氣象網站安全掃描與修補報告.pdf)
- 📄 **完整 Markdown 報告（四階段 + F-01~F-06 九大欄位 + NOT TESTED 清單）**：[`lab-notes/final-security-report.md`](lab-notes/final-security-report.md)

本儲存庫為 HW1 氣象網站之 **HW3 資安檢測與防禦加固獨立作業副本**（唯讀審查基準版本：`commit 9e99aae`），依循 **OWASP Top 10 (2021)** 與課程白皮書 **SCAN → PROPOSE → FIX → RE-SCAN → VERIFY** 五階段安全開發閉環完成：

1. **弱點掃描（WSL Kali Linux）**：
   - **SAST 靜態分析（`Bandit 1.9.4`）**：修補前（135 行）與修補後（全專案 307 行）均為 **0 告警**（見 [`lab-notes/bandit-before.txt`](lab-notes/bandit-before.txt)、[`lab-notes/bandit-after.txt`](lab-notes/bandit-after.txt)）。
   - **SCA 相依套件檢查（`pip-audit 2.10.1`）**：**0 已知 CVE 弱點**（見 [`lab-notes/pip-audit-before.txt`](lab-notes/pip-audit-before.txt)、[`lab-notes/pip-audit-after.txt`](lab-notes/pip-audit-after.txt)）。
2. **人工防禦審查與最小安全加固**：
   - **防範 HTML/XSS 注入**：針對 `app.py` 動態拼入 `unsafe_allow_html=True` 與 Folium Popup 之欄位全面補上 `html.escape()`。
   - **氣象資料契約驗證**：新增純函式模組 [`validator.py`](validator.py) 與固定合成樣本單元測試 [`test_validator.py`](test_validator.py)（`T01–T08` 全數 `PASS`）。
   - **最小權限與錯誤資訊最小化**：SQLite 改採 URI 唯讀模式（`?mode=ro`）並以事件代碼取代內部例外細節暴露。
   - **秘密與版控防護**：補齊 [`.gitignore`](.gitignore) 與 [`.env.example`](.env.example) 安全設定範本。
3. **完整審查與驗收文件目錄（[`lab-notes/`](lab-notes/)）**：
   - 📄 **總結修補報告**：[`lab-notes/final-security-report.md`](lab-notes/final-security-report.md)
   - 📐 架構與信任邊界：[`lab-notes/architecture.md`](lab-notes/architecture.md) ｜ 實驗範圍：[`lab-notes/scope.md`](lab-notes/scope.md)
   - 📋 安全需求與資料契約：[`lab-notes/security-plan.md`](lab-notes/security-plan.md) ｜ [`lab-notes/data-contract.md`](lab-notes/data-contract.md)
   - 🔍 掃描判讀、人工決議與 Diff 追溯：[`lab-notes/sast-review.md`](lab-notes/sast-review.md) ｜ [`lab-notes/review.md`](lab-notes/review.md) ｜ [`lab-notes/diff-review.md`](lab-notes/diff-review.md)
   - ✅ 單元測試與唯讀驗證證據：[`lab-notes/test-evidence.md`](lab-notes/test-evidence.md)
