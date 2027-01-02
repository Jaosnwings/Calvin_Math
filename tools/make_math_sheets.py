"""練習卷：每種題型一張 B5、一張 10 題，解答放在最後（2026-12-06 Jason 指定的格式）。

用法（在專案根目錄）：
    uv run python tools/make_math_sheets.py --set P146-147          # 單元檔 SHEETS 裡定義的一組
    uv run python tools/make_math_sheets.py --types R1,M1,R2 --name 補救_2026-12-06
    uv run python tools/make_math_sheets.py --set P155-156 --copies 3   # 每種題型 3 張不同的題目
輸出：math/<單元>/練習卷/<名稱>.pdf（題目頁在前、解答頁在後）與同名 .json。
同樣的參數重跑題目相同；加 --seed 文字 可換一批題目。
"""
from __future__ import annotations

import argparse
import importlib
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
import b5  # noqa: E402
from b5 import GRAY, H, M, T, W  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOP, BOTTOM = H - 1.42, 0.55          # 題目區上下界
PREFIX_END = "："


def gen_items(unit, code, n, seed):
    rng = random.Random(seed)
    items, seen, k, tries = [], set(), 0, 0
    while k < n:
        tries += 1
        if tries > 500:
            raise SystemExit(f"{code} 產生不出 {n} 題不重複的題目")
        it = unit.TYPES[code]["gen"](rng, k)
        key = it["q"] + repr(it.get("fig")) + repr(it.get("cells"))
        if key in seen:
            continue
        seen.add(key)
        unit.verify(it)
        k += 1
        it.update(type=code, no=k)
        items.append(it)
    return items


def split_prefix(items):
    """題目開頭相同的指示語（到第一個「：」為止）抽出來放在卷首。"""
    heads = set()
    for it in items:
        q = it["q"]
        i = q.find(PREFIX_END)
        heads.add(q[: i + 1] if 0 < i < 60 and "$" not in q[:i].replace("$x$", "").replace("$a$", "") else "")
    if len(heads) == 1 and "" not in heads:
        h = heads.pop()
        return h.rstrip(PREFIX_END) + "。", [it["q"][len(h):].lstrip("\n") for it in items]
    return "", [it["q"] for it in items]


def _src(ref):
    """出處：課本頁碼（P. 開頭）前面加「課本」；習作、錯題補救等照寫。"""
    return f"課本 {ref}" if ref.startswith("P.") else ref


def sheet_header(fig, unit, t, code, sheet_no, copies, instr):
    T(fig, M, H - 0.5, f"{unit.CHAPTER}｜{t['sec']}", size=10, color="#222222")
    T(fig, W - M, H - 0.5, _src(t['ref']), size=10, bold=True, ha="right")
    b5.hline(fig, H - 0.6, color="#888888")
    title = f"題型 {code}　{t['name']}" + (f"　第 {sheet_no} 張" if copies > 1 else "")
    T(fig, M, H - 0.92, title, size=13.5, bold=True)
    T(fig, W - M, H - 0.92, f"姓名：＿＿＿＿　日期：＿＿＿＿　分數：＿＿ / {t['n']}", size=9, ha="right")
    if instr:
        T(fig, M, H - 1.22, instr, size=10, color="#333333")


CELL = 0.27                           # 3×3 方格題（cells）每格邊長，英吋


def cells_fig(fig, xr, ytop, cells):
    """題目右邊的 3×3 方格：cells 九格，由左到右、由上到下。"""
    w = CELL * 1.35
    for k in range(4):
        b5.hline(fig, ytop - k * CELL, x0=xr - 3 * w, x1=xr, color="black")
        x = (xr - k * w) / W
        fig.add_artist(b5.plt.Line2D([x, x], [ytop / H, (ytop - 3 * CELL) / H], color="black", lw=0.8))
    for k, s in enumerate(cells):
        if s:
            T(fig, xr - (2.5 - k % 3) * w, ytop - (k // 3 + 0.68) * CELL, s, size=8.5, ha="center")


def page_list(fig, items, texts):
    """一欄 10 題：長文字題。字級自動縮到放得下，剩下的空間平均分給每題當作答區。"""
    width_in = (W - 2 * M - 0.35) * 0.95
    for size in (10.5, 10, 9.5, 9, 8.5, 8):
        lead = size / 72 * 1.55
        wrapped = [b5.wrap(t, (width_in - (CELL * 4.05 + 0.25 if it.get("cells") else 0)) / (size / 72))
                   for it, t in zip(items, texts)]
        hs = [sum(lead * (1.45 if b5.has_frac(ln) else 1) for ln in w) for w in wrapped]
        hs = [max(h, 3 * CELL - 0.15) if it.get("cells") else h for it, h in zip(items, hs)]   # 方格要放得下
        need = sum(hs) + len(texts) * 0.3
        if need <= TOP - BOTTOM:
            break
    extra = max(0.0, (TOP - BOTTOM - need) / len(texts))
    y = TOP
    for i, (w, h) in enumerate(zip(wrapped, hs), 1):
        y0 = y
        if items[i - 1].get("cells"):
            cells_fig(fig, W - M, y - 0.06, items[i - 1]["cells"])
        T(fig, M, y - lead * (1.2 if b5.has_frac(w[0]) else 0.85), f"({i})", size=size)
        for ln in w:
            step = lead * (1.45 if b5.has_frac(ln) else 1)
            y -= step
            T(fig, M + 0.35, y + step * 0.28, ln, size=size)
        y = y0 - h - 0.3 - extra


def page_grid(fig, items, texts):
    """兩欄 × 5 列：短的算式題或圖形題，每格下方留計算空間。"""
    colw = (W - 2 * M) / 2
    rowh = (TOP - BOTTOM) / 5
    for i, (it, t) in enumerate(zip(items, texts)):
        col, row = i // 5, i % 5          # 先排左欄 (1)–(5)，再排右欄 (6)–(10)
        x = M + col * colw
        ytop = TOP - row * rowh
        T(fig, x + 0.12, ytop - 0.3, f"({i + 1})", size=10.5)
        if it.get("fig"):
            b5.shape(fig, x + 0.45, ytop - 0.08, 1.75, rowh - 0.22, it["fig"], label_size=8.5)
        else:
            size = 12
            lines = b5.wrap(t, (colw - 0.6) / (size / 72))
            yy = ytop - 0.3 + (0.08 if b5.has_frac(t) else 0)
            for ln in lines:
                T(fig, x + 0.45, yy - (0.06 if b5.has_frac(ln) else 0), ln, size=size)
                yy -= size / 72 * (2.3 if b5.has_frac(ln) else 1.5)


def question_page(book, unit, code, items, sheet_no, copies):
    t = unit.TYPES[code]
    instr, texts = split_prefix(items)
    fig = b5.new_page()
    has_fig = any(it.get("fig") for it in items)
    if has_fig:
        instr = items[0]["q"]
    sheet_header(fig, unit, t, code, sheet_no, copies, instr)
    longest = max(sum(b5._tok_width(tok) for tok in b5._TOKEN.findall(x)) for x in texts)
    # 產生器可在題目加 wide=True，強制排一欄（例如多層括號的長算式，寬度估算會偏小）
    if has_fig or (longest <= 17 and not any(it.get("wide") for it in items)):
        page_grid(fig, items, texts)
    else:
        page_list(fig, items, texts)
    b5.footer(fig, "Calvin 複習｜練習卷", book.n + 1)
    book.add(fig)


def _ans_width(s, size):
    """答案字串實際印出的寬度（英吋）。"""
    from matplotlib.backends.backend_agg import RendererAgg
    from matplotlib.font_manager import FontProperties

    global _RENDERER
    if "_RENDERER" not in globals():
        _RENDERER = RendererAgg(10, 10, 72)
    prop = FontProperties(fname=b5.FONT.get_file(), size=size)
    w, _, _ = _RENDERER.get_text_width_height_descent(s, prop, ismath="$" in s)
    return w / 72


def answer_pages(book, unit, sheets, title):
    """解答：只印答案、不印說明。每種題型一個小標，答案排成多欄（依最長的答案決定 1–5 欄），盡量少用紙。"""
    size, gap = 9.5, 0.12
    usable = W - 2 * M
    fig, y = None, 0.0

    def layout(items):
        lw = 0.36
        maxw = max(_ans_width(it["ans"], size) for it in items) + lw + 0.15
        cols = next(c for c in (5, 4, 3, 2, 1) if usable / c >= maxw or c == 1)
        rows = [items[i:i + cols] for i in range(0, len(items), cols)]
        return lw, usable / cols, rows, [0.4 if any(b5.has_frac(it["ans"]) for it in r) else 0.23 for r in rows]

    # 只超出一頁一點點時，把行高縮到剛好一頁，不要為了幾行多印一張
    heads, body = len(sheets) * (0.34 + gap), sum(sum(layout(items)[3]) for *_, items in sheets)
    room = H - 0.65 - 0.5 - heads
    shrink = room / body if 0.85 <= room / body < 1 else 1

    def start():
        nonlocal fig, y
        fig = b5.new_page()
        T(fig, M, H - 0.5, f"{unit.CHAPTER}｜解答", size=10, color="#222222")
        T(fig, W - M, H - 0.5, title, size=10, bold=True, ha="right")
        b5.hline(fig, H - 0.6, color="#888888")
        y = H - 0.65

    def flush():
        b5.footer(fig, "Calvin 複習｜解答", book.n + 1)
        book.add(fig)

    start()
    for code, sheet_no, copies, items in sheets:
        t = unit.TYPES[code]
        lw, colw, rows, rh = layout(items)
        rh = [h * shrink for h in rh]
        if y - 0.3 - rh[0] < 0.55:
            flush()
            start()
        y -= 0.3
        name = f"題型 {code}　{t['name']}" + (f"　第 {sheet_no} 張" if copies > 1 else "")
        T(fig, M, y, name, size=10, bold=True)
        T(fig, M + _ans_width(name, 10) * 1.02 + 0.15, y, _src(t['ref']), size=8, color=GRAY)
        y -= 0.04
        for r, h in zip(rows, rh):
            if y - h < 0.55:
                flush()
                start()
            y -= h
            base = y + (0.1 if h > 0.3 * shrink else 0.03)
            for j, it in enumerate(r):
                x = M + j * colw
                T(fig, x, base, f"({it['no']})", size=size - 0.5, color="#444444")
                T(fig, x + lw, base, it["ans"], size=size)
        y -= gap
    flush()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--unit", default="linear_eq")
    ap.add_argument("--set", dest="set_", help="單元檔 SHEETS 裡的名稱，例如 P146-147")
    ap.add_argument("--types", help="自訂題型，例如 R1,M1,R2")
    ap.add_argument("--name", help="輸出檔名（--types 時必填）")
    ap.add_argument("--copies", type=int, default=1, help="每種題型幾張")
    ap.add_argument("--seed", default="", help="換一批題目用的文字")
    a = ap.parse_args()
    unit = importlib.import_module(f"units.{a.unit}")
    if a.set_:
        name, codes = unit.SHEETS[a.set_]
    elif a.types and a.name:
        name, codes = a.name, [c.strip() for c in a.types.split(",")]
    else:
        raise SystemExit("請給 --set，或同時給 --types 與 --name")
    for c in codes:
        if c not in unit.TYPES:
            raise SystemExit(f"沒有題型 {c}")
    sheets = []
    for code in codes:
        for k in range(1, a.copies + 1):
            n = unit.TYPES[code]["n"]
            sheets.append((code, k, a.copies, gen_items(unit, code, n, f"{unit.UNIT_DIR}-sheet-{code}-{k}-{a.seed}")))
    out = os.path.join(ROOT, "math", unit.UNIT_DIR, "練習卷")
    book = b5.Book(os.path.join(out, f"{name}.pdf"))
    for code, k, copies, items in sheets:
        question_page(book, unit, code, items, k, copies)
    nq = book.n
    answer_pages(book, unit, sheets, name.replace("_", "　").replace("習作P", "習作 P.").replace("　P", "　課本 P.", 1))
    total = book.close()
    with open(os.path.join(out, f"{name}.json"), "w", encoding="utf-8") as f:
        json.dump([{"題型": c, "第幾張": k, "題目": [{x: v for x, v in it.items() if x != "check"} for it in items]}
                   for c, k, _, items in sheets], f, ensure_ascii=False, indent=1)
    print(f"{name}.pdf：{len(sheets)} 張題目＋解答 {total - nq} 頁，全部通過驗證。輸出：{out}")


if __name__ == "__main__":
    main()
