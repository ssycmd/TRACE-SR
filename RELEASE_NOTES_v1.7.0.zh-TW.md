# v1.7.0：整合 Stage 5–6、批次審核與可追溯狀態

以 v1.6.1 為基準。Stage 1–4 的技能段落與保護檔案維持 v1.5.1／v1.6.1 原樣，歷史實驗不重跑、不覆寫。本版不自動安裝或更換使用者目前啟用的 plugin。

## 固定工作順序

數據提取 → 結局特定 RoB 2／適用評讀 → 分析計畫 → 建立／驗證分析資料集 → 可行 pairwise MA 與 forest plot，或記錄不執行原因 → GRADE 定稿 → Summary of findings → Gate 5 → Stage 6 checklist／PRISMA／寫作交接。

GRADE 可提早準備，但最終判斷參考已取得的結果；沒有 MA 仍可做 GRADE。Checklist 證據可早期累積，最終文章位置與匯出放在 Stage 6。

## 新整合控制器

`skills/systematic-review-pipeline/scripts/stage56_workflow.py` 直接呼叫來源／提取稽核、既有 R/metafor runner、GRADE／SoF 匯出及 reporting toolkit，不再依賴 CASE006 的獨立腳本。多個分析計畫可保留各自的結果；同一計畫版本變更會使相關下游輸出失效。新資料不會默默繼承舊批准。

預設一次提供完整審核表，只有研究者要求時才逐題引導。同一個明確的人類回覆可以涵蓋多種批准範圍，系統分別留存事件，不重複詢問已授權的事。

## 四種不同狀態

- 批次接受：接受提案，並綁定輸入版本／雜湊。
- 原文數值／引文確認：具名、具日期、明確確認特定數值與引文；不能由批次接受自動產生。
- 允許計算：對特定分析計畫授權計算，不代表正式來源核實。
- 正式封存：科學、數值、來源與交接前置條件通過後，另行記錄 Gate 5 與版本快照。

另有明確的 `review` 與 `simulation` 模式，可計算並產生實際圖表供審核／試跑，但不偽造人工核對、production-ready 或正式 Gate 通過。真實研究資料不再需要冒充 validation fixture 才能試算。

## 來源、分析與報告保護

人數區分 overall／arm／subgroup 與分析族群。安全性分母若僅在結果表表頭報告，可在如實檢查內文與 Table 1 後加上 authoritative_check；不補造第二個一致數字。事件次數、病灶數與百分比不能當成患者二元事件。原文 HR／OR 與計算 RR 保持分開。

另整合單研究效果／CI 計算，明確標為非 MA、異質性不可估計，不繪製合併菱形。SoF 匯出 JSON、HTML 與 UTF-8 CSV；效果連回真實 run、原文估計或敘述性證據。GRADE 的降級與精確度界線由評估者提出，程式只檢查一致性與來源，不宣稱自動評級正確。RoB 2 要保留版本、變體及 signalling questions；不宣稱已驗證官方決策演算法。

Stage 6 呼叫原 reporting toolkit；缺 catalog、未知 PRISMA 計數或與已確認全文交接不一致時，保留 draft／gap，不製造完整合規。交接預設為本地研究者；沒有授權不傳訊其他任務，不虛構接收回條。

## 驗證與能力界線

新增控制器測試涵蓋批次／來源／計算／封存分離、正式與審核／模擬模式、實際模型／PDF／SVG、不做 MA、GRADE／SoF、缺資料與 checklist 匯出、多個分析、來源／輸出修改失效及 Gate 5–6。原有回歸與 16 個數值驗證情境保留；CASE006 的三個既有審核模型另以新控制器重播，結果一致，未修改歷史案例。

仍以 SR 為主、基礎 pairwise MA 為輔：OR/RR/RD/MD/SMD、FE/DL/REML、normal-z 95% CI；明確安裝的外部 R/metafor。沒有增加 NMA、IPD、meta-regression、共享對照或罕見事件專屬引擎。軟體測試與數值吻合不等於臨床提取準確度、RoB／GRADE 科學正確或 PRISMA 完整性已被獨立驗證。
