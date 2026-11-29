# Human–AI SRMA Workflow v1.8.0：繁體中文使用說明

> v1.8.0 intentionally updates Stage4 and Stage5 source controls: PubMed-first retrieval, immutable candidate accounting, per-download identity links, no primary Stage4 citation_context, verbatim-reference lookup and mandatory supplement search/review. Stage1-3 are unchanged. Earlier notes about Stage1-4 preservation describe earlier releases only. See RELEASE_NOTES_v1.8.0.zh-TW.md and references/stage45-source-controls.md in the pipeline skill.

> v1.7.0 integrates ordered Stage5-6 execution, batch review, independent approval dimensions, explicit production/review/simulation modes, source audit, pairwise models/forests, GRADE/SoF and checklist handoff. Stage1-4 are unchanged. See [release notes](RELEASE_NOTES_v1.7.0.zh-TW.md) and the [controller contract](skills/systematic-review-pipeline/references/stage56-workflow-contract.md).

> v1.6.1 adds an executable, numerically validated basic pairwise R/metafor runner, corrected analysis-ready freeze checks, and publication-first text/Table 1 extraction reconciliation. See [v1.6.1 release notes](RELEASE_NOTES_v1.6.1.zh-TW.md). Stage 1–4 remain v1.5.1.

> v1.6.0: SR-first Stage 5–6 update; Stage 1–4 preserved from v1.5.1. See [release notes](RELEASE_NOTES_v1.6.0.zh-TW.md) for reporting profiles, supported item indexes, extension import requirements, statistic annotations and bounded MA handoff. v1.6.0 had no executable MA backend; v1.6.1 adds the bounded external R/metafor runner.

## 1. 這個封包是什麼？

這是一套供 Codex 使用的、由 PI 管控的系統性回顧與統合分析工作流程。它將研究流程拆成六個必須明確核准的 Gate，並保存搜尋、篩選、全文判定、資料提取、統計分析與報告交接的來源紀錄。

本封包含有兩個彼此配合的 skills：

1. `systematic-review-question-refiner`
   - 以標準化問卷建立研究問題。
   - 產生 PICO/PECO、closed-world eligibility rulebook、機器可讀的 Gate 1 specification，以及有 hash 的 Stage 2 handoff。
   - 每次只詢問 5–8 個待決定項目。
   - 必須取得 PI 明確批准才會 freeze。
2. `systematic-review-pipeline`
   - 先提出一個 primary search strategy，再詢問 PI 是否要調整及希望納入哪些 PICO/PECO elements，並記錄最後採用的 blocks、候選詞、來源、決定與理由。
   - 每個資料庫搜尋式都要完成 PRESS 類型檢查與 sentinel-study validation 才能 freeze。
   - 將重複候選建立為 transitive cluster，不會自動刪除；人工需判定候選配對並為每個確認 cluster 選擇 canonical record。
   - 進行彼此資訊隔離的 A1/A2 title/abstract screening，並保存 criterion-level 多重 evidence anchors 與精確字元位置。
   - 只要存在合格的相近既有 SRMA，就強制執行可稽核的 prior-review reference checking；後續發現的 seed review 以 citation-search addendum 補做，並建立 study-level omission crosswalk。
   - 正式研究預設在兩通道 freeze 後，向人工 reviewer 顯示 A1/A2 判定與理由（`operational_unblinded`）；方法驗證才使用 `benchmark_blinded`。
   - 所有 A1/A2 分歧、unresolved 紀錄及高風險 article-type 分流由人類裁決，並分別抽查兩通道皆排除及皆進入 citation context 的文獻。
   - 進行全文判定、report-to-study linkage、資料提取、統計、PRISMA 與 manuscript handoff。
   - 每個重要判斷都要求 rule ID、所有相關原文短引、精確來源位置與 human-verification status。

## 1.1 v1.5.0 的主要更新

Stage 3 的模型輔助篩選現在必須保存真正的逐篇 LLM 推論、原始結構化回應、每篇 inference event，以及通過驗證的 request/response 雜湊。固定程式只能準備請求、驗證 schema 與證據位置、執行稽核，不能代替模型作出科學納排決策，也不能冒充模型輸出。Single A1、Single A2 與 Dual A1+A2 必須共用同一組已凍結的 A1、A2 結果。

### 先前 v1.4.0 的更新

Stage 3 現在區分結構化／標題明示的 article-type 證據與僅出現在摘要的弱證據。摘要型、衝突型，以及同時具有 primary-trial 訊號的排除或 citation-context 建議，均強制人工審核；兩通道一致的 citation-context 另做可重現抽樣稽核。

## 1.2 v1.3.0 的主要更新

- 正式研究預設只建立一套邏輯上的 primary database-search strategy，不再固定產生或執行 paired supplemental precise query。
- 系統先顯示建議的單一 primary strategy，再詢問：「搜尋策略是否需要調整？若需要，希望如何調整？要納入 P、I/E、C、O、design/time/setting 或其他哪些 elements？」
- 若 PI 不要求調整，直接採用系統建議的一個策略；若要求調整，只修改同一策略，不衍生平行版本。
- 同一套核准策略只針對每個資料庫／平台翻譯一次。Citation searching 仍是獨立記錄的遺漏檢查方法，不視為第二套資料庫搜尋式。

## 1.2 先前 v1.2.0 的更新

- Gate 1 新增 `gate1-to-stage2-brief.md` 與 `stage2-handoff.json`；hash 不一致時不得進入 Stage 2。
- 搜尋設計新增 `search-block-selection.json`、`term-candidate-ledger.jsonl`、`search-peer-review.jsonl` 與 `sentinel-validation.jsonl`。
- 去重改為完整 connected cluster 處理，因此同一報告出現 3、4 篇以上時，不會只去掉部分副本。
- screening decision 升級為 1.2 schema，支援多個 evidence anchors；`unresolved_retrieve` 只能用於已命名的真實歧義，不能當成證據不足的通用替代品。
- 明確的 article-type 納入條件會轉成 closed-world hard exclusion；若來源資訊沒有衝突，A2 不得把 editorial、case report、protocol 等明確不合格類型救回。

## 2. 系統需求

- Codex 或其他能載入 Agent Skills 的相容環境。
- Python 3.9 以上。
- 可讀寫本機專案資料夾。
- 若要搜尋或下載全文，需另外具備瀏覽器、資料庫訂閱、機構網路及合法存取權限。
- 封包內的稽核程式只使用 Python standard library，不需額外安裝 Python 套件。

## 3. 安裝前先驗證封包

解壓縮後，在 `human-ai-srma-workflow` 資料夾執行：

```bash
python3 scripts/verify_bundle.py
```

它會檢查：

- 必要的 skill、schema、script、template 是否存在。
- `SHA256SUMS` 所列檔案是否被修改或遺失。
- 兩個 skills 內附的 regression tests 是否通過。

若只想檢查檔案而不執行測試：

```bash
python3 scripts/verify_bundle.py --skip-tests
```

## 4. 安裝方式 A：安全的直接 skill 安裝（建議個人使用）

先預覽，不寫入任何檔案：

```bash
python3 scripts/install_skills.py --dry-run
```

正式安裝到預設的 `~/.codex/skills/`：

```bash
python3 scripts/install_skills.py
```

若目標電腦已存在同名 skill，程式會停止，不會覆寫。只有在你確認要更新時才執行：

```bash
python3 scripts/install_skills.py --replace
```

`--replace` 會先建立具時間戳記的備份，再安裝新版本。

也可以指定其他目標位置：

```bash
python3 scripts/install_skills.py --target /absolute/path/to/skills
```

安裝後重新啟動 Codex，並在新 task 中測試：

```text
Use $systematic-review-question-refiner to operationalize a new biomedical review question.
```

或：

```text
Use $systematic-review-pipeline to continue my review from an approved Gate 1 package.
```

## 5. 安裝方式 B：作為 Codex plugin 安裝

整個 `human-ai-srma-workflow` 資料夾本身就是 plugin source。可將它複製到：

```text
~/.codex/plugins/human-ai-srma-workflow/
```

若要讓它出現在個人的 Plugins Directory，請將 `marketplace-entry.example.json` 中的 entry 合併至：

```text
~/.agents/plugins/marketplace.json
```

請勿直接覆寫既有 marketplace；只合併 `plugins[]` entry。完成後重新啟動 Codex，再由 Plugins Directory 安裝或啟用。

## 6. 第一次實際使用

### 新主題

1. 告訴 Codex 初始主題。
2. 啟用 `systematic-review-question-refiner`。
3. 分批回答 Gate 1 問卷。
4. 檢查完整 PICO/PECO、estimand、時間窗、納排標準、design strata、nonpooling rules 與 human responsibility。
5. 只有在內容正確時才明確回答 `Approve Gate 1 v1.0`。
6. 檢查 transition brief 並核對 `stage2-handoff.json` hash。
7. Gate 1 freeze 並驗證成功後，再交給 `systematic-review-pipeline` 執行 Stage 2。

### v1.3 以後的搜尋式建立流程

1. 系統先建立一套偏敏感度的邏輯 primary strategy，並列出建議使用的 P、I/E、C、O、design/time/setting 或其他 blocks。
2. 系統詢問：「搜尋策略是否需要調整？若需要，希望如何調整？要納入哪些 framework elements？」
3. PI 若不要求調整，建議策略即成為正式策略；若要求調整，只修改同一策略，不產生 supplemental precise 版本。
4. 詞彙固定依序擴展：Gate 1 seed terms → MeSH/Emtree → 縮寫 → 拼字與連字變體 → class members → sentinel terminology → prior-review terminology → peer-review additions。
5. 每個詞都由人工標記 accept、reject 或 defer；尚未審核或 defer 的詞會阻擋 freeze。
6. 同一套邏輯策略依各資料庫／平台語法各翻譯一次；每個翻譯都需完成 PRESS 類型清單與 sentinel 命中檢查。
7. 每個資料庫只執行一次 frozen primary translation。Citation searching 另列為遺漏檢查模組。
8. Search ablation 預設留給 validation experiment；除非 protocol 預先規定，不列為每次正式研究的強制步驟。

### v1.2.0 的去重流程

1. 先產生 candidate pairs，不刪除原始紀錄。
2. 人工標記 exact duplicate、same-study distinct report、not duplicate 或 uncertain。
3. exact-duplicate edges 會轉成 connected clusters；四個副本會成為同一個四筆 cluster。
4. 人工為整個 cluster 選出 canonical record。
5. fixed-point audit 若仍發現 DOI、PMID 或 title/year 的高可信殘留重複，Gate 2 會停止。
6. 同一研究的 conference abstract、full report、protocol、主要結果與次級分析保留各自 `Report_ID`，後續再連到共同 `Study_ID`。

### v1.2.0 的 screening 模式

正式研究使用：

```bash
python3 skills/systematic-review-pipeline/scripts/run_stage3.py prepare \
  /absolute/path/to/project \
  --run-id screening-v1 \
  --topic-id topic-001 \
  --review-mode operational_unblinded \
  --corpus /absolute/path/to/corpus.jsonl \
  --rulebook /absolute/path/to/eligibility-rulebook.json \
  --a1-prompt /absolute/path/to/a1-prompt.md \
  --a2-prompt /absolute/path/to/a2-prompt.md \
  --reference-answer-state not_available
```

只有在 validation protocol 要求獨立人工 reference answer 時才使用 `benchmark_blinded`。無論哪一種模式，A1 與 A2 都必須先各自 freeze，且不能看到對方輸出。

### 繼續既有研究

請提供：

- 已核准的 protocol 或 PROSPERO 資訊。
- Gate 1 specification 與 eligibility rulebook（若已有）。
- 原始資料庫輸出。
- 目前已完成的篩選或全文狀態。
- 尚未解決的人工判定或存取問題。

系統會先檢查目前 Gate，而不是直接跳到統計分析。

## 7. 六個 Gate

| Gate | PI／人類需確認的內容 |
|---|---|
| Gate 1 | 完整、版本化的研究問題與 eligibility rulebook |
| Gate 2 | 搜尋式、prior-review citation-search plan、執行紀錄、存取限制與人工確認的去重結果 |
| Gate 3 | A1/A2 結果、所有分歧裁決、雙排除抽查與候選全文集合 |
| Gate 4 | 全文取得狀態、未取得清單、最終納排、report-study linkage 與 prior-review omission audit |
| Gate 5 | evidence roles、資料提取值、RoB、estimand 與統計階層 |
| Gate 6 | PRISMA、Methods/Results package 與目的端確認收到的 handoff |

## 8. 人類不能交給 AI 取代的工作

- 核准 Gate 1 與後續所有 Gates。
- 選擇 query blocks，並人工審核每個 term disposition 與最終搜尋式。
- 確認 sentinel studies 與任何具日期的 exception。
- 確認哪些既有 review 可作為 seed、citation searching 是否完整關閉，以及 prior-review crosswalk 的每一筆處置。
- 確認每一組重複紀錄候選，並為每個確認 cluster 選定 canonical record。
- 裁決所有 A1/A2 分歧與 `unresolved_retrieve`；正式研究直接使用 unblinded queue。
- 抽查 A1/A2 都排除及都進入 citation context 的文獻，並裁決高風險 article-type 分流。
- 確認最終全文納入或排除。
- 核對 analysis-ready extraction cells 與重要 RoB 判斷。
- 核准統計 estimand、模型及最終臨床解釋。

AI 可以準備資料、提出 provisional judgments 及執行稽核，但 audit 通過只代表資料結構、來源、hash 與轉換規則一致，不能證明醫學判斷一定正確。

## 9. 不會隨封包移轉的內容

- PubMed 以外資料庫的訂閱或帳號。
- Embase、Web of Science、Scopus 等機構授權。
- Chrome cookies、登入狀態或瀏覽器 profile。
- API keys。
- 版權全文 PDF。
- 真實研究專案、病人資料或未去識別化資料。
- 特定模型的完全相同輸出。

若希望不同電腦的結果盡量一致，請記錄 Codex 版本、模型、reasoning effort、prompt、skill version、搜尋日期、資料庫平台與所有 frozen artifact hashes。

## 10. 更新與復原

- 不要直接修改已 freeze 的研究版本。
- skill 更新應建立新版本，例如 `1.2.1` 或 `1.3.0`。
- 使用 `--replace` 前先確認備份位置。
- 研究執行中若變更 criteria，應留下 dated amendment，不能靜默覆寫舊規則。
- `validation/` 或 reproducibility package 中的 benchmark freeze 僅供驗證，不能當作現行 skill 修改。

## 11. 安全與授權

在公開散布前，PI 應選定正式軟體／文件授權。此 v1.0.0 封包尚未替 PI 選擇開源授權。請勿在公開封包中加入帳密、cookies、API keys、受限全文或患者資料。

## 12. 疑難排解

- **Codex 看不到 skill：**確認資料夾名稱與 `SKILL.md` front matter 的 `name` 一致，重新啟動 Codex並開啟新 task。
- **安裝時顯示已存在：**先比較版本；若確定更新，再使用 `--replace`。
- **驗證 hash 失敗：**重新取得原始 zip；不要直接忽略 checksum mismatch。
- **搜尋計畫無法 freeze：**確認所有 term-ledger 決定、PRESS rows、sentinel 驗證與 Stage 2 handoff hash 均完整。
- **去重後仍有副本：**需檢查完整 connected cluster 並執行 fixed-point audit，不能只處理相鄰 pair。
- **A1/A2 無法 freeze：**先完成所有人工分歧／unresolved／article-type-risk 裁決，以及 consensus-exclusion 與 citation-context sample audit。
- **A2 救回明確不合格的 article type：**確認 rulebook 有 closed-world hard-exclusion rule；只有來源 article-type 證據互相衝突時才允許 rescue。
- **舊資料 evidence 全部寫成 `title`：**執行 v1.1-to-v1.2 migration utility；它只保留可核對的文字與位置，無法核對的列會標記待人工處理，不會虛構 offsets。
- **Citation-search audit 未通過：**確認每個合格 seed review 都有人類驗證的 reference-list run、每筆新候選都進入 master corpus，且 prior-review crosswalk 每一筆都有已解決的處置或具日期的 PI exception。
- **全文未取得：**保留為 unresolved/nonretrieved，不能為降低工作量而改回 title/abstract exclusion。
- **統計研究數很少：**檢查 evidence role、design stratum、estimand、time window 與 comparator 是否真正相容；不要為增加 k 而硬合併。


> v1.7.1 adds concurrent additional-method decisions and source-linked NMA/IPD/other-method handoff plans, without advanced execution. See RELEASE_NOTES_v1.7.1.zh-TW.md.
