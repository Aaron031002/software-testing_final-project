# LLM 輔助的 boltons 邊界值測試

Software Testing 期末專題，1 人，與 AI 協作。對象是 [mahmoud/boltons](https://github.com/mahmoud/boltons)，固定在 [`UPSTREAM_COMMIT`](UPSTREAM_COMMIT) 的 commit。

- 結果總表：[`results/summary.md`](results/summary.md)
- 期末報告草稿：[`docs/report.md`](docs/report.md)
- 測試策略：[`docs/test_strategy.md`](docs/test_strategy.md)
- 偏離 proposal 的決定：[`docs/decisions.md`](docs/decisions.md)

## 誰做了什麼

這個 repo 的程式、EP/BVA 表、分析和文件，到目前為止都由 Claude Code 產生，B、C、D 組的測試由 `claude-sonnet-5-5` 產生。專題作者於 2026-12-03 審查了 EP/BVA 表、無效測試與突變的分類、決定紀錄和報告草稿，沒有修改意見。**程式、性質測試和測試策略文件尚未審查。** A 組（人工對照）是 boltons 上游原有的測試，量測代號是 `baseline`。`arms/A/human/` 的空白骨架保留但不使用。

## 重現

需要 Linux 或 WSL，以及 Python 3.14。

```bash
bash scripts/setup_wsl.sh          # 虛擬環境，套件版本固定在 requirements.lock
bash scripts/fetch_upstream.sh     # 取得固定版本的 boltons
bash scripts/baseline_coverage.sh  # 上游測試的覆蓋率
bash scripts/py.sh -m pytest tests_tooling
bash scripts/property_tests.sh
bash scripts/py.sh -m bt.measure baseline B/rep1 C/rep1 D/rep1_round1
bash scripts/py.sh -m bt.report
```

沒有 `ensurepip` 的系統，把 pip 的 wheel 路徑傳給 `setup_wsl.sh`。LLM 的回應沒有辦法逐字重現，所以原始回應都存在 `llm_raw/`，從那裡開始的每一步都可以重跑。

## 目錄

| 路徑 | 內容 |
| --- | --- |
| `bt/` | 風險評分、prompt、量測、突變、等價檢查、報表 |
| `strategy/` | 風險分數、目標函式、EP/BVA 表 |
| `prompts/`、`llm_raw/` | 給 LLM 的完整 prompt、原始回應、每個 subagent 的稽核紀錄 |
| `arms/` | 各組測試 |
| `tests_property/`、`tests_tooling/` | Hypothesis 性質測試；本專題工具自己的測試 |
| `results/` | 量測結果 |
| `rq2/` | 32 個無效測試，各一個可單獨執行的檔案，以及人工判斷與計時紀錄 |
| `findings/` | boltons 疑似缺陷、重現程式、修正 |

## 第三方授權

`prompts/` 收錄了 boltons 的函式原始碼，`findings/` 有針對它的修正。boltons 的版權屬於 Mahmoud Hashemi，採 BSD 授權，全文在 [`third_party/boltons-LICENSE.txt`](third_party/boltons-LICENSE.txt)。
