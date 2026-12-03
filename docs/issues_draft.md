# GitHub Issue 草稿

每一段是一個 Issue：標題、內容、建議的 milestone。milestone 的週次照 proposal（W9 = 11/9）。只列還沒做的事，已完成的工作不補開 Issue。

## 1. 判斷並修正 32 個無效測試，記錄時間（RQ2）

milestone：W13。依 [`rq2/README.md`](../rq2/README.md) 做。

- [ ] 32 個 `INV-xx` 都有 judgement 和 minutes
- [ ] `scripts/rq2.sh all` 只剩 `boltons` 和 `useless` 還失敗
- [ ] 報告的 RQ2 更新成人工判斷的結果與時間

## 2. 送出 F8 的上游 PR

milestone：W12。內容在 [`findings/F8_pr_draft.md`](../findings/F8_pr_draft.md)。

- [ ] 用自己的話寫 The backstory
- [ ] 再查一次重複
- [ ] 送出 PR，並把連結貼在這個 Issue

## 3. 詢問上游 F5、F6、F7 是不是預期行為

milestone：W13。細節在 [`findings/README.md`](../findings/README.md)。

- [ ] 選一到兩個開 issue 詢問，不要一次全開
- [ ] 記錄維護者的回覆

## 4. 審查程式、性質測試和測試策略文件

milestone：W13。

- [ ] `bt/` 和 `scripts/`
- [ ] `tests_property/test_properties.py`：每個性質是否真的該成立
- [ ] `docs/test_strategy.md`

## 5. 設定 main 的 branch protection

milestone：W12。

- [ ] 必須透過 PR 才能合併
- [ ] CI 的 `test` 通過才能合併

## 6. 改寫期末報告

milestone：W15。以 [`docs/report.md`](report.md) 為底。

- [ ] 每個結論都用自己的話寫，並能口頭解釋
- [ ] 補上姓名與組別（只放在繳交版，不放進 repo）
- [ ] 保留 AI 使用揭露與效度威脅

## 7. 期末簡報與 Demo

milestone：W16。

- [ ] 簡報更新成實際結果
- [ ] Demo：現場跑一個突變，展示測試抓得到
- [ ] 練習 Q&A
