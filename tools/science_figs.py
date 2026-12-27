"""自然練習卷的示意圖（自繪、灰階，黑白列印也分得出來）。

每張圖是 draw(fig, y, h)：畫在頁面 y 到 y+h（英吋）的橫條內。FIGS：名稱 → (draw, 高度)。
"""
from __future__ import annotations

import math

from matplotlib.patches import Circle, Ellipse, Polygon, Rectangle, Wedge

from b5 import FONT, H, M, W

DARK, PALE, EDGE = "#555555", "#dddddd", "#222222"


def _axes(fig, y, h):
    """單位為英吋、左下角 (0, 0) 的畫布。"""
    w = W - 2 * M
    ax = fig.add_axes([M / W, y / H, w / W, h / H])
    ax.set_xlim(0, w)
    ax.set_ylim(0, h)
    ax.axis("off")
    return ax


def _t(ax, x, y, s, size=9.5, ha="center"):
    ax.text(x, y, s, fontproperties=FONT, size=size, ha=ha, va="center")


def _line(ax, xs, ys, lw=0.8, ls="-", color=EDGE):
    ax.plot(xs, ys, color=color, lw=lw, ls=ls, solid_capstyle="round")


def _arrow(ax, p, q, ls="-", rad=0.0):
    ax.annotate("", xy=q, xytext=p, arrowprops=dict(
        arrowstyle="-|>", lw=1.3, ls=ls, color=EDGE, mutation_scale=9, shrinkA=0, shrinkB=0,
        connectionstyle=f"arc3,rad={rad}"))


def _bundle(ax, cx, cy, ang, r, dark=DARK, pale=PALE):
    """一個維管束：靠莖中心的一半深色（木質部），外側一半淺色（韌皮部）。"""
    deg = math.degrees(ang)
    n = 24
    for start, color in ((90, dark), (-90, pale)):
        pts = []
        for k in range(n + 1):
            t = math.radians(start + 180 * k / n)
            u, v = 1.35 * r * math.cos(t), 0.8 * r * math.sin(t)
            c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
            pts.append((cx + u * c - v * s, cy + u * s + v * c))
        ax.add_patch(Polygon(pts, fc=color, ec=EDGE, lw=0.6))


def vascular(fig, y, h):
    ax = _axes(fig, y, h)
    R, cy = 0.66, h / 2 + 0.1
    for cx, name, rings in ((0.85, "甲", ((0.2, 4), (0.38, 8), (0.55, 13))), (2.45, "乙", ((0.44, 8),))):
        ax.add_patch(Circle((cx, cy), R, fc="white", ec=EDGE, lw=1.2))
        for rad, n in rings:
            for k in range(n):
                a = 2 * math.pi * (k + 0.3) / n
                _bundle(ax, cx + rad * math.cos(a), cy + rad * math.sin(a), a, 0.055 if name == "甲" else 0.1)
        _t(ax, cx, cy - R - 0.13, name)
    _t(ax, 1.65, cy - R - 0.13, "圖一")
    # 葉片切面
    x0, x1, base = 3.75, 5.55, cy - 0.6
    for yy in (base, base + 1.12):                      # 下、上表皮
        for k in range(9):
            ax.add_patch(Rectangle((x0 + k * 0.2, yy), 0.2, 0.1, fc="white", ec=EDGE, lw=0.6))
    for k in range(15):                                 # 柵狀細胞
        ax.add_patch(Ellipse((x0 + 0.06 + k * 0.12, base + 0.92), 0.1, 0.36, fc="white", ec="#888888", lw=0.6))
    cx, by = (x0 + x1) / 2, base + 0.43
    for i, (dx, dy) in enumerate([(-0.78, 0.2), (-0.6, 0.05), (-0.76, -0.12), (-0.48, 0.2), (-0.5, -0.17),
                                  (0.78, 0.2), (0.6, 0.05), (0.76, -0.12), (0.48, 0.2), (0.5, -0.17)]):
        ax.add_patch(Circle((cx + dx, by + dy), 0.075, fc="white", ec="#888888", lw=0.6))
    ax.add_patch(Wedge((cx, by), 0.27, 0, 180, fc=DARK, ec=EDGE, lw=0.8))
    ax.add_patch(Wedge((cx, by), 0.27, 180, 360, fc=PALE, ec=EDGE, lw=0.8))
    for yy, s in ((base + 1.17, "上表皮"), (by + 0.12, "丙"), (by - 0.12, "丁"), (base + 0.05, "下表皮")):
        start = cx + 0.18 if len(s) == 1 else x1
        _line(ax, [start, x1 + 0.12], [yy, yy], lw=0.7)
        _t(ax, x1 + 0.16, yy, s, size=9, ha="left")
    _t(ax, cx, cy - R - 0.13, "圖二")


def trunk(fig, y, h):
    ax = _axes(fig, y, h)
    cx, cy, R = 1.25, h / 2 + 0.1, 0.7
    for r, fc in ((R, "#8a8a8a"), (0.62, PALE), (0.5, "black"), (0.47, "white"), (0.26, "#c4c4c4")):
        ax.add_patch(Circle((cx, cy), r, fc=fc, ec=EDGE, lw=0.8))
    for (r, a), ly, s in (((0.56, 50), 0.52, "甲"), ((0.485, 20), 0.19, "乙"),
                          ((0.37, -20), -0.16, "丙"), ((0.08, -60), -0.5, "丁")):
        px, py = cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))
        ax.add_patch(Circle((px, py), 0.022, fc="white", ec="black", lw=0.7, zorder=5))
        _line(ax, [px, cx + 0.95], [py, cy + ly], lw=0.8)
        _t(ax, cx + 1.05, cy + ly, s)
    _t(ax, cx, cy - R - 0.13, "圖一　樹幹橫切面")
    # 年輪放大：X 細胞大而色淺、Y 細胞小而色深
    x0, w, top = 3.7, 1.3, cy + R
    yy = top
    for band in ("Y", "X", "Y"):
        nrow, ncol, fc = (3, 20, "#8a8a8a") if band == "Y" else (5, 9, "white")
        bh = 0.24 if band == "Y" else 0.92
        for r in range(nrow):
            for c in range(ncol):
                ax.add_patch(Rectangle((x0 + c * w / ncol, yy - (r + 1) * bh / nrow), w / ncol, bh / nrow,
                                       fc=fc, ec=EDGE, lw=0.5))
        _line(ax, [x0 + w, x0 + w + 0.14], [yy - bh / 2] * 2, lw=0.8)
        _t(ax, x0 + w + 0.24, yy - bh / 2, band)
        yy -= bh
    _t(ax, x0 + w / 2, cy - R - 0.13, "圖二　年輪放大")


def plant(fig, y, h):
    ax = _axes(fig, y, h)
    cx, soil = 4.3, 0.62
    _line(ax, [cx - 1.5, cx + 1.5], [soil, soil], lw=1.0)
    _t(ax, cx + 1.45, soil - 0.12, "土壤", size=8.5)
    top = h - 0.28
    for dx in (-0.13, 0.13):                            # 莖
        _line(ax, [cx + dx, cx + dx], [soil, top], lw=1.0)
    ax.add_patch(Ellipse((cx, top + 0.08), 0.3, 0.26, fc="white", ec=EDGE, lw=1.0))
    _t(ax, cx + 0.42, top + 0.1, "新芽", size=8.5)
    for side, yy in ((-1, 1.3), (1, 1.05)):             # 葉
        ax.add_patch(Ellipse((cx + side * 0.63, yy + 0.06), 1.0, 0.42, angle=side * 12, fc="white", ec=EDGE, lw=1.0))
    ax.add_patch(Polygon([(cx - 0.13, soil), (cx + 0.13, soil), (cx, 0.04)], closed=False, fill=False, ec=EDGE, lw=1.0))
    for side in (-1, 1):                                # 側根
        _line(ax, [cx + side * 0.1, cx + side * 0.75], [soil - 0.12, soil - 0.4], lw=1.0)
    _t(ax, cx + 0.92, soil - 0.42, "根", size=8.5)
    _arrow(ax, (cx - 0.04, 0.3), (cx - 0.04, top))      # 水：根 → 莖頂
    _arrow(ax, (cx - 0.04, 1.0), (cx - 0.85, 1.32), rad=-0.15)  # 水：進左葉
    d = (0, (3, 1.6))
    _arrow(ax, (cx + 0.95, 1.18), (cx + 0.07, 1.0), ls=d)       # 養分：右葉 → 莖
    _arrow(ax, (cx + 0.07, 1.0), (cx + 0.07, top), ls=d)
    _arrow(ax, (cx + 0.07, 1.0), (cx + 0.07, 0.3), ls=d)
    _arrow(ax, (0.7, h / 2 + 0.2), (1.3, h / 2 + 0.2))
    _arrow(ax, (0.7, h / 2 - 0.15), (1.3, h / 2 - 0.15), ls=d)
    _t(ax, 1.42, h / 2 + 0.2, "實線箭頭", ha="left")
    _t(ax, 1.42, h / 2 - 0.15, "虛線箭頭", ha="left")


def stomata(fig, y, h):
    ax = _axes(fig, y, h)
    cy = h / 2 + 0.1
    for cx, name, bend in ((1.55, "甲", 0.17), (4.35, "乙", 0.0)):
        n = 30
        for side in (-1, 1):                            # 成對的保衛細胞
            ts = [math.pi * (k / n - 0.5) for k in range(n + 1)]
            outer = [(cx + side * (0.2 + bend) * 1.15 * math.cos(t) + side * 0.02, cy + 0.42 * math.sin(t)) for t in ts]
            inner = [(cx + side * bend * math.cos(t), cy + (0.28 if bend else 0.42) * math.sin(t)) for t in reversed(ts)]
            ax.add_patch(Polygon(outer + inner, fc=PALE, ec=EDGE, lw=1.1))
            for k in (-0.2, 0, 0.2):
                ax.add_patch(Circle((cx + side * (bend + 0.12), cy + k), 0.025, fc=DARK, ec="none"))
        if bend:
            ax.add_patch(Ellipse((cx, cy), 2 * bend, 0.56, fc="black", ec=EDGE, lw=0.8))
        for a in (25, 90, 155, 205, 270, 335):          # 周圍的表皮細胞
            c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
            _line(ax, [cx + 0.46 * c, cx + 0.85 * c], [cy + 0.45 * s, cy + 0.6 * s], lw=0.7, color="#888888")
        _t(ax, cx, cy - 0.72, name)
    for x1 in (1.55 + 0.33, 4.35 - 0.2):
        _line(ax, [x1, 2.95], [cy + 0.05, cy + 0.36], lw=0.7)
    _t(ax, 2.95, cy + 0.46, "保衛細胞", size=9)


def celery(fig, y, h):
    ax = _axes(fig, y, h)
    base = 0.27
    for cx, name in ((0.6, "甲"), (1.65, "乙")):
        ax.add_patch(Rectangle((cx - 0.1, base), 0.2, 0.62, fc="#c4c4c4", ec="none"))
        _line(ax, [cx - 0.1, cx - 0.1, cx + 0.1, cx + 0.1], [base + 0.78, base, base, base + 0.78], lw=1.1)
        _line(ax, [cx - 0.22, cx + 0.22], [base, base], lw=2)
        for k in range(1, 7):
            _line(ax, [cx - 0.1, cx - 0.05], [base + k * 0.1] * 2, lw=0.5)
        tip = h - 0.25
        _line(ax, [cx, cx], [base + 0.08, tip], lw=2.4, color=DARK)
        for dx, dy, b in ((-0.3, 0.02, 0.32), (0.3, 0.0, 0.32), (0, 0.1, 0.0)):
            _line(ax, [cx, cx + dx], [tip - b, tip + dy], lw=1.3, color=DARK)
            if name == "甲":
                ax.add_patch(Ellipse((cx + dx, tip + dy - 0.02), 0.3, 0.2, fc="white", ec=EDGE, lw=0.9))
        _t(ax, cx, 0.12, name)
    # 模擬數據表
    x0, colw = 2.55, (0.95, 0.58, 0.58, 0.58, 0.58)
    rows = (("時間（分）", "0", "10", "20", "30"), ("甲液面（mL）", "10.0", "9.4", "8.9", "8.3"),
            ("乙液面（mL）", "10.0", "9.9", "9.9", "9.8"))
    top, rh = h - 0.42, 0.29
    for r, row in enumerate(rows):
        x = x0
        for w, s in zip(colw, row):
            ax.add_patch(Rectangle((x, top - (r + 1) * rh), w, rh, fc="white", ec=EDGE, lw=0.7))
            _t(ax, x + w / 2, top - (r + 0.5) * rh, s, size=9)
            x += w
    _t(ax, x0, top + 0.14, "每隔 10 分鐘記錄量筒的液面（模擬數據）", size=9, ha="left")
    _t(ax, x0, top - 3 * rh - 0.17, "甲：保留葉片　　乙：葉片全部切除", size=9, ha="left")


FIGS = {"vascular": (vascular, 1.75), "trunk": (trunk, 1.75), "plant": (plant, 1.9),
        "stomata": (stomata, 1.6), "celery": (celery, 1.75)}
