"""自然練習卷：讀 science/<單元>/<名稱>.yaml，輸出 B5 PDF（題目頁在前、解答頁在最後）。

用法（在專案根目錄）：
    uv run python tools/make_science.py science/第三次段考/練習卷/4-1_4-2_植物的運輸_P106-117.yaml
版面照 CLAUDE.md「練習卷 PDF 固定格式」：一張 10 題、題目區不加格框、解答只給答案。
輸出前檢查題數、空格數與答案數、選項是否重複；放不下就中止，不輸出 PDF。
"""
from __future__ import annotations

import argparse
import os
import re
import sys

import yaml

sys.path.insert(0, os.path.dirname(__file__))
import b5  # noqa: E402
import science_figs  # noqa: E402
from b5 import GRAY, H, M, T, W  # noqa: E402
from make_math_sheets import _ans_width as text_width  # noqa: E402

TOP, BOTTOM = H - 1.12, 0.55
BLANK = "＿＿"
BLANK_PRINT = "＿＿＿＿"
INDENT = 0.36
NO_HEAD = set("，。？、！：；）」』")
NO_TAIL = set("（「『")
TOKEN = re.compile(r"＿+|[①-⑳][^①-⑳　]*|[A-Za-z0-9.]+(?: ?mL)?|.", re.S)


def check(data):
    for s in data["卷"]:
        code, qs = s["代號"], s["題目"]
        if len(qs) != 10:
            raise SystemExit(f"{code} 有 {len(qs)} 題，應為 10 題")
        for i, it in enumerate(qs, 1):
            where = f"{code} 第 {i} 題"
            if "options" in it:
                if len(it["options"]) != 4 or len(set(it["options"])) != 4:
                    raise SystemExit(f"{where}：要有 4 個不重複的選項")
                if it["answer"] not in list("ABCD"):
                    raise SystemExit(f"{where}：答案要是 A–D")
            elif it["q"].count(BLANK) != len(it["answer"]):
                raise SystemExit(f"{where}：空格 {it['q'].count(BLANK)} 個，答案 {len(it['answer'])} 個")


def wrap(text, width, size):
    """依實際字寬換行；空格與「①…」這類項目不拆開，標點不放行首。"""
    lines, line = [], ""
    for tok in TOKEN.findall(text):
        if line and tok not in NO_HEAD and text_width(line + tok, size) > width:
            carry = ""
            while line and line[-1] in NO_TAIL:
                line, carry = line[:-1], line[-1] + carry
            lines.append(line.rstrip("　 "))
            line = carry + ("" if tok.isspace() else tok)
        else:
            line += tok
    lines.append(line)
    return lines


def layout(it, size, width):
    """一題排成 [(行內容 [(x, 文字)])]。"""
    if "options" not in it:
        text = it["q"].replace(BLANK, BLANK_PRINT)
        return [[(0, ln)] for ln in wrap(text, width, size)]
    rows = [[(0, ln)] for ln in wrap("（　　）" + it["q"], width, size)]
    opts = [f"({k}) {o}" for k, o in zip("ABCD", it["options"])]
    widest = max(text_width(o, size) for o in opts) + 0.25
    cols = 4 if widest <= width / 4 else 2 if widest <= width / 2 else 1
    for i in range(0, 4, cols):
        rows.append([(j * width / cols, o) for j, o in enumerate(opts[i:i + cols])])
    if widest > width:
        raise SystemExit(f"選項太長：{it['q']}")
    return rows


def question_page(book, data, s):
    fig = b5.new_page()
    T(fig, M, H - 0.5, f"{data['章']}｜{s['節']}", size=10, color="#222222")
    T(fig, W - M, H - 0.5, f"課本 {s['頁']}", size=10, bold=True, ha="right")
    b5.hline(fig, H - 0.6, color="#888888")
    T(fig, M, H - 0.92, f"{s['代號']}　{s['名稱']}", size=13.5, bold=True)
    T(fig, W - M, H - 0.92, "姓名：＿＿＿＿　日期：＿＿＿＿　分數：＿＿ / 10", size=9, ha="right")

    draw, fig_h = science_figs.FIGS[s["圖"]["名稱"]]
    before = s["圖"]["放在第幾題前"]
    width = W - 2 * M - INDENT
    for size in (11, 10.5, 10, 9.5):
        lead = size / 72 * 1.62
        blocks = [layout(it, size, width) for it in s["題目"]]
        need = sum(len(b) for b in blocks) * lead + fig_h
        gap = (TOP - BOTTOM - need) / 10
        if gap >= 0.13:
            break
    else:
        raise SystemExit(f"{s['代號']} 放不下一頁")
    gap = min(gap, 0.4)
    y = TOP
    for i, rows in enumerate(blocks, 1):
        if i == before:
            draw(fig, y - fig_h, fig_h)
            y -= fig_h
        y -= gap
        for r, row in enumerate(rows):
            y -= lead
            if r == 0:
                T(fig, M, y + lead * 0.28, f"({i})", size=size)
            for x, text in row:
                T(fig, M + INDENT + x, y + lead * 0.28, text, size=size)
    b5.footer(fig, "Calvin 複習｜練習卷", book.n + 1)
    book.add(fig)


def answer_page(book, data):
    size, usable = 9.5, W - 2 * M
    fig = b5.new_page()
    T(fig, M, H - 0.5, f"{data['章']}｜解答", size=10, color="#222222")
    T(fig, W - M, H - 0.5, data["出處"], size=10, bold=True, ha="right")
    b5.hline(fig, H - 0.6, color="#888888")
    y = H - 0.65
    for s in data["卷"]:
        y -= 0.32
        name = f"{s['代號']}　{s['名稱']}"
        T(fig, M, y, name, size=10, bold=True)
        T(fig, M + text_width(name, 10) * 1.02 + 0.15, y, f"課本 {s['頁']}", size=8, color=GRAY)
        # 依序往右排，放不下就換行
        x, y = M, y - 0.25
        for i, it in enumerate(s["題目"], 1):
            a = it["answer"] if isinstance(it["answer"], str) else "、".join(it["answer"])
            if it.get("options"):                              # 選擇題：代號後面印出選項文字，免得看錯
                a = f"{a} {it['options']['ABCD'.index(a)]}"
            text = f"({i}) {a}"
            w = text_width(text, size)
            if x > M and x + w > M + usable:
                x, y = M, y - 0.23
            T(fig, x, y, text, size=size)
            x += w + 0.28
        y -= 0.1
    if y < 0.55:
        raise SystemExit("解答放不下一頁")
    b5.footer(fig, "Calvin 複習｜解答", book.n + 1)
    book.add(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("yaml")
    a = ap.parse_args()
    with open(a.yaml, encoding="utf-8") as f:
        data = yaml.safe_load(f)
    check(data)
    path = os.path.join(os.path.dirname(os.path.abspath(a.yaml)), data["輸出"] + ".pdf")
    book = b5.Book(path)
    for s in data["卷"]:
        question_page(book, data, s)
    answer_page(book, data)
    print(f"{path}：{len(data['卷'])} 張題目＋解答，共 {book.close()} 頁")


if __name__ == "__main__":
    main()
