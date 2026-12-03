# boltons 疑似缺陷紀錄

對象：boltons `d31d821`（2026-10-25）。實際輸出在 `reproduce_output.txt`，用 `bash scripts/reproduce.sh` 重跑。
查重日期：2026-12-02（GitHub issue / PR 搜尋）。查不到重複不代表一定沒有，送出前要再查一次。

| 編號 | 現象（實測） | 狀態 |
| --- | --- | --- |
| F1 | `find_all_links(..., with_text=True, default_scheme=False)` 回傳兩段相鄰文字 | **不是可直接修的 bug。** 性質測試抓到，我寫了修正，但上游的 `test_find_all_links_rejected_without_text` 明確斷言被拒絕的網址是獨立一段。已撤回修正 |
| F2 | `parse_timedelta('5 months')` 等於 5 分鐘，`'5 decades'` 等於 5 天 | **已有人回報**：issue #689、PR #691 |
| F3 | `parse_timedelta('1h 1h')` 等於 1 小時 | **已有人處理過**：PR #583（已關閉） |
| F4 | `parse_timedelta('1h junk')` 忽略 junk | 文件說「Robustly parses」，可能是刻意的，不回報 |
| F5 | `relative_time` 對 59.9 秒顯示 `60 seconds ago`，對 23 小時 59 分顯示 `24 hours ago` | 候選。`bytes2human` 的同類問題（1024K 應為 1M）上游已修。沒搜到重複 |
| F6 | `register_scheme('x', default_port=1234)` 不給 `uses_netloc` 時，port 被默默忽略 | 候選，也可能只需要補文件。沒搜到重複 |
| F7 | `unwrap_text` 遇到連續空行會產生空段落 | 候選，文件未載明預期行為，應先開 issue 詢問。沒搜到重複 |
| F8 | `parse_timedelta('- 1d')` 拋出 ValueError，但它的正規表示式允許正負號後有空白 | **已驗證，決定不送上游。** 修正在 `F8_parse_timedelta.patch`，測試在 `test_F8.py`。`bash scripts/verify_finding.sh F8_parse_timedelta.patch test_F8.py` 的結果：修正前 3 個失敗，修正後全過，boltons 完整測試 779 個通過。沒搜到重複，但 PR #691、#732、#821 也改同一個函式，可能衝突 |
| F9 | `isoparse('2020-01-02T03:04:05+05:30.5')` 拋出 TypeError，不是 ValueError | 觀察到的現象，文件只保證 `isoformat()` 的輸出，暫不回報 |
| F10 | `singularize` 對 `churches`、`boxes` 等字少去一個 e，`cookies` 變成 `cooky`，`bus` 變成 `bu` | `churches`、`boxes` 已有人回報（#750、#752）。函式自稱 semi-intelligent，其餘不回報 |

F8 是差分檢查找到的：D 組的 LLM 以為那個錯誤分支走不到，改用 `monkeypatch` 抽換正規表示式去殺突變；隨機輸入 `+ 6h` 直接就走到了。

上游 PR 範本要求「The backstory」由貢獻者用自己的話寫，並揭露 AI 工具、模型與 prompt。這部分必須由專題作者自己寫，AI 不代寫、不代送。
