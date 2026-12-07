"""讀 紀錄/作答紀錄.csv，印出各題型答對率與錯因統計。

用法：uv run python tools/stats.py [--since 2026-12-01]
CSV 欄位：日期,單元,來源,題號,題型,對錯,錯因,錯在哪一步,孩子的答案,正確答案
對錯：對／錯／未完成。錯因：粗心／觀念不會／不知如何下手／待確認（答對留空）。
"""
from __future__ import annotations

import argparse
import csv
import os
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(ROOT, "紀錄", "作答紀錄.csv")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--since", default="")
    a = ap.parse_args()
    from units import linear_eq as unit

    rows = [r for r in csv.DictReader(open(LOG, encoding="utf-8-sig")) if r["日期"] >= a.since]
    by = defaultdict(list)
    for r in rows:
        by[r["題型"]].append(r)
    ok = sum(r["對錯"] == "對" for r in rows)
    print(f"共 {len(rows)} 題，答對 {ok} 題（{ok * 100 // max(len(rows), 1)}%）\n")
    print(f"{'題型':6s}{'答對':>8s}  名稱／主要錯因")
    for code in sorted(by, key=lambda c: sum(r["對錯"] == "對" for r in by[c]) / len(by[c])):
        rs = by[code]
        good = sum(r["對錯"] == "對" for r in rs)
        name = unit.TYPES[code]["name"] if code in unit.TYPES else ""
        why = Counter(r["錯因"] for r in rs if r["對錯"] != "對" and r["錯因"])
        tail = "；".join(f"{k}×{v}" for k, v in why.most_common())
        print(f"{code:6s}{good:>5d}/{len(rs):<3d} {name}　{tail}")
    print("\n錯因合計：", dict(Counter(r["錯因"] for r in rows if r["錯因"])))


if __name__ == "__main__":
    main()
