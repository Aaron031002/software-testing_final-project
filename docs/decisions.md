# 決定紀錄（偏離 proposal 或由 AI 先做的判斷）

| 日期 | 決定 | 理由 | 如果錯了 |
| --- | --- | --- | --- |
| 2026-12-02 | 人工對照組改用 boltons 上游原有的測試，不做「王晏國手寫」的 A 組 | 使用者要求 AI 代寫 A 組；AI 寫的測試不能標成人工。骨架保留在 `arms/A/human/` | RQ1 變成「上游測試 vs LLM」。上游測試不是依 EP/BVA 設計，也可能含 AI 輔助的貢獻 |
| 2026-12-02 | LLM 用 Claude Code subagent，每個 prompt 一個新 context，模型別名固定為 `sonnet` | 沒有 API key，也沒有 claude CLI | 無法固定溫度；別名背後的版本由服務端決定 |
| 2026-12-02 | 突變分數只用測試檔，不含 doctest；`no tests` 的突變算存活 | 各組要用同一把尺 | 上游的 doctest 檢錯能力沒有算進去 |
| 2026-12-02 | 排除 `OrderedMultiDict`（dictutils 的複本）、私有函式與依本機時區的類別 | 重複或不可重現 | 這些程式碼的風險沒有評估 |
| 2026-12-02 | EP/BVA 表由 AI 起草 | 需要先有表才能跑 C、D 組 | **王晏國尚未審查**，表有錯會同時影響 C、D 組 |
| 2026-12-02 | C rep3 timeutils 作廢重跑 | 規則是一次 Read 加一次 Write；它寫完後又 Edit 自己的答案 3 次（沒有讀其他檔案）。在量測任何結果之前決定。舊答案在 `llm_raw/discarded/` | 重跑多用一次呼叫 |
| 2026-12-02 | 擷取程式接受沒有結尾 fence 的程式碼區塊 | B rep2 strutils 漏了結尾的 fence，測試程式碼本身完整；規則對所有組一視同仁 | 若視為格式錯誤，B rep2 的 strutils 測試會全部算無效 |
