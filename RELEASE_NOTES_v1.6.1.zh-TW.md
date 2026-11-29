# v1.6.1：可執行的基礎pairwise MA與提取自我驗證

本版以v1.6.0為更新基準，持續以SR為主。以v1.5.1原始封裝檢查Stage 1–4不變。既有消融case、舊版封裝與使用者目前安裝均不會被改寫。

## 可執行MA

新增 `run_pairwise.py` 與R/metafor backend。支援獨立雙臂parallel RCT的endpoint raw-arm OR、RR、RD、MD、Hedges g（SMD），inverse-variance FE／DL／REML，明確使用normal-z 95% CI。結果包含個別研究效果／variance／weight、合併估計、CI、Q、tau²、I²、PDF／SVG forest plot、R物件、程式與版本紀錄、hash manifest。

不是MH、Peto或HKSJ；沒有擴增NMA／IPD／進階稀疏事件方法。含零格、共享對照、cluster/crossover、混合設計、已調整效果、不同時間窗等超出支援範圍時，拒絕執行並交接研究者。SD不可用SE替代。統計已計算不代表科學可合併或PI核准。

依賴：Python標準函式庫、R、metafor。驗證環境R 4.4.2／metafor 4.8.0。依賴由操作者明確安裝，本plugin不自動下載。RStudio不是必要條件。不同runtime版本會記錄警示，建議重跑數值驗證。

## Analysis-ready修正

空資料、0筆ready、混有未ready列，或驗證／資料錯誤時，`analysis_ready_freeze_allowed=false`。預設草稿稽核可通過結構檢查；`--require-freeze`只有在非空、每列皆ready且無錯誤時回傳成功。原始擷取master可保留未ready資料；以有來源及批准紀錄的明確subset進行分析。此許可仍不取代Gate 5 PI決策。

## 操作者回報問題

1. 人數使用overall／arm／subgroup與coverage集合，不能把已包含placebo的overall再加placebo。衍生合計只能加相同cohort、population、時間窗、單位的互斥治療臂。區分screened、enrolled、randomized、ITT、safety、analyzed；不能把多篇報告或多個追蹤時間相加。
2. 以論文本身及更正／補充資料的實際數字為優先；ClinicalTrials.gov等registry數字是補充。區分planned／actual與不同population；無論文值時明示not_reported，不悄悄補入registry最終值。例外需PI具名、日期與理由。
3. 參與者、中心與baseline數字同讀內文及Table 1（含標題／註腳）；outcome讀其對應表／圖與內文。缺一處可記錄not_reported及已檢查範圍；矛盾需人類裁決，不製造第二個一致值。
4. production MA逐個數字比對source_fields，驗證實際value、quantity、arm、cohort與population。overall不能當治療臂分母；稽核後來源或輸入改變會失效。

新增的檢查可攔截結構明確的錯誤；不能自動證明LLM完整理解PDF內容。人類資料／引用核對仍必要。

## 執行與驗證

從pipeline skill目錄執行：

```bash
python3 scripts/audit_extraction.py --extraction analysis-subset.jsonl --out-dir extraction-audit --require-freeze
python3 scripts/audit_extraction_provenance.py --input extraction-provenance.jsonl --source-root PROJECT --output provenance-audit.json --require-freeze
python3 scripts/run_pairwise.py --input pairwise-input.jsonl --plan pairwise-plan.json --source-root PROJECT --out-dir NEW-RESULTS
python3 scripts/validate_pairwise.py --out-dir NEW-VALIDATION
```

`validate_pairwise.py`建立明示為validation-only的fixtures並實際計算15組方法，另重現官方13試驗BCG範例。它不會填寫真實臨床資料的human verification。詳見發行外附數值驗證報告。

從plugin根目錄：`python3 scripts/verify_bundle.py --require-pairwise-runtime` 檢查完整包與統計runtime。缺少R/metafor時，SR功能仍可使用；不可宣稱pairwise已可執行。
