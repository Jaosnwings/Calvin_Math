"""自然精華講義＋短卷：讀 science/<段考>/講義/<名稱>.yaml，輸出 B5 PDF。

用法（在專案根目錄）：
    uv run python tools/make_science_notes.py science/第三次段考/講義/第1週.yaml
一天一張紙、正反兩面（2026-12-26 圓桌裁決 N4–N7）：
  正面＝上半頁精華講義（關鍵字粗體）、下半頁挖空版（同一段文字，關鍵字變空格，附詞庫），沿中間虛線往後摺就蓋住講義。
  背面＝短卷：選擇題，每題「讀前、讀後」各答一次；前幾題是舊題。
解答頁放在 PDF 最後。輸出前檢查題數、選項、答案；放不下就中止。
"""
from __future__ import annotations

import argparse
import os
import random
import re
import sys

import yaml
from matplotlib.backends.backend_agg import RendererAgg

sys.path.insert(0, os.path.dirname(__file__))
import b5  # noqa: E402
from b5 import GRAY, H, M, T, W  # noqa: E402
from make_science import NO_HEAD, layout, text_width  # noqa: E402

KW = re.compile(r"【(.+?)】")
FOLD = H / 2
INDENT = 0.26
_R = RendererAgg(10, 10, 72)
_CACHE: dict = {}


def cw(ch, size, bold):
    """一個字（或一串英數字）印出來的寬度，英吋。"""
    key = (ch, size, bold)
    if key not in _CACHE:
        prop = (b5.BOLD if bold else b5.FONT).copy()
        prop.set_size(size)
        _CACHE[key] = _R.get_text_width_height_descent(ch, prop, ismath=False)[0] / 72
    return _CACHE[key]


def tokens(line, blank, size):
    """把一行重點拆成 (文字, 粗體, 是否空格, 寬度)；空格整個不拆行。"""
    out = []
    for i, part in enumerate(KW.split(line)):
        if i % 2:
            if blank:
                out.append(("", False, True, max(len(part), 2) * size / 72 * 1.25 + 0.1))
            else:
                out.append((part, True, False, cw(part, size, True)))
        else:
            for tok in re.findall(r"[A-Za-z0-9.°–-]+|.", part):
                out.append((tok, False, False, cw(tok, size, False)))
    return out


def flow(line, blank, size, width):
    """排成多行：[[(x, 文字, 粗體, 是否空格, 寬度)]]。標點不放行首。"""
    rows, row, x = [], [], 0.0
    for text, bold, is_blank, w in tokens(line, blank, size):
        if row and x + w > width and text not in NO_HEAD:
            rows.append(row)
            row, x = [], 0.0
            if text.isspace():
                continue
        row.append((x, text, bold, is_blank, w))
        x += w
    rows.append(row)
    return rows


def draw_points(fig, points, blank, top, bottom):
    """在 top 到 bottom 之間畫編號重點，字級自動縮到放得下。回傳最後一行的 y。"""
    width = W - 2 * M - INDENT
    for size in (10.5, 10, 9.5, 9, 8.5, 8):
        lead = size / 72 * (1.75 if blank else 1.5)
        blocks = [flow(p, blank, size, width) for p in points]
        gap = 0.045
        if sum(len(b) for b in blocks) * lead + gap * len(blocks) <= top - bottom:
            break
    else:
        raise SystemExit("重點太多，半頁放不下：" + points[0][:12])
    y = top
    for i, rows in enumerate(blocks, 1):
        for r, row in enumerate(rows):
            y -= lead
            if r == 0:
                T(fig, M, y, f"{i}.", size=size)
            for x, text, bold, is_blank, w in row:
                if is_blank:
                    b5.hline(fig, y - 0.03, M + INDENT + x + 0.04, M + INDENT + x + w - 0.04, color="black", lw=0.7)
                else:
                    T(fig, M + INDENT + x, y, text, size=size, bold=bold)
        y -= gap
    return y


def header(fig, data, d):
    T(fig, M, H - 0.5, f"{data['章名'][d['章']]}｜{d['節']}", size=10, color="#222222")
    T(fig, W - M, H - 0.5, f"課本 {d['頁']}", size=10, bold=True, ha="right")
    b5.hline(fig, H - 0.6, color="#888888")


def notes_page(book, data, d):
    fig = b5.new_page()
    header(fig, data, d)
    T(fig, M, H - 0.9, f"第 {d['天']} 天　{d['節']}　精華講義", size=13, bold=True)
    T(fig, W - M, H - 0.9, "日期：＿＿＿＿", size=9, ha="right")
    T(fig, M, H - 1.13, f"先做背面的「讀前」→ 翻課本 {d['頁']} 看{d['看圖']} → 讀這半頁 → 往後摺，填下半頁 → 做背面的「讀後」",
      size=8, color=GRAY)
    draw_points(fig, d["重點"], False, H - 1.2, FOLD + 0.12)

    b5.hline(fig, FOLD, x0=0.15, x1=W - 0.15, color="#666666", lw=0.7, ls=(0, (4, 3)))
    T(fig, W / 2, FOLD - 0.13, "沿虛線往後摺，蓋住上面的講義", size=7.5, color=GRAY, ha="center")
    T(fig, M, FOLD - 0.42, "蓋住講義，填填看", size=11.5, bold=True)
    T(fig, W - M, FOLD - 0.42, "填完翻回來，用紅筆對答案；錯的不要塗掉", size=8.5, color=GRAY, ha="right")

    # 詞庫：關鍵字打亂，重複的標次數
    words = [w for p in d["重點"] for w in KW.findall(p)]
    uniq = sorted(set(words))
    random.Random(f"bank-{d['天']}").shuffle(uniq)
    bank = "　".join(w if words.count(w) == 1 else f"{w}（{words.count(w)} 次）" for w in uniq)
    size = 9
    lines, line = [], ""
    for item in bank.split("　"):
        if line and text_width(line + "　" + item, size) > W - 2 * M - 0.75:
            lines.append(line)
            line = item
        else:
            line = f"{line}　{item}" if line else item
    lines.append(line)
    box_h = 0.2 * len(lines) + 0.14
    b5.box(fig, M, 0.52, W - 2 * M, box_h, color="#888888")
    T(fig, M + 0.08, 0.52 + box_h - 0.21, "詞庫", size=size, bold=True)
    for k, ln in enumerate(lines):
        T(fig, M + 0.6, 0.52 + box_h - 0.21 - 0.2 * k, ln, size=size)

    draw_points(fig, d["重點"], True, FOLD - 0.5, 0.52 + box_h + 0.08)
    b5.footer(fig, "Calvin 複習｜自然精華講義", book.n + 1)
    book.add(fig)


def quiz_page(book, data, d):
    qs = d["舊題"] + d["新題"]
    fig = b5.new_page()
    header(fig, data, d)
    T(fig, M, H - 0.9, f"第 {d['天']} 天　{d['節']}　短卷", size=13, bold=True)
    T(fig, W - M, H - 0.9, f"讀前：＿＿ / {len(qs)}　　讀後：＿＿ / {len(qs)}", size=10, ha="right")
    T(fig, M, H - 1.13, "每題答兩次：讀講義之前先猜，寫在「前」；讀完、填完挖空再答一次，寫在「後」。猜的打「？」。",
      size=8.5, color=GRAY)
    size, width = 10.5, W - 2 * M - 0.36
    lead = size / 72 * 1.62
    blocks = []
    for it in qs:
        rows = layout(it, size, width)
        rows[0][0] = (0, rows[0][0][1].replace("（　　）", "前（　　）後（　　）　", 1))
        if text_width(rows[0][0][1], size) > width:          # 加了「前、後」之後第一行太長就重排
            it2 = dict(it, q="前（　　）後（　　）　" + it["q"])
            rows = layout(it2, size, width)
            rows[0][0] = (0, rows[0][0][1].replace("（　　）前", "前", 1))
        blocks.append(rows)
    heads = ([("複習前幾天的", len(d["舊題"]))] if d["舊題"] else []) + [("今天這一節", len(d["新題"]))]
    top, bottom = H - 1.3, 0.6
    need = sum(len(b) for b in blocks) * lead + 0.3 * len(heads)
    gap = min((top - bottom - need) / len(qs), 0.42)
    if gap < 0.1:
        raise SystemExit(f"第 {d['天']} 天短卷放不下一頁")
    y, i = top, 0
    for title, n in heads:
        y -= 0.3
        T(fig, M, y + 0.05, title, size=10, bold=True, color="#333333")
        for rows in blocks[i:i + n]:
            i += 1
            y -= gap
            for r, row in enumerate(rows):
                y -= lead
                if r == 0:
                    T(fig, M, y + lead * 0.28, f"({i})", size=size)
                for x, text in row:
                    T(fig, M + 0.36 + x, y + lead * 0.28, text, size=size)
    b5.footer(fig, "Calvin 複習｜自然短卷", book.n + 1)
    book.add(fig)


def answer_page(book, data):
    fig = b5.new_page()
    T(fig, M, H - 0.5, "自然｜短卷解答", size=10, color="#222222")
    T(fig, W - M, H - 0.5, data["出處"], size=10, bold=True, ha="right")
    b5.hline(fig, H - 0.6, color="#888888")
    y = H - 0.7
    T(fig, M, y - 0.25, "挖空版的答案就是同一張紙上半頁的粗體字。", size=9, color=GRAY)
    y -= 0.35
    for d in data["天"]:
        y -= 0.34
        T(fig, M, y, f"第 {d['天']} 天　{d['節']}", size=10, bold=True)
        T(fig, M + 2.4, y, f"課本 {d['頁']}", size=8, color=GRAY)
        y -= 0.25
        ans = "　".join(f"({i}) {it['answer']}" for i, it in enumerate(d["舊題"] + d["新題"], 1))
        T(fig, M, y, ans, size=10)
    b5.footer(fig, "Calvin 複習｜解答", book.n + 1)
    book.add(fig)


def check(data):
    for d in data["天"]:
        for i, it in enumerate(d["舊題"] + d["新題"], 1):
            where = f"第 {d['天']} 天第 {i} 題"
            if len(it["options"]) != 4 or len(set(it["options"])) != 4:
                raise SystemExit(f"{where}：要有 4 個不重複的選項")
            if it["answer"] not in list("ABCD"):
                raise SystemExit(f"{where}：答案要是 A–D")
        if not any(KW.search(p) for p in d["重點"]):
            raise SystemExit(f"第 {d['天']} 天沒有關鍵字")
        letters = [it["answer"] for it in d["舊題"] + d["新題"]]
        print(f"第 {d['天']} 天 {d['節']}：重點 {len(d['重點'])} 條、空格 {sum(len(KW.findall(p)) for p in d['重點'])} 個、"
              f"題目 {len(letters)} 題、答案 {''.join(letters)}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("yaml")
    a = ap.parse_args()
    with open(a.yaml, encoding="utf-8") as f:
        data = yaml.safe_load(f)
    check(data)
    path = os.path.join(os.path.dirname(os.path.abspath(a.yaml)), data["輸出"] + ".pdf")
    book = b5.Book(path)
    for d in data["天"]:
        notes_page(book, data, d)
        quiz_page(book, data, d)
    answer_page(book, data)
    print(f"{path}：{len(data['天'])} 天，共 {book.close()} 頁")


if __name__ == "__main__":
    main()
