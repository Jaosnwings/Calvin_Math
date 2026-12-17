# 計畫 MD＋執行 prompt JSON

> 正本：`Jaosnwings/claude-workflow` 的 `prompt/` 與 `plans/`。各專案放在 `docs/prompt/`（schema、檢查程式）與 `docs/plans/`（範本）。

## 兩個檔、兩種讀者

| 檔 | 給誰 | 位置 |
|---|---|---|
| 計畫 `YYYY-MM-DD_主題.md` | Jason（人） | `docs/plans/` |
| 執行 prompt `YYYY-MM-DD_主題.prompt.json` | Claude | 同目錄、同名 |

- **計畫 MD** 寫背景、做法、待決策、驗收、風險。範本：`docs/plans/_TEMPLATE.md`。
- **prompt JSON**（`run-prompt/v1`）只寫「做什麼、做到哪、不能做什麼」：`goal`、`read_first`、`steps`（每步有 `done_when`）、`constraints`、`acceptance`、`deliverables`、`stop_and_ask`、`model`、`report_to`。背景用 `plan` 連到 MD，不要重抄。範本：`docs/plans/_TEMPLATE.prompt.json`。
- 有決策頁的，把回覆 JSON 路徑放進 `decisions`，執行的 Claude 照裡面的決定做。

## 什麼時候要出

- 超過一個 PR、要開圓桌、或要交給另一個 session／另一台機器做的工作。
- 一般小修不用。

## 流程

1. 寫計畫 MD。
2. 有要 Jason 決定的事就出決策頁（見 `docs/decision/README.md`），等回覆；同時做不受影響、可復原的部分。
3. 把決定寫回計畫 MD 的「待決策」表，寫 prompt JSON。
4. 跑 `python3 docs/prompt/check_prompt.py docs/plans/xxx.prompt.json`。計畫與 prompt 一律繁體中文（天條，2026-12-14），有簡體字檢查會擋。
5. 開工時把 prompt JSON 丟給執行的 session（同一個 thread、另一個 session、筆電 Claude Code 都可以）。
6. 做完照 `report_to` 回報，計畫 MD 的 `status` 改成 `done`。

## 注意

不放密碼、token、個資。prompt JSON 不能取代 Jason 對不可復原動作的同意：`stop_and_ask` 列到的情況一定要停下來問。
