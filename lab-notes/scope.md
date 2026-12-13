# 實驗範圍、限制與責任聲明 (`scope.md`)

## 1. 專案來源與基準版本
- **原始專案（HW1）**：`https://github.com/sudi811/1014_WeatherPage`
- **作業獨立副本（HW3）**：`https://github.com/sudi811/1014_WeatherPage_for-HW3`
- **基準 Commit Hash**：`9e99aae`（`9e99aae7fd5ec77c1ad447e16e40215dd6804ca4`）
- **實驗環境**：Windows 11 + WSL Kali Linux（Python 3.14.7、`Bandit 1.9.4`、`pip-audit 2.10.1`）
- **AI 協作輔助工具**：Google Antigravity Agent（採先規劃、人工審查核准後再最小變更原則）

## 2. 允許操作範圍（In-Scope）
1. 唯讀檢視作業獨立副本內之 `README.md`、`app.py`、`requirements.txt` 與本地端 `data.db` 結構。
2. 於本機 WSL Kali 環境對副本原始碼與套件清單執行靜態安全分析（SAST：`Bandit`）與軟體組成分析（SCA：`pip-audit`）。
3. 於人工審查核准後，執行最小防禦性修補（`app.py`、`.gitignore`、`.env.example`）並新增獨立資料契約驗證模組（`validator.py`、`test_validator.py`）。
4. 於 `lab-notes/` 目錄保存固定合成測試資料（`fixture.json`）、掃描證據與安全報告。

## 3. 禁止與排除範圍（Out-of-Scope & 停止條件）
1. **不探測線上正式服務**：嚴禁對線上部署網址（`https://1014weatherpage-qwymqshg45fatz9vprv8ap.streamlit.app/`）或中央氣象署（CWA）伺服器發動任何動態弱點掃描、滲透測試或自動化壓力請求。
2. **不接觸或保存真實秘密**：不讀取、不提交、不在報告或 AI 對話中揭露任何真實 CWA API 金鑰或個人敏感憑證。
3. **不覆寫歷史觀測資料**：單元測試僅讀取標記 `synthetic: true` 之 `lab-notes/fixture.json`，不寫入或竄改 `data.db`。
4. **結論不外推**：本次檢查涵蓋本機原始碼、套件清單與資料驗證模組；未涵蓋 Streamlit Community Cloud 雲端執行期基礎設施與網路層設定。
