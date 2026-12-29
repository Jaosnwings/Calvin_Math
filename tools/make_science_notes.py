"""自然精華講義＋短卷：讀 science/<段考>/講義/<名稱>.yaml，輸出 B5 PDF。

用法（在專案根目錄）：
    uv run python tools/make_science_notes.py science/第三次段考/講義/第1週.yaml
一天一張紙、正反兩面（2026-12-26 圓桌裁決 N4–N7；同日 Jason 指定講義要圖文並茂、由圖去記內容）：
  正面＝上半頁圖解講義（重點標在圖上，關鍵字粗體）、下半頁同一張圖的填空版（關鍵字變底線，附詞庫），
        沿中間虛線往後摺就蓋住上面的圖。圖在 tools/science_note_figs.py，YAML 每天用「圖」指定。
  背面＝短卷：選擇題，一題一個括號（2026-12-26 Jason：不要「前、後」兩個括號）；前幾題是舊題。
解答頁與「文字重點整理」（YAML 的重點全文）放在 PDF 最後。輸出前檢查題數、選項、答案、圖上的關鍵字；放不下就中止。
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
from science_note_figs import FH, KEY, NOTE_FIGS, Pen  # noqa: E402

TITLE = "#1565c0"                     # 標題用的藍色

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


def draw_points(fig, points, blank, top, bottom, sizes=(10.5, 10, 9.5, 9, 8.5, 8)):
    """在 top 到 bottom 之間畫編號重點，字級自動縮到放得下。回傳最後一行的 y。"""
    width = W - 2 * M - INDENT
    for size in sizes:
        lead = size / 72 * (1.75 if blank else 1.5)
        blocks = [flow(p, blank, size, width) for p in points]
        gap = 0.045
        if sum(len(b) for b in blocks) * lead + gap * len(blocks) <= top - bottom + 0.01:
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
                    T(fig, M + INDENT + x, y, text, size=size, bold=bold, color=KEY if bold else "black")
        y -= gap
    return y


def header(fig, data, d):
    T(fig, M, H - 0.5, f"{data['章名'][d['章']]}｜{d['節']}", size=10, color="#222222")
    T(fig, W - M, H - 0.5, src(d), size=10, bold=True, ha="right")
    b5.hline(fig, H - 0.6, color="#888888")


def word_bank(fig, words, seed):
    """詞庫：關鍵字打亂，重複的標次數。回傳框的上緣 y。"""
    uniq = sorted(set(words))
    random.Random(seed).shuffle(uniq)
    items = [w if words.count(w) == 1 else f"{w}（{words.count(w)} 次）" for w in uniq]
    size = 8.5
    lines, line = [], ""
    for item in items:
        if line and text_width(line + "　" + item, size) > W - 2 * M - 0.7:
            lines.append(line)
            line = item
        else:
            line = f"{line}　{item}" if line else item
    lines.append(line)
    box_h = 0.19 * len(lines) + 0.12
    b5.box(fig, M, 0.5, W - 2 * M, box_h, color="#888888")
    T(fig, M + 0.08, 0.5 + box_h - 0.2, "詞庫", size=size, bold=True)
    for k, ln in enumerate(lines):
        T(fig, M + 0.55, 0.5 + box_h - 0.2 - 0.19 * k, ln, size=size)
    return 0.5 + box_h


def src(d):
    """出處：課本頁碼；沒有課本照片、依參考書寫的那幾節直接寫參考書。"""
    return d["頁"] if d["頁"].startswith("參考書") else f"課本 {d['頁']}"


def notes_page(book, data, d):
    """正面：上半頁圖解講義，下半頁同一張圖的填空版＋詞庫，中間是摺線。"""
    draw = NOTE_FIGS[d["圖"]]
    fig = b5.new_page()
    header(fig, data, d)
    T(fig, M, H - 0.9, f"第 {d['天']} 天　{d['節']}　圖解講義", size=13, bold=True, color=TITLE)
    T(fig, W - M, H - 0.9, "日期：＿＿＿＿", size=9, ha="right")
    T(fig, M, H - 1.13, f"看這張圖，對照{src(d)} 的{d['看圖']} → 沿虛線往後摺，看圖填空 → 翻回來對答案 → 做背面的短卷",
      size=8, color=GRAY)
    draw(Pen(fig, H - 1.24 - FH, False))

    b5.hline(fig, FOLD, x0=0.15, x1=W - 0.15, color="#666666", lw=0.7, ls=(0, (4, 3)))
    T(fig, W / 2, FOLD - 0.12, "沿虛線往後摺，蓋住上面的圖", size=7, color=GRAY, ha="center")
    T(fig, M, FOLD - 0.36, "蓋住上面，看圖填填看", size=11, bold=True, color=TITLE)
    T(fig, W - M, FOLD - 0.36, "填完翻回來，用紅筆對答案；錯的不要塗掉", size=8, color=GRAY, ha="right")
    pen = Pen(fig, FOLD - 0.44 - FH, True)
    draw(pen)
    missing = set(pen.words) - {w for p in d["重點"] for w in KW.findall(p)}
    if missing:
        raise SystemExit(f"第 {d['天']} 天：圖上的關鍵字不在「重點」裡：{'、'.join(sorted(missing))}")
    if word_bank(fig, pen.words, f"bank-{d['天']}") > FOLD - 0.44 - FH + 0.02:
        raise SystemExit(f"第 {d['天']} 天：詞庫太長，碰到圖")
    b5.footer(fig, "Calvin 複習｜自然圖解講義", book.n + 1)
    book.add(fig)


def points_height(points, size):
    lead, width = size / 72 * 1.5, W - 2 * M - INDENT
    return sum(len(flow(p, False, size, width)) * lead + 0.045 for p in points)


def text_pages(book, data):
    """PDF 後面的文字重點整理：每天的重點全文（關鍵字粗體），想看文字或對答案時用。"""
    size, fig, y = 9, None, 0
    for d in data["天"]:
        need = points_height(d["重點"], size) + 0.45
        if fig is None or y - need < 0.55:
            if fig is not None:
                b5.footer(fig, "Calvin 複習｜自然文字重點", book.n + 1)
                book.add(fig)
            fig = b5.new_page()
            T(fig, M, H - 0.5, "自然｜文字重點整理", size=10, color="#222222")
            T(fig, W - M, H - 0.5, data["出處"], size=10, bold=True, ha="right")
            b5.hline(fig, H - 0.6, color="#888888")
            y = H - 0.65
        y -= 0.3
        T(fig, M, y, f"第 {d['天']} 天　{d['節']}", size=10.5, bold=True)
        T(fig, W - M, y, src(d), size=8, color=GRAY, ha="right")
        y = draw_points(fig, d["重點"], False, y - 0.02, y - need, sizes=(size,)) - 0.1
    b5.footer(fig, "Calvin 複習｜自然文字重點", book.n + 1)
    book.add(fig)


def quiz_page(book, data, d):
    qs = d["舊題"] + d["新題"]
    fig = b5.new_page()
    header(fig, data, d)
    T(fig, M, H - 0.9, f"第 {d['天']} 天　{d['節']}　短卷", size=13, bold=True, color=TITLE)
    T(fig, W - M, H - 0.9, f"日期：＿＿＿＿　　得分：＿＿ / {len(qs)}", size=10, ha="right")
    T(fig, M, H - 1.13, "看完正面的圖、填完空再做。答案寫在括號裡，猜的在題號旁打「？」。做完用紅筆對答案，錯的不要塗掉。",
      size=8.5, color=GRAY)
    heads = ([("複習前幾天的", len(d["舊題"]))] if d["舊題"] else []) + [("今天這一節", len(d["新題"]))]
    top, bottom, width = H - 1.3, 0.6, W - 2 * M - 0.36
    for size in (10.5, 10, 9.5, 9):                     # 題目多時字級縮到放得下
        lead = size / 72 * 1.62
        blocks = [layout(it, size, width) for it in qs]
        need = sum(len(b) for b in blocks) * lead + 0.3 * len(heads)
        gap = min((top - bottom - need) / len(qs), 0.42)
        if gap >= 0.1:
            break
    else:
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
    T(fig, M, y - 0.25, "看圖填空的答案就是同一張紙上半頁圖裡的粗體字；每天的文字重點在這份 PDF 的最後。", size=9, color=GRAY)
    y -= 0.35
    for d in data["天"]:
        y -= 0.34
        T(fig, M, y, f"第 {d['天']} 天　{d['節']}", size=10, bold=True)
        T(fig, W - M, y, src(d), size=8, color=GRAY, ha="right")
        y -= 0.25
        x = M
        for i, it in enumerate(d["舊題"] + d["新題"], 1):          # 代號後面印出選項文字，免得看錯行
            text = f"({i}) {it['answer']} {it['options']['ABCD'.index(it['answer'])]}"
            w = text_width(text, 9.5)
            if x > M and x + w > W - M:
                x, y = M, y - 0.23
            T(fig, x, y, text, size=9.5)
            x += w + 0.25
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
        if d.get("圖") not in NOTE_FIGS:
            raise SystemExit(f"第 {d['天']} 天：「圖」要是 {'、'.join(NOTE_FIGS)} 其中之一")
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
    text_pages(book, data)
    print(f"{path}：{len(data['天'])} 天，共 {book.close()} 頁")


if __name__ == "__main__":
    main()
