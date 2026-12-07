"""英文單字練習（B5、附解答）：A 選擇題（看英文選中文、看中文選英文）、B 句子填空。

用法：
    uv run python tools/make_english.py english/<單元>/words.json [--seed 1] [--out 資料夾]
words.json：{"title": "單元名", "words": [{"en","pos","zh","sentence"}]}
sentence 用 ___ 標出空格；沒有 sentence 的字，填空題改成「看中文拼出英文」。
輸出：與 words.json 同資料夾的 <單元名>_題目.pdf、<單元名>_解答.pdf。
"""
from __future__ import annotations

import argparse
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
import b5  # noqa: E402
from b5 import GRAY, H, M, T, W  # noqa: E402

ABCD = "ABCD"


def build(words, seed):
    rng = random.Random(seed)
    mc, fill = [], []
    order = words[:]
    rng.shuffle(order)
    for i, w in enumerate(order):
        en2zh = i % 2 == 0
        key = "zh" if en2zh else "en"
        pool = [o[key] for o in words if o[key] != w[key]]
        opts = rng.sample(pool, min(3, len(pool))) + [w[key]]
        rng.shuffle(opts)
        stem = f"{w['en']}　({w.get('pos', '')})" if en2zh else f"{w['zh']}　({w.get('pos', '')})"
        mc.append(dict(stem=stem, opts=opts, ans=ABCD[opts.index(w[key])], full=f"{w['en']} {w['zh']}"))
    order = words[:]
    rng.shuffle(order)
    for w in order:
        hint = f"{w['en'][0]}{'_' * (len(w['en']) - 1)}"
        if w.get("sentence"):
            q = w["sentence"].replace("___", "________")
            fill.append(dict(q=q, hint=f"（{w['zh']}，{hint}）", ans=w["en"]))
        else:
            fill.append(dict(q=f"{w['zh']}　({w.get('pos', '')})", hint=f"（{hint}）", ans=w["en"]))
    return mc, fill


class Flow:
    def __init__(self, book, title, kind):
        self.book, self.title, self.kind = book, title, kind
        self.fig = None

    def page(self):
        if self.fig is not None:
            self.end()
        self.fig = b5.new_page()
        b5.header(self.fig, f"英文單字｜{self.title}", self.kind)
        self.y = H - 0.95

    def need(self, h):
        if self.fig is None or self.y - h < 0.7:
            self.page()

    def end(self):
        b5.footer(self.fig, f"Calvin 複習｜英文單字 {self.kind}", self.book.n + 1)
        self.book.add(self.fig)
        self.fig = None


def render(path_q, path_a, title, mc, fill):
    bq = b5.Book(path_q)
    f = Flow(bq, title, "題目")
    f.page()
    T(f.fig, M, f.y, f"{title}　單字練習", size=16, bold=True)
    T(f.fig, W - M, f.y, "日期：＿＿＿＿　答對：＿＿ / " + str(len(mc) + len(fill)), size=10, ha="right")
    f.y -= 0.5
    T(f.fig, M, f.y, "A. 選擇題：選出正確的意思或單字", size=12, bold=True)
    for i, it in enumerate(mc, 1):
        f.need(0.95)
        f.y -= 0.42
        T(f.fig, M, f.y, f"(　　) {i}. {it['stem']}", size=12)
        f.y -= 0.32
        cw = (W - 2 * M - 0.7) / 4
        for k, o in enumerate(it["opts"]):
            T(f.fig, M + 0.7 + cw * k, f.y, f"({ABCD[k]}) {o}", size=10.5)
    f.need(1.6)
    f.y -= 0.6
    T(f.fig, M, f.y, "B. 填空題：依提示填入正確的單字", size=12, bold=True)
    for i, it in enumerate(fill, 1):
        lines = b5.wrap(f"{i}. {it['q']}", (W - 2 * M) / (12 / 72.0))
        f.need(0.34 * len(lines) + 0.5)
        f.y -= 0.12
        for ln in lines:
            f.y -= 0.34
            T(f.fig, M, f.y, ln, size=12)
        f.y -= 0.27
        T(f.fig, M + 0.3, f.y, it["hint"], size=9.5, color=GRAY)
    f.end()
    bq.close()

    ba = b5.Book(path_a)
    f = Flow(ba, title, "解答")
    f.page()
    T(f.fig, M, f.y, "A. 選擇題", size=12, bold=True)
    for i, it in enumerate(mc, 1):
        f.need(0.3)
        f.y -= 0.3
        T(f.fig, M, f.y, f"{i}. ({it['ans']})　{it['full']}", size=11)
    f.need(0.9)
    f.y -= 0.5
    T(f.fig, M, f.y, "B. 填空題", size=12, bold=True)
    for i, it in enumerate(fill, 1):
        f.need(0.3)
        f.y -= 0.3
        T(f.fig, M, f.y, f"{i}. {it['ans']}", size=11)
    f.end()
    ba.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("words")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--out")
    a = ap.parse_args()
    data = json.load(open(a.words, encoding="utf-8"))
    out = a.out or os.path.dirname(os.path.abspath(a.words))
    mc, fill = build(data["words"], a.seed)
    render(os.path.join(out, f"{data['title']}_題目.pdf"), os.path.join(out, f"{data['title']}_解答.pdf"),
           data["title"], mc, fill)
    print(f"{data['title']}：選擇 {len(mc)} 題、填空 {len(fill)} 題，輸出 {out}")


if __name__ == "__main__":
    main()
