# v1.6.0：SR 優先的擷取與報告更新

本版本以 v1.5.1 runtime zip 為唯一基準。完整保留 question-refiner、所有既有上游 scripts/schemas/templates/tests，以及 pipeline SKILL.md 的 Stage 1–4 內容。僅在 Stage 5、Stage 6 增加導引，並加入新的獨立參考文件、資料契約、工具與測試。既有消融實驗不會被新版覆寫；原始結果仍描述 v1.5.1 的行為。

## 新增功能

- 可在未來 Stage 1 同步、或既有專案進入 Stage 5 時，建立獨立 reporting profile；不加入 Gate 1 必填條件。
- 依 final/protocol、intervention/scoping/diagnostic、synthesis/IPD/harms 建議指引，保存 PI 確認。
- 內建 operational item index：PRISMA 2020（42個含子項目）、PRISMA-S（16）、ScR（22）、P（26）、NMA（32）。這些是簡短項目標籤；判讀需配合連結的官方 checklist 原文及說明。
- DTA、IPD、Harms 可被選擇與追蹤，但本版未內建完整 item index，需透過 source-checked catalog import 載入；未載入時阻擋完整性認定。其他 extensions 亦須另行擴充目錄與適用規則。
- requirements 記錄各項需要從哪個階段的既有資料收集資訊。上游缺漏在 sidecar 記錄，並不回寫上游判斷。
- checklist 明確區分資料存在與稿件已報告。記錄 manuscript version、hash、section/table/appendix；頁碼／行號可在定稿後補入。檔案更新後舊位置會失效。
- 每個 selected guideline 輸出 CSV，另有 combined CSV、gaps、audit、export hash manifest。可先匯出缺漏版供審核；require-complete 模式會阻擋不完整報告。
- statistics sidecar 保存原文 OR/RR/HR 等標籤、尺度、CI、adjustment、參照組、時間窗、來源與 caveats；檢查 CI、比例正值、分母、原文與標準化效果量衝突及跨列混用。
- appraisal 保留 RoB 2／ROBINS-I 適用設計與其他工具選擇；人類確認原則不變。
- SR-only 是預設。MA 保留原本 agent-assisted 基礎 pairwise 分析途徑，需要實際可用套件、PI 分析計畫、程式與結果驗證。v1.5.1 與本版都沒有內建 MA estimation engine。進階方法僅建立研究者／未來統計 skill 交接紀錄。

## 使用

從 plugin 根目錄執行：

```bash
python3 scripts/verify_bundle.py
python3 skills/systematic-review-pipeline/scripts/reporting_toolkit.py init /path/to/new-reporting-sidecar --review-type intervention --synthesis none
python3 skills/systematic-review-pipeline/scripts/reporting_toolkit.py audit /path/to/new-reporting-sidecar
python3 skills/systematic-review-pipeline/scripts/reporting_toolkit.py export /path/to/new-reporting-sidecar /path/to/reporting-export
python3 skills/systematic-review-pipeline/scripts/reporting_toolkit.py plan /path/to/new-reporting-sidecar --method NMA
python3 skills/systematic-review-pipeline/scripts/reporting_toolkit.py audit-statistics /path/to/statistics.jsonl --base /path/to/source-root --output /path/to/statistics-audit.json
```

profile 初始為 proposed；由研究者確認指引選擇後填入 confirmation 欄位。不得自動把 pending 改成 reported。結構驗證通過僅代表資料契約／hash／位置紀錄符合，內容充分性與位置準確性仍需人工核對。工具不會直接編輯稿件或自動授予 PRISMA compliance。

`import-catalog SIDECAR CATALOG.json` 要求 guideline、version、official_url、items（id/label）、verified_by、verified_at；完整已載入目錄不可直接替換，應另建修訂 sidecar 並保留原版。

## 安裝與版本界線

此包保留既有兩個 skills，無額外 Python 第三方依賴。plugin UI 安裝使用完整版 zip；手動 skills 安裝沿用 `scripts/install_skills.py`。本次不修改使用者現有安裝。`--replace` 會備份舊 skills；請自行決定切換時間。

本版驗證涵蓋既有 regression suites、新工具正反向測試、synthetic sidecar 匯出及 hash/source integrity。不是臨床資料擷取準確度的新實證實驗；亦未執行新的 MA 方法效能驗證。

官方來源核對日期：2026-10-31。以各目錄記載版本為準，不自動追隨未來更新。
