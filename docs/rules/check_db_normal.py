#!/usr/bin/env python3
"""檢查資料庫變更有沒有違反正規化三原則（claude-workflow 天條，Jason 2026-12-17）。

用法：
  python3 docs/rules/check_db_normal.py                 # 檢查這個 branch 新增或改過的 DB 檔（和主線比）
  python3 docs/rules/check_db_normal.py --base origin/main
  python3 docs/rules/check_db_normal.py 檔案或目錄 [...]   # 指定檔案（目錄會遞迴找 .sql）

什麼時候跑：只要有新增或更動資料庫（migration、建表 SQL、ORM model），交出前（六關 ③）
和 code review 時（六關 ④）都要跑。規則全文見同資料夾 db-normalization.md。

會檢查的檔：.sql（跳過 .down.sql）、Python ORM model（檔內有 Column( 或 mapped_column(）。
只看這次新增或改過的檔；舊表不動，舊 migration 不會被拿出來擋（legacy 記在 docs/db/正規化待辦.md）。

錯誤（回傳 1，要改掉）：
  1NF-PK    CREATE TABLE 沒有主鍵
  1NF-LIST  欄位存清單：名稱是 xxx_ids／xxx_list／xxx_csv，或註解寫「逗號／分隔／comma」
  1NF-REP   重複欄位群：同一張表有 xxx_1、xxx_2（或 xxx1、xxx2）
  1NF-JSON  JSON 欄位沒有註解說明理由（JSON 不能拿來存一對多關聯）
提醒（不擋，但 ②④ 要人工判斷）：
  2NF?      複合主鍵的表，有欄位只依賴主鍵的一部分（例：主鍵 (std_id, class_id) 又存 class_name）
  3NF?      同一張表有 xxx_id（不是本表主鍵）又有 xxx_name／xxx_title 等，可能是遞移依賴；
            確定是快照（開立當下的值）就在欄位註解寫「快照」
  JSON      有註解的 JSON 欄位，確認只是整包讀寫、不拿來查詢或 JOIN

例外：該行加 `db-normal-ignore: 理由`（理由必填；屬於效能反正規化的，要先有 Jason 同意的決策頁）。
只用標準函式庫。正本在 Jaosnwings/claude-workflow 的 rules/，各專案 docs/rules/ 是複製。
"""
import os
import re
import subprocess
import sys

IGNORE = re.compile(r"db-normal-ignore\s*[:：]\s*\S")
LIST_NAME = re.compile(r"(_ids|_list|_csv|ids)$", re.I)
LIST_COMMENT = re.compile(r"逗號|分隔|comma|以,|用,", re.I)
REP = re.compile(r"^(.*?[a-z])_?(\d+)$", re.I)
REF_ID = re.compile(r"^(.+)_id$", re.I)
DERIVED = ("name", "title", "label", "phone", "tel", "email", "addr", "address", "desc")
SNAPSHOT = re.compile(r"快照|snapshot", re.I)
SKIP_DIRS = {".git", "node_modules", "vendor", "vendor-source", "__pycache__", ".venv"}
NOT_COLUMN = re.compile(r"^(primary|unique|key|index|constraint|foreign|fulltext|check|spatial)\b", re.I)


def strip_comments(sql):
    sql = re.sub(r"/\*.*?\*/", lambda m: "\n" * m.group(0).count("\n"), sql, flags=re.S)
    return re.sub(r"(--|#)[^\n]*", "", sql)


def split_top(s, sep=","):
    out, depth, buf, q = [], 0, "", None
    for ch in s:
        if q:
            buf += ch
            if ch == q:
                q = None
            continue
        if ch in "'\"`":
            q = ch
        elif ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        if ch == sep and depth == 0:
            out.append(buf)
            buf = ""
        else:
            buf += ch
    if buf.strip():
        out.append(buf)
    return out


def col_of(defn):
    d = defn.strip()
    if not d or NOT_COLUMN.match(d):
        return None
    m = re.match(r"[`\"]?(\w+)[`\"]?\s+(\w+)", d)
    if not m:
        return None
    cm = re.search(r"comment\s+'((?:[^'\\]|\\.)*)'", d, re.I)
    return {"name": m.group(1), "type": m.group(2).lower(), "comment": cm.group(1) if cm else "",
            "pk": bool(re.search(r"primary\s+key", d, re.I)), "text": d}


def line_of(raw, needle):
    """needle 第一次出現在「不是註解」的那一行（Python 先找 `needle =`）；找不到就回 0。"""
    py = re.compile(r"^\s+" + re.escape(needle) + r"\s*[:=]")
    for i, ln in enumerate(raw.splitlines(), 1):
        if py.search(ln):
            return i
    pat = re.compile(r"(?<![\w])" + re.escape(needle) + r"(?![\w])")
    for i, ln in enumerate(raw.splitlines(), 1):
        t = ln.strip()
        if t.startswith(("--", "#", "/*", "*")):
            continue
        if pat.search(ln):
            return i
    return 0


def check_columns(path, raw, table, cols, issues, creating, has_pk):
    lines = raw.splitlines()

    def ignored(c):
        ln = line_of(raw, c["name"])
        return ln and IGNORE.search(lines[ln - 1]), ln

    if creating and not has_pk:
        issues.append(("錯", path, line_of(raw, table), "1NF-PK", f"表 {table} 沒有主鍵"))
    groups = {}
    names = {c["name"].lower() for c in cols}
    for c in cols:  # 欄位那一行的行尾註解（-- 或 #）也算說明
        ln = line_of(raw, c["name"])
        tail = re.search(r"(--|#)(.*)$", lines[ln - 1]) if ln else None
        if tail:
            c["comment"] = (c["comment"] + " " + tail.group(2)).strip()
    for c in cols:
        ign, ln = ignored(c)
        if ign:
            continue
        n = c["name"]
        if LIST_NAME.search(n) or LIST_COMMENT.search(c["comment"]):
            issues.append(("錯", path, ln, "1NF-LIST", f"{table}.{n} 像是存清單；改成子表一筆一列"))
        m = REP.match(n)
        if m:
            groups.setdefault(m.group(1).lower(), []).append((n, ln))
        if c["type"] == "json":
            if not c["comment"]:
                issues.append(("錯", path, ln, "1NF-JSON", f"{table}.{n} 是 JSON 但沒註解理由"))
            else:
                issues.append(("提醒", path, ln, "JSON", f"{table}.{n} 確認只整包讀寫、不查詢不 JOIN"))
        r = REF_ID.match(n)
        part_key = c["pk"] and c.get("composite")
        if r and (not c["pk"] or part_key):
            pre = r.group(1).lower()
            for d in DERIVED:
                other = f"{pre}_{d}"
                if other in names:
                    oc = next(x for x in cols if x["name"].lower() == other)
                    if not SNAPSHOT.search(oc["comment"]) and not ignored(oc)[0]:
                        if part_key:
                            issues.append(("提醒", path, ignored(oc)[1], "2NF?",
                                           f"{table} 的 {oc['name']} 只依賴複合主鍵的一部分 {n}；搬回 {pre} 的主表"))
                        else:
                            issues.append(("提醒", path, ignored(oc)[1], "3NF?",
                                           f"{table} 有 {n} 又有 {oc['name']}；不是快照就只存外鍵、用 JOIN 取"))
    for pre, items in groups.items():
        if len(items) >= 2:
            issues.append(("錯", path, items[0][1], "1NF-REP",
                           f"{table} 重複欄位群 {', '.join(i[0] for i in items)}；改成子表"))


def check_sql(path, issues):
    raw = open(path, encoding="utf-8", errors="replace").read()
    sql = strip_comments(raw)
    for stmt in split_top(sql, ";"):
        s = stmt.strip()
        m = re.match(r"create\s+(?:temporary\s+)?table\s+(?:if\s+not\s+exists\s+)?([`\"\w.]+)\s*\((.*)\)", s, re.I | re.S)
        if m:
            table = m.group(1).replace("`", "")
            if re.search(r"\blike\b", s[:m.start(2)], re.I):
                continue
            parts = split_top(m.group(2))
            cols = [c for c in (col_of(p) for p in parts) if c]
            pkcols = [c["name"].lower() for c in cols if c["pk"]]
            for p in parts:
                pm = re.match(r"\s*(?:constraint\s+\S+\s+)?primary\s+key\s*\(([^)]*)\)", p, re.I)
                if pm:
                    pkcols += [x.strip(" `\"").lower() for x in pm.group(1).split(",")]
            for c in cols:
                c["pk"] = c["name"].lower() in pkcols
                c["composite"] = len(pkcols) > 1
            has_pk = bool(pkcols)
            check_columns(path, raw, table, cols, issues, True, has_pk)
            continue
        m = re.match(r"alter\s+table\s+([`\"\w.]+)\s+(.*)", s, re.I | re.S)
        if m:
            table = m.group(1).replace("`", "")
            cols = []
            for p in split_top(m.group(2)):
                a = re.match(r"\s*(?:add|modify|change)\s+(?:column\s+)?(?:if\s+not\s+exists\s+)?(.*)", p, re.I | re.S)
                if a:
                    body = a.group(1)
                    if re.match(r"\s*change\b", p, re.I):
                        body = re.sub(r"^[`\"]?\w+[`\"]?\s+", "", body.strip(), count=1)
                    c = col_of(body)
                    if c:
                        cols.append(c)
            check_columns(path, raw, table, cols, issues, False, True)


def check_py(path, issues):
    raw = open(path, encoding="utf-8", errors="replace").read()
    if "Column(" not in raw and "mapped_column(" not in raw:
        return
    for cls in re.finditer(r"^class\s+(\w+)\(.*?\):\n((?:[ \t]+.*\n|\n)*)", raw, re.M):
        body = cls.group(2)
        cols = []
        for m in re.finditer(r"^\s+(\w+)\s*(?::[^=\n]*)?=\s*(?:sa\.|db\.)?(?:Column|mapped_column)\((.*)\)\s*$", body, re.M):
            args = m.group(2)
            cm = re.search(r"comment\s*=\s*[\"']([^\"']*)", args)
            typ = "json" if re.search(r"\bJSON\b", args) else "other"
            cols.append({"name": m.group(1), "type": typ, "comment": cm.group(1) if cm else "",
                         "pk": "primary_key=True" in args, "text": m.group(0)})
        if cols:
            has_pk = any(c["pk"] for c in cols) or "__table_args__" in body
            check_columns(path, raw, cls.group(1), cols, issues, True, has_pk)


def changed_files(base):
    def git(*a):
        return subprocess.run(["git", *a], capture_output=True, text=True).stdout.split("\n")
    if not base:
        for b in ("origin/master", "origin/main", "master", "main"):
            if subprocess.run(["git", "rev-parse", "-q", "--verify", b], capture_output=True).returncode == 0:
                base = b
                break
    files = set()
    if base:
        files |= {f for f in git("diff", "--name-only", "--diff-filter=AM", f"{base}...HEAD") if f}
    files |= {f for f in git("diff", "--name-only", "--diff-filter=AM", "HEAD") if f}
    files |= {f for f in git("ls-files", "--others", "--exclude-standard") if f}
    return base, sorted(f for f in files if os.path.isfile(f))


def wanted(path):
    if SKIP_DIRS & set(path.replace("\\", "/").split("/")):
        return False  # 第三方原始碼（vendor-source 等）不是我們寫的，不檢查
    if path.endswith(".down.sql"):
        return False
    if path.endswith(".sql"):
        return True
    if path.endswith(".py"):
        if os.path.basename(path) == "check_db_normal.py":
            return False
        try:
            t = open(path, encoding="utf-8", errors="replace").read()
        except OSError:
            return False
        return "Column(" in t or "mapped_column(" in t
    return False


def expand(args):
    out = []
    for a in args:
        if os.path.isdir(a):
            for root, dirs, files in os.walk(a):
                dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
                out += [os.path.join(root, f) for f in sorted(files) if f.endswith(".sql") and not f.endswith(".down.sql")]
        else:
            out.append(a)
    return out


def main(argv):
    base = None
    if argv[:1] == ["--base"]:
        base, argv = argv[1], argv[2:]
    if argv:
        files = [f for f in expand(argv)]
        print(f"檢查 {len(files)} 個檔")
    else:
        base, allf = changed_files(base)
        files = [f for f in allf if wanted(f)]
        print(f"和 {base or '（找不到主線，只看未提交的變更）'} 比，這次新增或改過的 DB 檔 {len(files)} 個")
    issues = []
    for f in files:
        (check_py if f.endswith(".py") else check_sql)(f, issues)
    errs = [i for i in issues if i[0] == "錯"]
    for kind, path, ln, code, msg in issues:
        print(f"{'✗' if kind == '錯' else '⚠'} {path}:{ln} [{code}] {msg}")
    if errs:
        print(f"✗ {len(errs)} 個違反正規化；照 docs/rules/db-normalization.md 改，"
              "真的要例外先出決策頁，再在那一行加 db-normal-ignore: 理由")
        return 1
    print("✓ 沒有發現違反正規化" + ("（有提醒，②④ 要人工確認）" if issues else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
