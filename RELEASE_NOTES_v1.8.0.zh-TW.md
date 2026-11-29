# v1.8.0 Stage4及Stage5來源流程更新

基準為最終v1.7.1；本版依PI明確要求修改Stage4，因此不再宣稱Stage1–4全部未變。Stage1–3、凍結的消融案例與舊版封裝保留，新的驗證針對程式／契約，未聲稱真實網站搜尋成功率或臨床判斷準確率。

1. 全文取得先查PubMed／全文選項；PubMed／PMC有全文就追蹤取得，否則優先出版社，接著合法替代途徑。新增候選全覆蓋及順序稽核。
2. Stage4不再以citation_context作primary decision。完成全文及protocol納排判定，citation_context_tag僅作額外用途標記；保留原Stage3標籤。全文未取得仍是unresolved/E08，不變成科學排除。
3. 每個下載檔包含document_id、record_id、report_id、來源URL／hash、預期與實際身分、內容狀態及父主文關係。錯DOI／PMID／標題、錯配ID、未登錄檔案及登入頁不通過稽核。
4. reference_lookup工具先用完整原始reference作查找輸入，再記錄查得title/authors/PMID/DOI等及來源親緣；輸出Excel可開啟CSV、JSONL及manifest。工具本身不搜尋網路；agent依操作環境查找，匹配結果仍須進master/addendum/screening，不直接納入。
5. 論文實際結果及更正／supplement優先，registry作輔助：原v1.7.1已有規則及數值稽核，這次透過source_package覆蓋檢查與report-ID來源對應加強。registry不得默默取代論文數據。
6. 每篇納入報告必須搜尋主文supplement提及及出版社supplement區，列出所有發現檔案、下載與身分、相關章表圖閱讀／資料處理。未搜尋、已找到未讀、access blocked不得冒充完成。無結果須有真實搜尋紀錄；特定PI例外須附影響／允許範圍且保留缺口，敘述例外不等於允許計算。

新增audit_stage4_coverage、audit_source_package及reference_lookup，整合全文Gate4與Stage5 dataset／GRADE／SoF／Gate5／Stage6。舊資料可用legacy-report-only稽核，但不因此授予新版Gate4；新增sidecar與明示migration，不能回填未執行的歷史活動。

詳見skills/systematic-review-pipeline/references/stage45-source-controls.md。即使程式稽核通過，仍需agent與研究者真正閱讀和核對來源；不能聲稱已保證找到每份全文／supplement或杜絕語意判斷錯誤。未替換目前安裝，未重跑或更改歷史消融結果。
