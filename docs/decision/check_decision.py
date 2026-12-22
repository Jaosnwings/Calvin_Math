#!/usr/bin/env python3
"""檢查待決策頁資料，並讀 Jason 匯出的回覆 JSON。

用法：
  python3 docs/decision/check_decision.py 頁面.html              # 只檢查頁面資料
  python3 docs/decision/check_decision.py 頁面.html 回覆.json    # 檢查回覆並印出摘要
  python3 docs/decision/check_decision.py 回覆.json              # 只讀回覆
  python3 docs/decision/check_decision.py [頁面.html] 回覆.json --images 資料夾
                                                               # 另把 Jason 附的圖存成檔（3.9 起）

只用標準函式庫。正本在 Jaosnwings/claude-workflow 的 decision/，各專案 docs/decision/ 是複製。
接受 v1、v2、v3 的頁面與 v1、v2 的回覆。
新頁面一律用 v3：每題要有 problem（問題描述）、background（前因後果）、impact（影響）、
suggestion（建議與理由）、至少兩個選項與 recommended，以及右半邊至少一張圖
（題目的 visuals，或選項的 visual；svg 或 src）。
v3.2 起每張圖要標 kind，優先順序（Jason 2026-12-12）：
  1. screenshot：實際畫面的截圖（有現成的、或能截到的，一律先用）
  2. 沒有截圖才用 svg（自己畫的示意圖）或 source（原始文件的截圖）
  題目沒有 screenshot 時，要寫 no_screenshot 說明為什麼截不到。
只檢查頁面時這些算錯誤；連回覆一起檢查時只提醒（舊頁面照樣能讀回覆）。
3.9 起（Jason 2026-12-22）：頁面每題與整體備註可貼上／上傳圖片，回覆多 items[].images、
general_images（[{name, data_url}]）。摘要會列出張數；加 --images 資料夾 存成檔，Claude 要先看圖。
3.3 起（天條，Jason 2026-12-14）：頁面有簡體字算錯誤，用 ../lang/check_zh_hant.py 檢查。
"""
import base64
import json
import os
import re
import sys

STATUSES = {"decided", "custom", "deferred", "need_info", "unanswered"}
REQ_ITEM = ("id", "title", "background", "suggestion", "impact", "options", "recommended")
REQ_ITEM_V3 = REQ_ITEM + ("problem",)
PAGE_SCHEMAS = ("decision-page/v1", "decision-page/v2", "decision-page/v3")
KINDS = {"screenshot": "實際畫面截圖", "svg": "示意圖", "source": "原始文件截圖"}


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


def visuals_of(it):
    vs = list(it.get("visuals") or [])
    vs += [o["visual"] for o in it.get("options") or [] if o.get("visual")]
    return vs


def load_page(path):
    text = open(path, encoding="utf-8").read()
    m = re.search(r'<script type="application/json" id="decision-data">(.*?)</script>', text, re.S)
    if not m:
        raise SystemExit(f"{path}: 找不到 <script id=\"decision-data\">")
    return json.loads(m.group(1))


def check_page(p):
    """回傳 (錯誤, 圖的優先順序問題)。"""
    err, pri = [], []
    if p.get("schema") not in PAGE_SCHEMAS:
        err.append("schema 應為 decision-page/v3（舊版 v1、v2 也接受）")
    v3 = p.get("schema") == "decision-page/v3"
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
        for k in (REQ_ITEM_V3 if v3 else REQ_ITEM):
            if not it.get(k):
                err.append(f"{tag}: 缺 {k}")
        for j, v in enumerate(visuals_of(it)):
            if not isinstance(v, dict) or not (v.get("svg") or v.get("src")):
                err.append(f"{tag}: 第 {j + 1} 張圖要有 svg 或 src")
            elif v.get("svg") and "<svg" not in v["svg"]:
                err.append(f"{tag}: 第 {j + 1} 張圖的 svg 不是 <svg> 開頭的內容")
        if v3 and not visuals_of(it):
            err.append(f"{tag}: v3 每題右半邊至少要一張截圖、示意圖或 SVG（visuals 或選項的 visual）")
        if v3 and visuals_of(it):
            for j, v in enumerate(visuals_of(it)):
                if not isinstance(v, dict):
                    continue
                k = v.get("kind")
                if k not in KINDS:
                    pri.append(f"{tag}: 第 {j + 1} 張圖要標 kind（screenshot 實際畫面／svg 示意圖／source 原始文件）")
                elif k == "svg" and not v.get("svg"):
                    pri.append(f"{tag}: 第 {j + 1} 張圖 kind=svg 但沒有 svg")
                elif k in ("screenshot", "source") and not v.get("src"):
                    pri.append(f"{tag}: 第 {j + 1} 張圖 kind={k} 要用 src 放截圖")
            if not any(isinstance(v, dict) and v.get("kind") == "screenshot" for v in visuals_of(it)) \
                    and not it.get("no_screenshot"):
                pri.append(f"{tag}: 有實際畫面就先放截圖（kind=screenshot）；真的截不到，寫 no_screenshot 說明原因")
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
    return err, pri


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
        if it.get("images"):
            print(f"    附圖 {len(it['images'])} 張（加 --images 資料夾 存成檔再看）")
    if a.get("general_note"):
        print(f"整體備註：{a['general_note']}")
    if a.get("general_images"):
        print(f"整體附圖 {len(a['general_images'])} 張（加 --images 資料夾 存成檔再看）")


def save_images(a, folder):
    """把回覆裡的附圖（data URL）存成檔，回傳存下的路徑。"""
    os.makedirs(folder, exist_ok=True)
    out = []
    groups = [(it.get("id", "item"), it.get("images") or []) for it in a.get("items", [])]
    groups.append(("general", a.get("general_images") or []))
    for gid, imgs in groups:
        for n, img in enumerate(imgs, 1):
            m = re.match(r"data:image/(\w+);base64,(.*)", (img or {}).get("data_url", ""), re.S)
            if not m:
                continue
            ext = "jpg" if m.group(1) == "jpeg" else m.group(1)
            path = os.path.join(folder, f"{gid}_{n}.{ext}")
            with open(path, "wb") as f:
                f.write(base64.b64decode(m.group(2)))
            out.append(path)
    return out


def main(argv):
    img_dir = None
    if "--images" in argv:
        i = argv.index("--images")
        if i + 1 >= len(argv):
            print(__doc__)
            return 2
        img_dir = argv[i + 1]
        argv = argv[:i] + argv[i + 2:]
    if not argv or len(argv) > 2:
        print(__doc__)
        return 2
    page = answer = page_path = None
    for path in argv:
        if path.endswith(".html"):
            page = load_page(path)
            page_path = path
        else:
            answer = json.load(open(path, encoding="utf-8"))
    errs, warns = [], []
    if page:
        e, pri = check_page(page)
        errs += [f"頁面：{x}" for x in e]
        # 只檢查頁面（交出前）時，圖的優先順序算錯誤；讀回覆時只提醒，舊頁面不擋
        (warns if answer else errs).extend(f"頁面：{x}" for x in pri)
        bad, miss = simplified_hits(page_path)
        if bad:
            (warns if answer else errs).append(
                "頁面：有簡體字 " + "".join(bad) + "，產出一律繁體中文（跑 ../lang/check_zh_hant.py 看在哪一行）")
        if miss:
            warns.append(f"頁面：{miss}")
    if answer:
        errs += [f"回覆：{e}" for e in check_answer(answer, page)]
    for e in errs:
        print("✗", e)
    for w in warns:
        print("⚠", w)
    if answer and not errs:
        summary(answer, page)
        if img_dir:
            for p in save_images(answer, img_dir):
                print(f"  存圖：{p}")
    elif page and not errs:
        print(f"✓ 頁面 {page['decision_id']} 檢查通過，共 {len(page['items'])} 項")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
