# Primary search strategy adjustment prompt

以下是依照已核准 Gate 1 specification 建議的單一 primary search strategy：

- Proposed logical strategy: {{LOGICAL_STRATEGY}}
- Proposed elements/blocks: {{PROPOSED_BLOCKS}}
- Omitted elements/blocks and reasons: {{OMITTED_BLOCKS_AND_REASONS}}
- Expected sensitivity/precision trade-off: {{TRADEOFF}}

請確認：這個搜尋策略是否需要調整？

- 若需要，請說明希望如何調整，以及要將 P、I/E、C、O、design/time/setting 或其他哪些 elements 加入或移除。
- 若不需要，請回覆「不需調整」。系統將只使用上述一個 primary strategy，並依各資料庫語法各翻譯、執行一次；不會另行產生 supplemental precise strategy。

Backward/forward citation searching 與 prior-review reference checking 會另外記錄為遺漏檢查方法，不屬於第二套 database search strategy。
