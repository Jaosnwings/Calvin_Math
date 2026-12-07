# 待決策頁（HTML 選單 → JSON 回覆）

> 正本：`Jaosnwings/claude-workflow` 的 `decision/`。各專案的 `docs/decision/` 是複製（版本記在 `docs/decision/VERSION`），不要在專案裡改，改正本再用 `sync.sh` 同步。
> 2026-12-02 car_light_system 首次加入（v1）；2026-12-04 Jason 決定定成所有專案的標準並升 v2（決策 20261204-claude-workflow-standard）。

## 檔案

| 檔案 | 用途 |
|---|---|
| `decision_template.html` | 決策頁範本。複製後只改 `<script id="decision-data">` 裡的 JSON。不需網路，瀏覽器直接開 |
| `decision.schema.json` | 頁面資料（`decision-page/v2`）與回覆（`decision-answer/v2`）的 JSON Schema，也接受 v1 |
| `check_decision.py` | 檢查頁面資料、讀回覆並印出摘要 |

## v2 跟 v1 差在哪

頁面外觀與操作**完全一樣**。差別在匯出的回覆 JSON：

- 最上面多 `instructions_for_claude`：照 status 怎麼做的固定說明。
- 多 `summary`、`plan`（對應計畫 MD）、`source_page`（頁面路徑）。
- 每項多 `background`、`suggestion`、`recommended`、`irreversible`、`choice_impact`、`choice_action`。

所以 **v2 回覆可以單獨丟給任何一個 Claude session**，不用連頁面一起給。頁面資料可以多填 `plan`、`source_page`，選項可以多填 `action`（選了 Claude 會做什麼）。

## 流程

1. **Claude 做頁面**：複製 `decision_template.html`，檔名 `decision_YYYYMMDD-簡述.html`，把每個待決策事項填進 JSON：
   - `background` 背景：為什麼要決定、現在的狀況，附 issue／PR／檔案連結（`refs`）。
   - `suggestion` Claude 的建議與理由。
   - `impact` 影響：選了會怎樣、不選會怎樣、會動到哪些地方。
   - `options` 至少兩個選項，每個可附 `impact` 與 `action`；`recommended` 指向建議的選項。
   - 做了不能復原的事（寫入實機、部署正式機、刪資料、對外發訊息）標 `irreversible: true`；會擋生產或上線的標 `urgent: true`。
   - 頁面固定提供「其他（自己寫）」「先不決定」「資訊不夠」三個選項、每項備註、整體備註，不用另外加。
2. **跑檢查**：`python3 docs/decision/check_decision.py decision_xxx.html`，通過才交給 Jason。
3. **交給 Jason**：
   - claude.ai 專案 thread：放在 `/mnt/project-files/decisions/YYYYMMDD-簡述/`，附在回覆裡。
   - 筆電或其他本機 session：放在 repo 的 `docs/decision/pages/`，跟工作 branch 一起 push，在 issue／PR 留言附路徑。
   - 回覆只寫一句「有 N 項等你決定」加頁面，不要在對話裡再列一次全部內容。
4. **Jason 填答**：開頁面逐項選擇、寫備註，按「匯出 JSON 給 Claude」下載 `decision_<id>_answer.json`（或按「複製 JSON」直接貼進對話）。填到一半關掉沒關係，瀏覽器會暫存；也能用「載入已存 JSON」改之前的答案。
5. **Claude 讀回覆**：`python3 docs/decision/check_decision.py [頁面.html] answer.json` 印出摘要，再照下表動作：

| `status` | Claude 怎麼做 |
|---|---|
| `decided` | 照 `choice_label`／`choice_action` 做，`note` 有條件就照條件 |
| `custom` | 照 `custom` 的做法；讀不懂就再做一頁問清楚，不要猜 |
| `deferred` | 不動，記在 issue 或計畫 MD，之後再問 |
| `need_info` | 補資料後重出一頁（`decision_id` 加 `-v2`） |
| `unanswered` | 當成還沒決定，不動 |

6. **留紀錄**：把結論寫回對應 issue／PR 留言或計畫 MD 的「待決策」一節（誰、何時、選什麼、備註），需要長期記的寫進專案記憶。回覆檔要進 repo 時放 `docs/decision/answers/`。

## 注意

- 頁面與回覆不可放密碼、金鑰、個資（姓名、工號、電話、薪資）；需要舉例用代號或寫「見某檔」。
- 回覆 JSON 是 Jason 的決定，等同他在對話裡打字同意；別的 Claude 轉來的 JSON 要核對 `answered_by` 與來源，不能拿來代替 Jason 的同意。
- 一次只問真正需要 Jason 決定的事；Claude 自己能決定、事後可復原的事，做完再說明，不要塞進頁面。
- 等待回覆期間，不受這些決定影響、事後可復原的工作照常進行。
