# 待決策頁（HTML 選單 → JSON 回覆）

> 正本：`Jaosnwings/claude-workflow` 的 `decision/`。各專案的 `docs/decision/` 是複製（版本記在 `docs/decision/VERSION`），不要在專案裡改，改正本再用 `sync.sh` 同步。
> 2026-12-02 car_light_system 首次加入（v1）；2026-12-04 Jason 決定定成所有專案的標準並升 v2（決策 20261204-claude-workflow-standard）。

## 什麼時候出決策頁、什麼時候出卡片（Jason 2026-12-30，2027-01-01 補充）

> Jason 2026-12-30（語音）：「決策頁只在我跟你用桌面版 Claude App 對應的時候自動出以後打開到 Chrome，但是呢，只要是用對話串的，不用出決策頁。請直接出卡片，在對話串讓我選擇。」

> Jason 2027-01-01（語音）：「再加一個規則……像那個決策是比較多的，而且比較重要的，單獨在修的 PR 裡面的決策比較複雜，一定要出 Decision HTML 放在 Claude App，剩下的可以跳卡片給我選擇。」

**先看是不是多題、重要或複雜的決策**：多題、重要或複雜的決策＝①同一次要問 3 題以上；②做了不能復原，或動到正式站、權限／登入、金額／薪資、資料表結構、對外發訊息；③單獨一批、單獨一個 PR、圓桌或新功能計畫裡的決策（選項互相牽連、要看圖比較）。這類不論在哪裡工作，**一定出 HTML 決策頁**（照本檔格式與第 3 步：存到筆電、用 Chrome 開好；在對話串工作時也把頁面附在對話串，寫一句「有 N 項等你決定」）。不確定算不算，就出決策頁。

其他決定照下表：

| 在哪裡跟 Jason 工作 | 要他決定的事怎麼問 |
|---|---|
| **對話串**：claude.ai 網頁／手機的對話、專案 thread、雲端 session | **不出決策頁**（多題、重要、複雜的除外）。直接在對話串出選擇卡片（例如 `request_decision`），一題一張：背景、每個選項的得失、標出建議的那個。他在卡片上選的、或在對話串打字回的，等同他本人同意；結論照第 6 步留紀錄（寫卡片或訊息的連結當決策出處）。 |
| **桌面版 App**：Jason 用 Claude 桌面版 App 跟你對話 | 照本檔出 HTML 決策頁，存到筆電並用 Chrome 開好（第 3 步）。 |

- 其他文件（六關、open issues、正規化天條等）寫「出決策頁」的地方，在對話串裡照上面分：多題、重要、複雜的出決策頁，其他出卡片。
- 不論哪一種，都不要只在對話或 issue 裡用文字列問題。
- 下面的頁面格式、檢查與回覆 JSON 規則不變，用在桌面版 App 與對話串裡的多題、重要、複雜決策。

## 每一題長什麼樣（v3，Jason 2026-12-10）

每一題分左右兩半：

| 左半邊：讓 Jason 選 | 右半邊：讓 Jason 看懂 |
|---|---|
| **問題描述**（`problem`）：這題要決定什麼，一兩句。<br>**前因後果**（`background`）：因為什麼、造成什麼、現況，附連結。<br>**影響**（`impact`）：選了／不選會怎樣、會動到哪裡。<br>**★ Claude 建議選 X**（`recommended`＋`suggestion` 理由）。<br>**選項**（`options`，至少兩個，各附 `impact`、`action`）。 | **截圖、示意圖或 SVG**（`visuals`，至少一張）：這件事做了會長什麼樣、要改哪裡、流程怎麼走。<br>每個選項也可以各放一張（`options[].visual`），右邊會標「選項 A」「★ 建議」。 |

- **圖的優先順序**（Jason 2026-12-12：頁面沒有範例圖他看不懂問題）：
  1. **實際畫面的截圖**（`kind: "screenshot"`）：這題講的畫面、錯誤、資料表、現場狀況，有現成截圖或自己能截到（例如登入測試站截圖）就一定先放。
  2. 真的截不到才用 **SVG 示意圖**（`kind: "svg"`：流程圖、前後對照、版面示意、時間軸）或 **原始文件的截圖**（`kind: "source"`：規格書、PDF、表單、對方來信那一頁），並在題目寫 `no_screenshot` 說明為什麼沒有實際畫面（例如「畫面還沒做出來」）。
  - 頁面會在圖上標「實際畫面／原始文件／示意圖」，截圖排最前面。
- 圖寫法：`{"kind": "screenshot", "src": "data:image/png;base64,…", "caption": "…"}`、`{"kind": "source", "src": "…", "caption": "…"}` 或 `{"kind": "svg", "svg": "<svg …>…</svg>", "caption": "…"}`（`src` 也可以是和頁面放一起的相對路徑；要單檔傳給 Jason 就用 data URL）。圖說寫這張圖在講什麼。
- 圖裡不放密碼、金鑰、個資。

## 檔案

| 檔案 | 用途 |
|---|---|
| `decision_template.html` | 決策頁範本（v3，每題左右兩半）。複製後只改 `<script id="decision-data">` 裡的 JSON。不需網路，瀏覽器直接開 |
| `decision.schema.json` | 頁面資料（`decision-page/v3`）與回覆（`decision-answer/v2`）的 JSON Schema，也接受舊版 |
| `check_decision.py` | 檢查頁面資料、讀回覆並印出摘要 |

## v3 跟 v2 差在哪

- 每題多必填 `problem`（問題描述），`background` 寫成前因後果。
- 每題右半邊至少一張圖（`visuals` 或選項的 `visual`），每張標 `kind`；沒有 `screenshot` 的題目要寫 `no_screenshot`（v3.2 起，只檢查頁面時會擋；連回覆一起檢查時只提醒）。
- 建議改成選項上方一條「★ Claude 建議選 X」＋理由。
- 回覆 JSON 格式不變（`decision-answer/v2`），每項多帶 `problem`。

## v2 跟 v1 差在哪

頁面外觀與操作**完全一樣**。差別在匯出的回覆 JSON：

- 最上面多 `instructions_for_claude`：照 status 怎麼做的固定說明。
- 多 `summary`、`plan`（對應計畫 MD）、`source_page`（頁面路徑）。
- 每項多 `background`、`suggestion`、`recommended`、`irreversible`、`choice_impact`、`choice_action`。

所以 **v2 回覆可以單獨丟給任何一個 Claude session**，不用連頁面一起給。頁面資料可以多填 `plan`、`source_page`，選項可以多填 `action`（選了 Claude 會做什麼）。

## 流程

1. **Claude 做頁面**：複製 `decision_template.html`，檔名 `decision_YYYYMMDD-簡述.html`，`schema` 寫 `decision-page/v3`，把每個待決策事項填進 JSON：
   - `problem` 問題描述：這題要決定什麼。
   - `background` 前因後果：為什麼要決定、現在的狀況、因為什麼造成什麼，附 issue／PR／檔案連結（`refs`）。
   - `visuals` 右半邊的圖，至少一張：有實際畫面先放截圖（`kind: screenshot`），沒有才用 SVG 示意圖（`svg`）或原始文件截圖（`source`）並寫 `no_screenshot`；選項不同樣子時各附 `visual`。
   - `suggestion` Claude 的建議與理由。
   - `impact` 影響：選了會怎樣、不選會怎樣、會動到哪些地方。
   - `options` 至少兩個選項，每個可附 `impact` 與 `action`；`recommended` 指向建議的選項。
   - 做了不能復原的事（寫入實機、部署正式機、刪資料、對外發訊息）標 `irreversible: true`；會擋生產或上線的標 `urgent: true`。
   - 頁面固定提供「其他（自己寫）」「先不決定」「資訊不夠」三個選項、每項備註、整體備註，以及每項與整體的「附圖」（貼上或上傳圖片，3.9 起），不用另外加。
2. **跑檢查**：`python3 docs/decision/check_decision.py decision_xxx.html`，通過才交給 Jason。頁面一律繁體中文（天條，2026-12-14），有簡體字檢查會擋。
3. **交給 Jason**：
   - claude.ai 專案 thread：放在 `/mnt/project-files/decisions/YYYYMMDD-簡述/`，附在回覆裡。
   - 筆電或其他本機 session：放在 repo 的 `docs/decision/pages/`，跟工作 branch 一起 push，在 issue／PR 留言附路徑。
   - **自動下載到筆電並用 Chrome 開啟（Jason 2026-12-22，硬性規定）**：每次交決策頁，都要把頁面存到筆電 LAPTOP-L5238TIU 的 `D:\Devin_project\decisions\<decision_id>\decision_<decision_id>.html`，並在筆電上用 Chrome 開好，Jason 不用自己找檔、下載。
     - 筆電上的本機 session：直接寫檔，再執行 `Start-Process chrome "D:\Devin_project\decisions\<decision_id>\decision_<decision_id>.html"`（PowerShell）。
     - 雲端 session（claude.ai thread、clawnest）：頁面先照上面放好（專案檔案或 push 到工作 branch），再透過 Remote Control（筆電 `D:\Devin_project` 資料夾）在筆電上下載到同一路徑並用 Chrome 開啟。有資料夾存取（直接寫檔到筆電）時可直接寫檔，開 Chrome 仍走 Remote Control。
     - 這兩個動作（寫進 `D:\Devin_project\decisions\`、用 Chrome 開啟）Jason 已規定每次都做，等同他的同意，不用再問；其他筆電上的動作照原本規則。
     - 筆電連不到（Remote Control 沒回應、沒開機）：照原本方式附檔，回覆裡用一句話說沒自動開啟的原因，不要卡住。
   - 回覆只寫一句「有 N 項等你決定」加頁面（已在筆電 Chrome 開啟就註明），不要在對話裡再列一次全部內容。
4. **Jason 填答**：開頁面逐項選擇、寫備註，需要時在「附圖」格按〔上傳圖片〕、拖圖進來，或點格子後按 Ctrl+V 貼上截圖（每格最多 8 張，長邊自動縮到 1600px）。按「匯出 JSON 給 Claude」下載 `decision_<id>_answer.json`（或按「複製 JSON」直接貼進對話）。填到一半關掉沒關係，瀏覽器會暫存；也能用「載入已存 JSON」改之前的答案。
5. **Claude 讀回覆**：`python3 docs/decision/check_decision.py [頁面.html] answer.json` 印出摘要，再照下表動作：

| `status` | Claude 怎麼做 |
|---|---|
| （附圖） | 回覆的 `items[].images`、`general_images` 是 Jason 附的圖（`{name, data_url}`），和備註一樣是他的說明。先跑 `check_decision.py 頁面.html 回覆.json --images 資料夾` 存成檔，讀過圖再動工 |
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
