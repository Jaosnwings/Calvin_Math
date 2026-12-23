## 六關：六個 AI 各做一關（claude-workflow，2026-12-11 Jason 決定）

完整規格在 [Jaosnwings/claude-workflow](https://github.com/Jaosnwings/claude-workflow) 的 `gates/README.md`（同步後是本 repo 的 `docs/gates/README.md`）。照做，不要在這裡改規格。

- 每項工作由六個不同的 AI 實例依序做：① 規劃（Opus）② 計畫審查（Opus）③ 寫程式（Sonnet）④ code review（Opus）⑤ 用 Chrome 登入測試站實測（Sonnet）⑥ 最終裁判（Fable）。主 session 只當主控，不擔任任何一關、不下結論。
- 每關新開 subagent，重做也新開。Jason 原話逐字給，其餘給路徑。審查不看作者理由，⑤ 不看程式，⑥ 看全部並抽查。
- 有新增或更動資料庫：① 計畫逐表寫正規化怎麼符合，③ 交出前、④ review 時都跑 `python3 docs/rules/check_db_normal.py`（天條，2026-12-17）。
- ④ 通過才部署到測試站跑 ⑤；沒有 ⑤ 紀錄不開 ⑥。重做由 ⑥ 定案。每個 PR ③ 最多寫 3 次、① 最多 2 次，用完出決策頁。
- ⑤ 用測試帳號登入測試站（密碼不進 repo）、不碰正式環境、不點會跳 confirm 的按鈕、不刪資料；紀錄只寫文字、不含個資。測試站的部署與測試不用問 Jason。純文件工作不走六關。
- 一次修多張 issue（`docs/issues/README.md`）：一批一個 PR、一份紀錄檔、一次部署，最多 5 張；原話、驗收、⑤、⑥ 逐張列，卡住的那張踢出去。細節見規格第 10 節。
- 每個 PR 一個紀錄檔：`<填：位置，例 docs/gates/YYYY-MM-DD_主題.md>`；③ 第一次 push 後開 draft PR，⑥ 通過才轉 ready，不自己合併。
- 本專案的測試站：`<填：網址與 port、怎麼部署、共用時怎麼排隊、測試帳號名稱與權限>`。
