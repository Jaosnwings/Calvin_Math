# rules：各專案一律遵守的天條

本資料夾的規則會被 `sync.sh` 複製到專案的 `docs/rules/`，專案 `CLAUDE.md` 用 `@docs/rules/<檔名>` 匯入，Claude Code 開工時自動讀全文（決策 20261217-db-normalization-rule D2）。

| 檔案 | 內容 |
|---|---|
| `db-normalization.md` | 資料庫正規化三原則（1NF／2NF／3NF）、例外、舊表處理（Jason 2026-12-17） |
| `check_db_normal.py` | 檢查這次新增或改過的 DB 檔有沒有違反正規化；有更動或新增 DB 都要跑 |

新增一條規則：放進本資料夾、在 `CLAUDE.snippet.md` 加一行 `@docs/rules/<檔名>`、升 `VERSION`、寫 `CHANGELOG.md`，再對各專案跑 `sync.sh` 開 PR。
