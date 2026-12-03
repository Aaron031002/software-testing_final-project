# RQ2：判斷並修正 32 個無效測試

> **沒有進行。** 2026-12-04 專題作者決定不量測人工修正時間。檔案保留，用來重現每個無效測試的失敗；以下是原本的做法。

每個 `INV-xx.py` 是一個在原版 boltons 上失敗的 LLM 測試，可以單獨執行。`arms/` 裡的原始輸出不要改。**判斷、修正和計時都由專題作者做，不用 AI**，否則量到的不是人工成本。

## 每個測試的步驟

1. 開始計時。
2. 在 `boltons-testing` 資料夾執行，看它為什麼失敗：

   ```powershell
   wsl -d Ubuntu bash scripts/rq2.sh INV-01
   ```

3. 對照 [boltons 文件](https://boltons.readthedocs.io/)，決定是哪一種，填在 `log.csv` 的 `judgement`：

   | 代號 | 意思 | 怎麼處理 |
   | --- | --- | --- |
   | `wrong` | 測試的預期值或用法寫錯 | 改 `INV-xx.py`，直到通過 |
   | `boltons` | 測試合理，是 boltons 可能有錯 | 不改測試，在 `change` 寫下理由 |
   | `useless` | 測試綁死實作細節或沒有意義 | 不改，在 `change` 寫「刪除」和理由 |

4. 停止計時，把分鐘數填進 `minutes`（可以用小數，例如 1.5），`date` 填當天日期。

做到一半被打斷時，只算實際花的時間。做錯或改回來的時間也要算。

## 全部做完後

```powershell
wsl -d Ubuntu bash scripts/rq2.sh all
```

還失敗的應該只剩 `boltons` 和 `useless`。
