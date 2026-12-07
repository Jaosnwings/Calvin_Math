#!/usr/bin/env python3
"""檢查待決策頁資料，並讀 Jason 匯出的回覆 JSON。

用法：
  python3 docs/decision/check_decision.py 頁面.html              # 只檢查頁面資料
  python3 docs/decision/check_decision.py 頁面.html 回覆.json    # 檢查回覆並印出摘要
  python3 docs/decision/check_decision.py 回覆.json              # 只讀回覆

只用標準函式庫。正本在 Jaosnwings/claude-workflow 的 decision/，各專案 docs/decision/ 是複製。
接受 v1 與 v2 的頁面與回覆。
"""
import json
import re
import sys

STATUSES = {"decided", "custom", "deferred", "need_info", "unanswered"}
REQ_ITEM = ("id", "title", "background", "suggestion", "impact", "options", "recommended")


def load_page(path):
    text = open(path, encoding="utf-8").read()
    m = re.search(r'<script type="application/json" id="decision-data">(.*?)</script>', text, re.S)
    if not m:
        raise SystemExit(f"{path}: 找不到 <script id=\"decision-data\">")
    return json.loads(m.group(1))


def check_page(p):
    err = []
    if p.get("schema") not in ("decision-page/v1", "decision-page/v2"):
        err.append("schema 應為 decision-page/v2（或舊版 v1）")
    if not re.match(r"^[0-9]{8}-[a-z0-9-]+$", p.get("decision_id", "")):
        err.append("decision_id 格式應為 YYYYMMDD-簡述（小寫英數與 -）")
    for k in ("title", "created_at"):
        if not p.get(k):
            err.append(f"缺 {k}")
    if p.get("created_at") and not re.search(r"(Z|[+-]\d\d:\d\d)$", p["created_at"]):
        err.append("created_at 要帶時區")
    items = p.get("items") or []
    if not items:
        err.append("items 不可為空")
    seen = set()
    for i, it in enumerate(items):
        tag = it.get("id") or f"#{i}"
        for k in REQ_ITEM:
            if not it.get(k):
                err.append(f"{tag}: 缺 {k}")
        if tag in seen:
            err.append(f"{tag}: id 重複")
        seen.add(tag)
        keys = [o.get("key") for o in it.get("options") or []]
        if len(keys) < 2:
            err.append(f"{tag}: 至少要兩個選項")
        if len(set(keys)) != len(keys):
            err.append(f"{tag}: 選項 key 重複")
        if it.get("recommended") and it["recommended"] not in keys:
            err.append(f"{tag}: recommended={it['recommended']} 不在選項裡")
    return err


def check_answer(a, page=None):
    err = []
    if a.get("schema") not in ("decision-answer/v1", "decision-answer/v2"):
        err.append("schema 應為 decision-answer/v2（或舊版 v1）")
    if a.get("schema") == "decision-answer/v2" and not a.get("instructions_for_claude"):
        err.append("v2 回覆缺 instructions_for_claude")
    for it in a.get("items") or []:
        if it.get("status") not in STATUSES:
            err.append(f"{it.get('id')}: status 不認得：{it.get('status')}")
    if page:
        if a.get("decision_id") != page.get("decision_id"):
            err.append(f"decision_id 不符：回覆 {a.get('decision_id')}，頁面 {page.get('decision_id')}")
        pids = {it["id"] for it in page.get("items", [])}
        aids = {it.get("id") for it in a.get("items", [])}
        if pids - aids:
            err.append(f"回覆缺項目：{sorted(pids - aids)}")
        if aids - pids:
            err.append(f"回覆多出頁面沒有的項目：{sorted(aids - pids)}")
    return err


def summary(a, page=None):
    opts = {}
    if page:
        for it in page.get("items", []):
            opts[it["id"]] = {o["key"]: o["label"] for o in it.get("options", [])}
    print(f"決策 {a.get('decision_id')}　{a.get('title', '')}")
    print(f"決策人 {a.get('answered_by', '')}　時間 {a.get('answered_at', '')}")
    for it in a.get("items", []):
        st = it.get("status")
        if st == "decided":
            lab = it.get("choice_label") or opts.get(it["id"], {}).get(it.get("choice"), "")
            what = f"選 {it.get('choice')}. {lab}" + ("（照建議）" if it.get("followed_recommendation") else "（未照建議）")
        elif st == "custom":
            what = f"自訂：{it.get('custom', '')}"
        else:
            what = {"deferred": "先不決定", "need_info": "要求補充資訊", "unanswered": "沒選"}.get(st, st)
        print(f"- {it.get('id')} {it.get('title', '')}：{what}")
        if it.get("choice_action"):
            print(f"    要做：{it['choice_action']}")
        if it.get("irreversible"):
            print("    ⚠ 做了不能復原，動手前再確認時機與目標")
        if it.get("note"):
            print(f"    備註：{it['note']}")
    if a.get("general_note"):
        print(f"整體備註：{a['general_note']}")


def main(argv):
    if not argv or len(argv) > 2:
        print(__doc__)
        return 2
    page = answer = None
    for path in argv:
        if path.endswith(".html"):
            page = load_page(path)
        else:
            answer = json.load(open(path, encoding="utf-8"))
    errs = []
    if page:
        errs += [f"頁面：{e}" for e in check_page(page)]
    if answer:
        errs += [f"回覆：{e}" for e in check_answer(answer, page)]
    for e in errs:
        print("✗", e)
    if answer and not errs:
        summary(answer, page)
    elif page and not errs:
        print(f"✓ 頁面 {page['decision_id']} 檢查通過，共 {len(page['items'])} 項")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
