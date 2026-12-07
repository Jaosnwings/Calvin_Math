"""B5 版面工具：matplotlib + mathtext（STIX）畫題目頁、封面、解答頁。

B5 (ISO) = 176 x 250 mm，與先前交付的 B5 練習卷同尺寸。座標一律用英吋，原點在左下。
"""
from __future__ import annotations

import os
import re

import matplotlib

matplotlib.use("pdf")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager as fm  # noqa: E402
from matplotlib.backends.backend_pdf import PdfPages  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402

W, H = 176 / 25.4, 250 / 25.4  # B5 (ISO)
M = 0.5  # 左右邊界
GRAY = "#666666"
LIGHT = "#bbbbbb"

plt.rcParams["mathtext.fontset"] = "stix"
plt.rcParams["axes.unicode_minus"] = False


def _find_font(cands):
    dirs = ["C:/Windows/Fonts", "/usr/share/fonts", "/usr/share/fonts/opentype/noto",
            "/usr/share/fonts/truetype/noto", os.path.expanduser("~/.fonts")]
    for c in cands:
        for d in dirs:
            p = os.path.join(d, c)
            if os.path.exists(p):
                fm.fontManager.addfont(p)
                return fm.FontProperties(fname=p)
    raise SystemExit("找不到中文字型：" + ", ".join(cands))


FONT = _find_font(["msjh.ttc", "NotoSansTC-VF.ttf", "NotoSansCJKtc-Regular.otf", "NotoSansCJK-Regular.ttc", "NotoSansCJKtc-Regular.otf"])
BOLD = _find_font(["msjhbd.ttc", "NotoSansCJKtc-Bold.otf", "NotoSansCJK-Bold.ttc", "NotoSansCJKtc-Bold.otf", "msjh.ttc", "NotoSansTC-VF.ttf"])

# ---------------------------------------------------------------- 換行
_TOKEN = re.compile(r"\$[^$]*\$|[A-Za-z0-9.,:()+\-=/%]+|\s+|.", re.S)
_NO_HEAD = set("，。？、！：；）」』〉》")


def _math_width(s: str) -> float:
    """估計一段 $...$ 的寬度（單位：一個中文字寬）。"""
    s = s.strip("$")
    extra = 0.0

    def frac(m):
        nonlocal extra
        a, b = m.group(1), m.group(2)
        extra += max(len(a), len(b)) * 0.5 + 0.3
        return ""

    s = re.sub(r"\\d?frac\{([^{}]*)\}\{([^{}]*)\}", frac, s)
    s = re.sub(r"\\[a-zA-Z]+", "x", s)
    s = re.sub(r"[{}\s]", "", s)
    return len(s) * 0.55 + extra


def _tok_width(t: str) -> float:
    if t.startswith("$"):
        return _math_width(t)
    if t.isspace():
        return 0.3 * len(t)
    if ord(t[0]) < 128:
        return 0.55 * len(t)
    return 1.0


def wrap(text: str, width: float) -> list[str]:
    """中文與數學混排換行；$...$ 與連續英數字不拆開。width 單位為中文字數。"""
    out = []
    for para in text.split("\n"):
        line, w = "", 0.0
        for t in _TOKEN.findall(para):
            tw = _tok_width(t)
            if line and w + tw > width and t not in _NO_HEAD and not t.isspace():
                out.append(line.rstrip())
                line, w = "", 0.0
            line += t
            w += tw
        out.append(line.rstrip())
    return out


def has_frac(s: str) -> bool:
    return "frac" in s


# ---------------------------------------------------------------- 頁面
def new_page():
    fig = plt.figure(figsize=(W, H))
    return fig


def T(fig, x, y, s, size=11, bold=False, color="black", ha="left", va="baseline"):
    fig.text(x / W, y / H, s, fontproperties=BOLD if bold else FONT, size=size,
             color=color, ha=ha, va=va)


def hline(fig, y, x0=M, x1=None, color=LIGHT, lw=0.8, ls="-"):
    x1 = W - M if x1 is None else x1
    fig.add_artist(plt.Line2D([x0 / W, x1 / W], [y / H, y / H], color=color, lw=lw, ls=ls))


def box(fig, x, y, w, h, color=LIGHT, lw=0.8, fc="none"):
    fig.add_artist(FancyBboxPatch((x / W, y / H), w / W, h / H, boxstyle="round,pad=0,rounding_size=0.008",
                                  ec=color, fc=fc, lw=lw, transform=fig.transFigure))


def header(fig, left: str, right: str):
    T(fig, M, H - 0.5, left, size=9, color=GRAY)
    T(fig, W - M, H - 0.5, right, size=9, color=GRAY, ha="right")
    hline(fig, H - 0.6)


def footer(fig, left: str, page: int):
    T(fig, M, 0.32, left, size=8, color=GRAY)
    T(fig, W - M, 0.32, f"第 {page} 頁", size=8, color=GRAY, ha="right")


def paragraph(fig, x, y, text, size, width_in, leading=None, color="black"):
    """畫一段會自動換行的文字，回傳最後一行下方的 y。"""
    chars = width_in / (size / 72.0)
    for ln in wrap(text, chars):
        lead = leading or size / 72.0 * (2.3 if has_frac(ln) else 1.65)
        y -= lead
        T(fig, x, y + lead * 0.3, ln, size=size, color=color)
    return y


def shape(fig, x, ytop, w, h, spec, label_size=12):
    """畫直角多邊形圖。spec: pts（0–10 × 0–7 的座標）、labels [(x, y, 文字, ha, va)]。回傳圖形下緣 y。"""
    ax = fig.add_axes([x / W, (ytop - h) / H, w / W, h / H])
    ax.set_xlim(-1.6, 11.6)
    ax.set_ylim(-1.0, 8.4)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.fill(*zip(*spec["pts"]), fc="#e6eef5", ec="black", lw=1.2)
    for lx, ly, s, ha, va in spec["labels"]:
        ax.text(lx, ly, s, ha=ha, va=va, size=label_size, fontproperties=FONT)
    return ytop - h


class Book:
    """一本 PDF。"""

    def __init__(self, path: str):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        self.path = path
        self.pdf = PdfPages(path)
        self.n = 0

    def add(self, fig):
        self.pdf.savefig(fig)
        plt.close(fig)
        self.n += 1

    def close(self):
        self.pdf.close()
        return self.n
