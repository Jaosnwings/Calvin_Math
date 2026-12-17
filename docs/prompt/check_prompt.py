#!/usr/bin/env python3
"""檢查執行 prompt（run-prompt/v1）。

用法：
  python3 docs/prompt/check_prompt.py 計畫.prompt.json [更多.prompt.json ...]

會檢查：必填欄位、prompt_id 格式、steps 的 id 不重複且 depends_on 指得到、
plan 檔是否存在（相對於目前目錄，也就是 repo 根目錄）、有沒有疑似密碼或 token、
prompt 與計畫 MD 有沒有簡體字（天條，Jason 2026-12-14：產出一律繁體中文）。
只用標準函式庫。正本在 Jaosnwings/claude-workflow 的 prompt/。
"""
import json
import os
import re
import sys

REQ = ("schema", "prompt_id", "title", "repo", "plan", "goal", "steps",
       "constraints", "acceptance", "deliverables", "stop_and_ask")
LISTS = ("constraints", "acceptance", "deliverables", "stop_and_ask")
SECRET = re.compile(r"(password|passwd|secret|token|api[_-]?key)\s*[:=]\s*\S{6,}", re.I)


def simplified_hits(path):
    """天條（2026-12-14）：產出一律繁體中文。用同層 ../lang/check_zh_hant.py 找簡體字。
    回傳 (簡體字清單, 找不到檢查程式時的提醒)。"""
    import importlib.util
    import os
    lang = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lang", "check_zh_hant.py")
    if not os.path.exists(lang):
        return [], "找不到 ../lang/check_zh_hant.py，沒檢查簡體字（重跑 sync.sh）"
    sys.dont_write_bytecode = True  # 不在 docs/lang/ 留 __pycache__
    spec = importlib.util.spec_from_file_location("check_zh_hant", lang)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    text = open(path, encoding="utf-8").read()
    return sorted(set(c for line in text.split("\n") if mod.IGNORE_MARK not in line
                      for c in line if c in mod.S2T)), None


def check(path):
    err = []
    try:
        p = json.load(open(path, encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        return [f"讀不到 JSON：{e}"]
    for k in REQ:
        if not p.get(k):
            err.append(f"缺 {k}")
    if p.get("schema") and p["schema"] != "run-prompt/v1":
        err.append("schema 應為 run-prompt/v1")
    if p.get("prompt_id") and not re.match(r"^[0-9]{8}-[a-z0-9-]+$", p["prompt_id"]):
        err.append("prompt_id 格式應為 YYYYMMDD-簡述（小寫英數與 -）")
    for k in LISTS:
        if k in p and not isinstance(p[k], list):
            err.append(f"{k} 要是清單")
    ids = []
    for i, s in enumerate(p.get("steps") or []):
        sid = s.get("id") or f"#{i}"
        for k in ("id", "do", "done_when"):
            if not s.get(k):
                err.append(f"步驟 {sid}: 缺 {k}")
        if sid in ids:
            err.append(f"步驟 {sid}: id 重複")
        ids.append(sid)
    for s in p.get("steps") or []:
        for d in s.get("depends_on") or []:
            if d not in ids:
                err.append(f"步驟 {s.get('id')}: depends_on {d} 不存在")
    plan = p.get("plan")
    if plan and not os.path.exists(plan):
        err.append(f"找不到計畫檔 {plan}（請在 repo 根目錄執行）")
    if SECRET.search(json.dumps(p, ensure_ascii=False)):
        err.append("疑似含密碼或 token，請移除")
    targets = [path] + ([plan] if plan and os.path.exists(plan) else [])
    for t in targets:
        bad, miss = simplified_hits(t)
        if bad:
            err.append(f"{t} 有簡體字 {''.join(bad)}，產出一律繁體中文（跑 docs/lang/check_zh_hant.py 看在哪一行）")
        if miss:
            print(f"⚠ {miss}")
            break
    return err


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    bad = 0
    for path in argv:
        errs = check(path)
        if errs:
            bad += 1
            for e in errs:
                print(f"✗ {path}: {e}")
        else:
            print(f"✓ {path} 檢查通過")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
