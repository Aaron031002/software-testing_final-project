# LLM 輔助的 boltons 邊界值測試

Software Testing 期末專題，1 人，與 AI 協作。對象是 [mahmoud/boltons](https://github.com/mahmoud/boltons)，固定在 [`UPSTREAM_COMMIT`](UPSTREAM_COMMIT) 的 commit。

- 結果總表：[`results/summary.md`](results/summary.md)
- 結果與分析筆記：[`docs/report.md`](docs/report.md)
- 測試策略：[`docs/test_strategy.md`](docs/test_strategy.md)
- 偏離 proposal 的決定：[`docs/decisions.md`](docs/decisions.md)

## 誰做了什麼

這個 repo 的程式、EP/BVA 表、分析和文件，到目前為止都由 Claude Code 產生，B、C、D 組的測試由 `claude-sonnet-5-5` 產生。專題作者於 2026-12-03 審查了 EP/BVA 表、無效測試與突變的分類、決定紀錄和報告草稿，沒有修改意見。**程式、性質測試和測試策略文件尚未審查。** A 組（人工對照）是 boltons 官方指令會跑的測試，包含 doctest，量測代號是 `baseline_doctest`。`arms/A/human/` 的空白骨架保留但不使用。

## How to run

### 1. 安裝

需要 Linux（Windows 用 WSL 的 Ubuntu）、git 和 Python 3.14。mutmut 不支援 Windows 原生環境。在 Ubuntu（WSL）與 GitHub Actions 的 `ubuntu-latest` 上測試過。

```bash
sudo apt install git python3-venv        # 第一次才需要
git clone https://github.com/Aaron031002/software-testing_final-project.git
cd software-testing_final-project
bash scripts/setup_wsl.sh                # 建立虛擬環境，套件版本固定在 requirements.lock
bash scripts/fetch_upstream.sh           # 取得 UPSTREAM_COMMIT 指定的 boltons
```

### 2. 執行

| 指令 | 做什麼 | 預期結果 |
| --- | --- | --- |
| `bash scripts/py.sh -m pytest tests_tooling` | 工具自己的測試 | 27 passed |
| `bash scripts/property_tests.sh` | Hypothesis 性質測試 | 17 passed |
| `bash scripts/demo.sh` | Demo：注入一個 bug，比較兩組測試 | 一組 missed，一組 CAUGHT |
| `bash scripts/py.sh -m bt.measure baseline_doctest C/rep1 D/rep1_round1` | 量測測試組，每組約 30 秒 | 0.8314、0.8725、0.9651 |
| `bash scripts/py.sh -m bt.report` | 產生 `results/summary.md` | 總表 |

### 3. 用在新的測試上

1. `bash scripts/py.sh -m bt.generate prompts --arm C` 產生 prompt。
2. 把 prompt 交給 LLM，完整回應存成 `llm_raw/C/rep4/<模組>.md`。
3. `bash scripts/py.sh -m bt.generate ingest --arm C --rep 4` 擷取測試。
4. `bash scripts/py.sh -m bt.measure C/rep4` 量測。
5. `bash scripts/py.sh -m bt.generate feedback --rep 4 --round 1` 產生突變回饋的 prompt。

LLM 的回應沒有辦法逐字重現，所以原始回應都存在 `llm_raw/`，從那裡開始的每一步都可以重跑。系統沒有 `ensurepip` 又不能用 `apt` 時，可以把 pip 的 wheel 路徑傳給 `setup_wsl.sh`。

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
