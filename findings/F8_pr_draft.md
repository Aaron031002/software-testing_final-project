# F8 上游 PR 草稿（未送出）

2026-12-03 專題作者決定不對 boltons 開 fork 或 PR。草稿只留作紀錄。

標題：`Accept spaces after the sign in parse_timedelta`

以下依 boltons 的 PR 範本排列。**The backstory 必須由專題作者用自己的話寫**，範本明說這是別人寫不了的部分，所以留白。

---

## The change

`parse_timedelta('- 1d')` raises `ValueError: invalid time value for unit 'd': '- 1'`. `_FLOAT_PATTERN` explicitly allows spaces between the sign and the number (`[+-]?\ *`), but the matched text then goes to `float()`, which does not. This strips the spaces before the conversion and adds a regression test. The full test suite, doctests included, passes.

#691, #732 and #821 also change `parse_timedelta`, so whichever lands second may need a small rebase.

## The backstory

（專題作者填寫，英文 2 到 3 句。可以想這幾個問題：你為什麼會測 boltons？這個 bug 是在做什麼的時候發現的？你從中學到什麼？）

## AI assistance

- Harness/tooling (Claude Code, Cursor, Codex, etc.): Claude Code
- Model(s): Claude Opus 5.5
- Original prompt(s), as close to verbatim as you can manage: "可以直接幫我把project做完了" ("you can go ahead and finish the project for me"), given after we had agreed on a plan for boundary testing boltons with LLM-written tests. There was no separate prompt for this bug: a differential check of surviving mutants, written by the model, reached the error branch with the input `+ 6h`. The fix and the test were also written by the model.

---

## 送出步驟

1. 在 https://github.com/mahmoud/boltons 按 **Fork**。
2. 在 `boltons-f8` 資料夾推送分支（把 `<帳號>` 換成你的 GitHub 帳號）：

   ```powershell
   git push https://github.com/<帳號>/boltons parse-timedelta-sign-space
   ```

3. 到你的 fork 頁面按 **Compare & pull request**，目標是 `mahmoud/boltons` 的 `master`，貼上內容並填好 The backstory。
4. 送出前再搜尋一次有沒有人回報過。最後一次查是 2026-12-03，沒有找到。
