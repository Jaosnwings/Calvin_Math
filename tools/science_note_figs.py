"""自然精華講義的圖解（自繪、彩色；2026-12-27 Jason 指定要彩色）。重點直接標在圖上，由圖去記內容。

每張圖是 draw(p)：p 是 Pen，畫布寬 FW、高 FH（英吋，原點在左下）。
文字裡的【】是關鍵字：講義版印粗體；填空版（p.blank）變成底線，並收進 p.words 當詞庫。
NOTE_FIGS：名稱 → draw。講義 YAML 每一天用「圖: 名稱」指定。
顏色固定代表同一種東西：木質部藍（水）、韌皮部橘（養分）、形成層綠；關鍵字紅色粗體。
"""
from __future__ import annotations

import math
import re

from matplotlib.backends.backend_agg import RendererAgg
from matplotlib.patches import Circle, Ellipse, FancyBboxPatch, Polygon, Rectangle, Wedge

import b5
from b5 import H, M, W
from science_figs import EDGE, _bundle

FW, FH = W - 2 * M, 3.35
KW = re.compile(r"【(.+?)】")
_R = RendererAgg(10, 10, 72)
_CACHE: dict = {}

KEY = "#c62828"                      # 關鍵字
NOTE = "#555555"                     # 圖說小字
T_BLUE, T_YEL, T_GRN, T_PINK, T_PUR = "#e3f2fd", "#fff8e1", "#e8f5e9", "#fce4ec", "#f3e5f5"   # 淡色底
SKIN, PINK = "#ffe0c2", "#f48fb1"
GREEN, LEAF, BROWN, SOIL = "#2e7d32", "#9ccc65", "#8d6e63", "#d7895f"
XYLEM, PHLOEM, CAMB = "#64b5f6", "#ffb74d", "#2e7d32"   # 木質部、韌皮部、形成層


def _width(s, size, bold=False):
    key = (s, size, bold)
    if key not in _CACHE:
        prop = (b5.BOLD if bold else b5.FONT).copy()
        prop.set_size(size)
        _CACHE[key] = _R.get_text_width_height_descent(s, prop, ismath=False)[0] / 72
    return _CACHE[key]


class Pen:
    def __init__(self, fig, y, blank):
        self.ax = fig.add_axes([M / W, y / H, FW / W, FH / H])
        self.ax.set_xlim(0, FW)
        self.ax.set_ylim(0, FH)
        self.ax.axis("off")
        self.blank = blank
        self.words: list[str] = []

    # ---- 文字
    def say(self, x, y, s, size=8.5, ha="left", bold=False, color="black"):
        """寫一行字；【關鍵字】印粗體或變成底線。回傳右端的 x。"""
        segs = []
        for i, part in enumerate(KW.split(s)):
            if not part:
                continue
            if i % 2:
                self.words.append(part)
                w = max(len(part), 2) * size / 72 * 1.2 + 0.1 if self.blank else _width(part, size, True)
                segs.append((part, True, w))
            else:
                segs.append((part, False, _width(part, size, bold)))
        total = sum(w for _, _, w in segs)
        x0 = x - total if ha == "right" else x - total / 2 if ha == "center" else x
        if x0 < -0.02 or x0 + total > FW + 0.02:
            raise SystemExit(f"圖上的字超出畫布：{s}")
        cx = x0
        for text, is_kw, w in segs:
            if is_kw and self.blank:
                yy = y - size / 72 * 0.45
                self.ax.plot([cx + 0.03, cx + w - 0.03], [yy, yy], color="black", lw=0.7)
            else:
                self.ax.text(cx, y, text, fontproperties=b5.BOLD if (is_kw or bold) else b5.FONT, size=size,
                             ha="left", va="center", color=KEY if is_kw else color)
            cx += w
        return x0 + total

    def lines(self, x, y, rows, size=8.5, lead=0.18, ha="left"):
        ends = [self.say(x, y - k * lead, s, size=size, ha=ha) for k, s in enumerate(rows)]
        return ends[0]

    # ---- 圖形
    def add(self, patch):
        self.ax.add_patch(patch)

    def line(self, xs, ys, lw=0.8, ls="-", color=EDGE):
        self.ax.plot(xs, ys, color=color, lw=lw, ls=ls, solid_capstyle="round")

    def lead(self, p, q):
        """從標示文字拉到圖上的細線，圖那一端加小圓點。"""
        self.line([p[0], q[0]], [p[1], q[1]], lw=0.6, color=NOTE)
        self.add(Circle(q, 0.018, fc="#555555", ec="none", zorder=6))

    def arrow(self, p, q, lw=1.2, rad=0.0):
        self.ax.annotate("", xy=q, xytext=p, arrowprops=dict(
            arrowstyle="-|>", lw=lw, color=EDGE, mutation_scale=8, shrinkA=0, shrinkB=0,
            connectionstyle=f"arc3,rad={rad}"))

    def box(self, x, y, w, h, fc="white", ec="#666666", lw=0.8):
        self.add(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.06", fc=fc, ec=ec, lw=lw))

    def curve(self, pts, lw=1.2, color=EDGE):
        """通過幾個點的平滑曲線（Catmull-Rom）。"""
        xs, ys = [], []
        P = [pts[0]] + list(pts) + [pts[-1]]
        for i in range(1, len(P) - 2):
            p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
            for k in range(13):
                t = k / 12
                for out, a in ((xs, 0), (ys, 1)):
                    out.append(0.5 * (2 * p1[a] + (-p0[a] + p2[a]) * t + (2 * p0[a] - 5 * p1[a] + 4 * p2[a] - p3[a]) * t * t
                                      + (-p0[a] + 3 * p1[a] - 3 * p2[a] + p3[a]) * t ** 3))
        self.line(xs, ys, lw=lw, color=color)


def _leaf(p, x, y, w, h, angle, fc="white"):
    p.add(Ellipse((x, y), w, h, angle=angle, fc=fc, ec=EDGE, lw=0.8))


# ------------------------------------------------------------------ 5-1 刺激與反應
def d51(p):
    # 上：刺激 → 受器 → 神經、內分泌 → 動器
    boxes = ((0.0, 1.25, ("【刺激】", "環境或體內的改變")), (1.5, 1.1, ("【受器】", "接受刺激")),
             (2.85, 1.45, ("【神經】＋【內分泌】", "系統控制與協調")), (4.55, FW - 4.55, ("【動器】產生反應", "【肌肉】或【腺體】")))
    for (x, w, rows), fc in zip(boxes, (T_YEL, T_BLUE, T_PUR, T_GRN)):
        p.box(x, 2.72, w, 0.58, fc=fc)
        p.lines(x + w / 2, 3.12, rows, lead=0.21, ha="center")
    for a, b in ((1.27, 1.48), (2.62, 2.83), (4.32, 4.53)):
        p.arrow((a, 3.01), (b, 3.01))
    p.say(0, 2.54, "例：聞到炸雞的香味（刺激）→ 鼻腔（受器）→ 流口水，動器是【唾腺】", size=8)

    # 左：臉與五種受器
    cx, cy = 0.8, 1.55
    p.add(Circle((cx, cy), 0.62, fc=SKIN, ec=EDGE, lw=1.1))
    for sx in (-1, 1):
        p.add(Ellipse((cx + sx * 0.66, cy + 0.02), 0.16, 0.3, fc=SKIN, ec=EDGE, lw=1.0))      # 耳
        p.add(Ellipse((cx + sx * 0.22, cy + 0.2), 0.2, 0.11, fc="white", ec=EDGE, lw=0.9))       # 眼
        p.add(Circle((cx + sx * 0.22, cy + 0.2), 0.035, fc="black", ec="none"))
    p.line([cx, cx - 0.07, cx + 0.05], [cy + 0.1, cy - 0.08, cy - 0.08], lw=1.0)                 # 鼻
    p.add(Wedge((cx, cy - 0.22), 0.2, 180, 360, fc="white", ec=EDGE, lw=1.0))                    # 嘴
    p.add(Ellipse((cx, cy - 0.34), 0.16, 0.14, fc=PINK, ec=EDGE, lw=0.7))                   # 舌
    rows = ((2.15, (cx + 0.3, cy + 0.2), "眼睛：【視覺】受器 ← 光線"), (1.85, (cx + 0.72, cy + 0.05), "耳朵：【聽覺】受器 ← 聲音"),
            (1.55, (cx + 0.03, cy - 0.06), "鼻腔：【嗅覺】受器 ← 氣味"), (1.25, (cx + 0.05, cy - 0.35), "舌頭：【味覺】受器 ← 味道"),
            (0.95, (cx + 0.42, cy - 0.43), "皮膚：冷、熱、觸、壓、【痛】"))
    for y, q, s in rows:
        p.lead((1.68, y), q)
        p.say(1.74, y, s)

    # 右：貓的瞳孔
    p.box(3.72, 0.92, FW - 3.72, 1.42, fc=T_YEL)
    p.say(3.72 + (FW - 3.72) / 2, 2.17, "貓的瞳孔會跟著光線改變", ha="center", bold=True)
    for y, s, pupil in ((1.75, "光線強：瞳孔【縮小】", (0.06, 0.3)), (1.25, "光線弱：瞳孔【放大】", (0.3, 0.3))):
        p.add(Ellipse((4.15, y), 0.58, 0.36, fc="#cddc39", ec=EDGE, lw=1.0))
        p.add(Ellipse((4.15, y), pupil[0], pupil[1], fc="black", ec="none"))
        p.say(4.55, y, s)

    # 下：感覺疲勞
    p.box(0, 0.0, FW, 0.76, fc=T_PINK)
    for k, hh in enumerate((0.5, 0.34, 0.2, 0.1)):
        p.add(Rectangle((0.15 + k * 0.22, 0.13), 0.16, hh, fc=("#e53935", "#ef7f7c", "#f5aaa8", "#f9cfce")[k], ec="none"))
    p.say(0.56, 0.69, "感覺", size=6.5, ha="center", color=NOTE)
    p.say(1.25, 0.52, "受器連續接受相同的刺激，敏感度降低，叫做【感覺疲勞】")
    p.say(1.25, 0.24, "例：吃完糖再吃水果不甜；吵的地方待久了不覺得吵；花店待久了聞不到花香", size=8)


# ------------------------------------------------------------------ 5-3 內分泌系統
def d53(p):
    p.box(0, 2.9, FW, 0.42, fc=T_BLUE)
    p.say(FW / 2, 3.11, "內分泌腺分泌【激素】→ 由【血液】送到全身　｜　作用比神經【慢】，影響較【持久】", ha="center")

    cx = 2.95
    p.add(FancyBboxPatch((cx - 0.5, 0.22), 1.0, 1.72, boxstyle="round,pad=0,rounding_size=0.22", fc=SKIN, ec=EDGE, lw=1.1))
    p.add(Rectangle((cx - 0.1, 1.9), 0.2, 0.2, fc=SKIN, ec="none", zorder=2))
    p.line([cx - 0.1, cx - 0.1], [1.94, 2.12], lw=1.1)
    p.line([cx + 0.1, cx + 0.1], [1.94, 2.12], lw=1.1)
    p.add(Circle((cx, 2.4), 0.3, fc=SKIN, ec=EDGE, lw=1.1))
    p.add(Circle((cx, 2.38), 0.05, fc="#8e24aa", ec="none", zorder=4))                                  # 腦垂腺
    for sx in (-1, 1):
        p.add(Ellipse((cx + sx * 0.045, 2.0), 0.07, 0.13, fc="#e53935", ec="none", zorder=4))           # 甲狀腺
        p.add(Ellipse((cx + sx * 0.22, 1.02), 0.17, 0.3, fc="#bcaaa4", ec=EDGE, lw=0.8))             # 腎臟
        p.add(Wedge((cx + sx * 0.22, 1.16), 0.085, 0, 180, fc="#fb8c00", ec="none", zorder=4))          # 腎上腺
        p.add(Circle((cx + sx * 0.14, 0.42), 0.055, fc="#1e88e5", ec="none", zorder=4))                 # 性腺
    p.add(Ellipse((cx + 0.03, 1.5), 0.5, 0.13, angle=8, fc="#fdd835", ec=EDGE, lw=0.7, zorder=4))  # 胰臟

    p.lines(0, 0.62, ("激素也管生長發育：", "毛毛蟲變蝴蝶、蝌蚪變青蛙"), size=8)
    p.say(cx, 0.1, "人體（正面）", size=7.5, ha="center", color=NOTE)
    e = p.lines(0, 2.66, ("【腦垂腺】：大腦下方，內分泌的主宰", "生長激素太多 →【巨人症】", "生長激素太少 →【侏儒症】"))
    p.lead((e + 0.05, 2.66), (cx - 0.04, 2.39))
    e = p.lines(0, 1.92, ("【甲狀腺】：在氣管兩旁", "甲狀腺素促進【代謝】", "太少：代謝變慢，幼年會影響生長"))
    p.lead((e + 0.05, 1.92), (cx - 0.07, 2.0))
    e = p.lines(0, 1.3, ("【副甲狀腺】：4 顆，在甲狀腺背側", "調節血液中【鈣】的濃度"))
    p.lead((e + 0.05, 1.3), (cx - 0.02, 1.95))

    x = 3.8
    p.lines(x, 2.6, ("【胰島】：在胰臟裡，控制【血糖】", "【胰島素】→ 血糖下降（存成肝糖）", "　　不足會得【糖尿病】", "【升糖素】→ 血糖上升"))
    p.lead((x - 0.05, 2.6), (cx + 0.2, 1.52))
    p.lines(x, 1.5, ("【腎上腺】：在腎臟上方", "緊急時心跳【加快】、血壓增高", "肝糖變葡萄糖，血糖上升"))
    p.lead((x - 0.05, 1.5), (cx + 0.24, 1.2))
    p.lines(x, 0.62, ("性腺　男生：【睪丸】製造精子", "　　　女生：【卵巢】製造卵"))
    p.lead((x - 0.05, 0.62), (cx + 0.17, 0.43))


# ------------------------------------------------------------------ 5-4 行為與感應
def d54(p):
    p.say(0, 3.26, "動物的行為：由【神經】系統和【內分泌】系統控制", bold=True)
    p.box(0, 2.5, 3.62, 0.62, fc=T_BLUE)
    p.lines(0.1, 2.93, ("天生就會：孔雀開屏【求偶】、螞蟻碰觸角、魚游、蜻蜓飛、反射", "魚群游向火光＝【正趨光性】　蟑螂躲暗處＝【負趨光性】"), lead=0.24)
    p.box(3.77, 2.5, FW - 3.77, 0.62, fc=T_YEL)
    p.lines(3.87, 2.93, ("經【學習】而來：", "海豚表演、導盲犬帶路"), lead=0.24)

    p.say(0, 2.3, "植物的【向性】：朝向或背離刺激「生長」，要較【長】的時間", bold=True)
    # (a) 橫放的幼苗：莖向上、根向下
    p.add(Ellipse((0.62, 1.72), 0.2, 0.14, fc="#c8a165", ec=EDGE, lw=0.8))
    p.curve([(0.72, 1.73), (0.95, 1.75), (1.08, 1.9), (1.1, 2.08)], lw=1.6, color=GREEN)
    _leaf(p, 1.02, 2.1, 0.2, 0.09, 150)
    _leaf(p, 1.19, 2.1, 0.2, 0.09, 30)
    p.curve([(0.52, 1.71), (0.32, 1.68), (0.2, 1.55), (0.18, 1.38)], lw=1.2, color=BROWN)
    p.say(1.3, 1.95, "莖【背地性】")
    p.say(0.32, 1.42, "根【向地性】（固定、吸水）")
    p.say(0.62, 1.9, "橫放的幼苗", size=7, ha="center", color=NOTE)
    # (b) 向光
    p.add(Circle((2.42, 2.02), 0.1, fc="#fdd835", ec="#f57f17", lw=0.9))
    for k in range(8):
        a = k * math.pi / 4
        p.line([2.42 + 0.14 * math.cos(a), 2.42 + 0.2 * math.cos(a)], [2.02 + 0.14 * math.sin(a), 2.02 + 0.2 * math.sin(a)], lw=0.9, color="#f57f17")
    p.add(Polygon([(2.95, 1.55), (3.25, 1.55), (3.2, 1.36), (3.0, 1.36)], fc=SOIL, ec=EDGE, lw=0.8))
    p.curve([(3.1, 1.55), (3.08, 1.75), (2.95, 1.9), (2.78, 1.97)], lw=1.6, color=GREEN)
    _leaf(p, 2.92, 1.74, 0.2, 0.09, 200)
    _leaf(p, 2.72, 2.02, 0.2, 0.09, 160)
    p.say(3.3, 1.8, "莖【向光性】")
    p.say(2.42, 1.7, "光", size=7.5, ha="center", color=NOTE)
    # (c) 向觸
    p.add(Rectangle((4.42, 1.36), 0.07, 0.78, fc="#c8a165", ec=EDGE, lw=0.7))
    xs = [4.455 + 0.1 * math.sin(k / 60 * 6 * math.pi) for k in range(61)]
    ys = [1.4 + 0.68 * k / 60 for k in range(61)]
    p.line(xs, ys, lw=1.4, color=GREEN)
    p.lines(4.7, 1.9, ("捲鬚纏繞竹竿：", "【向觸性】"), lead=0.24)

    p.say(0, 1.12, "【快速】、可以恢復的運動（和生長無關，多半是保護自己）", bold=True)
    # (d) 含羞草
    for x0, closed in ((0.05, False), (0.55, True)):
        p.line([x0, x0 + 0.36], [0.3, 0.72], lw=1.0, color=GREEN)
        for k in range(4):
            bx, by = x0 + 0.06 + k * 0.085, 0.37 + k * 0.1
            for side in (1, -1):
                ang = (49 + side * 14) if closed else (49 + side * 75)
                a = math.radians(ang)
                _leaf(p, bx + 0.07 * math.cos(a), by + 0.07 * math.sin(a), 0.14, 0.045, ang, fc=LEAF)
    p.arrow((0.38, 0.38), (0.56, 0.38), lw=0.9)
    p.say(0.47, 0.27, "碰", size=7, ha="center")
    p.lines(1.02, 0.66, ("含羞草一碰就", "合起來：", "【觸發運動】"), lead=0.2)
    # (e) 酢漿草
    for x0, night in ((2.25, False), (2.68, True)):
        p.line([x0, x0], [0.22, 0.56], lw=1.0, color=GREEN)
        for ang in ((-50, 0, 50) if night else (30, 90, 150)):
            a = math.radians(ang - 90 if night else ang)
            _leaf(p, x0 + 0.11 * math.cos(a), 0.56 + 0.11 * math.sin(a), 0.2, 0.12, math.degrees(a), fc=LEAF)
    p.say(2.25, 0.84, "白天", size=7, ha="center")
    p.say(2.68, 0.84, "晚上", size=7, ha="center")
    p.lines(3.0, 0.66, ("酢漿草晚上", "葉片下垂：", "【睡眠運動】"), lead=0.2)
    # (f) 捕蠅草
    for a0, a1 in ((20, 80), (100, 160)):
        p.add(Wedge((4.45, 0.3), 0.36, a0, a1, fc=LEAF, ec=EDGE, lw=0.8))
        for k in range(5):
            a = math.radians(a0 + (a1 - a0) * (k + 0.5) / 5)
            p.line([4.45 + 0.36 * math.cos(a), 4.45 + 0.43 * math.cos(a)], [0.3 + 0.36 * math.sin(a), 0.3 + 0.43 * math.sin(a)], lw=0.6)
    p.line([4.45, 4.45], [0.08, 0.3], lw=1.0, color=GREEN)
    p.add(Circle((4.45, 0.62), 0.03, fc="black", ec="none"))
    p.lines(4.9, 0.66, ("捕蠅草、", "毛氈苔抓蟲：", "【捕蟲運動】"), lead=0.2)


# ------------------------------------------------------------------ 5-2 神經系統
def d52(p):
    # 左：腦的側面
    p.add(Polygon([(0.66, 2.2), (0.9, 2.2), (0.93, 1.62), (0.78, 1.62)], fc="#ffb74d", ec=EDGE, lw=0.9))          # 腦幹
    p.add(Polygon([(0.78, 1.62), (0.93, 1.62), (0.92, 1.12), (0.8, 1.12)], fc="#fff176", ec=EDGE, lw=0.9))       # 脊髓
    p.add(Ellipse((1.14, 2.02), 0.5, 0.36, fc="#ce93d8", ec=EDGE, lw=1.0, hatch="-----"))
    p.add(Ellipse((0.75, 2.6), 1.36, 0.98, fc="#f8bbd0", ec=EDGE, lw=1.1))
    for pts in ([(0.3, 2.75), (0.5, 2.9), (0.7, 2.72), (0.9, 2.88)], [(0.25, 2.45), (0.5, 2.55), (0.72, 2.4), (1.0, 2.5), (1.2, 2.42)],
                [(0.95, 2.75), (1.1, 2.68), (1.25, 2.75)]):
        p.curve(pts, lw=0.7, color="#ad1457")
    rows = ((2.98, (1.25, 2.85), ("【大腦】：運動、感覺、語言、記憶、思考", "左半球控制身體的【右】半邊")),
            (2.3, (1.36, 2.04), ("【小腦】：協調肌肉，維持【平衡】",)),
            (1.92, (0.86, 1.86), ("【腦幹】：心跳、呼吸（生命中樞）",)),
            (1.52, (0.87, 1.3), ("脊髓：傳導通道，也是軀幹", "和四肢的【反射】中樞")))
    for y, q, lines in rows:
        p.lead((1.66, y), q)
        p.lines(1.72, y, lines)

    # 右：分類
    x = 4.05
    p.box(x - 0.1, 1.12, FW - x + 0.1, 2.2, fc=T_BLUE)
    p.say(x, 3.14, "基本單位：【神經元】")
    p.say(x, 2.78, "中樞神經系統＝指揮中心", bold=True)
    p.say(x, 2.56, "　【腦】＋【脊髓】")
    p.say(x, 2.34, "　整合訊息、發出命令", size=8)
    p.say(x, 1.98, "周圍神經系統＝傳遞訊息", bold=True)
    p.say(x, 1.76, "　【腦神經】12 對（由腦發出）", size=8)
    p.say(x, 1.54, "　【脊神經】31 對（由脊髓發出）", size=8)
    p.say(x, 1.27, "顱骨保護腦，脊椎骨保護脊髓", size=7.5)
    p.line([x, FW - 0.1], [2.97, 2.97], lw=0.5, color="#aaaaaa")

    # 下：傳導路徑
    boxes = (("受器", "皮膚"), ("【感覺】", "神經元"), ("【中樞】", "神經系統"), ("【運動】", "神經元"), ("【動器】", "肌肉"))
    w, gap = 0.98, (FW - 5 * 0.98) / 4
    for k, rows in enumerate(boxes):
        x0 = k * (w + gap)
        p.box(x0, 0.6, w, 0.48, fc=(T_YEL, T_GRN, T_PINK, T_GRN, T_YEL)[k])
        p.lines(x0 + w / 2, 0.95, rows, lead=0.21, ha="center")
        if k:
            p.arrow((x0 - gap + 0.03, 0.84), (x0 - 0.03, 0.84))
    p.say(0, 0.47, "手碰到熱茶壺立刻縮回＝反射，中樞是【脊髓】；眨眼、打噴嚏、咳嗽的中樞是腦幹", size=8)
    p.say(0, 0.28, "縮回之後才覺得痛、再去摸痛處：命令來自大腦，是有意識的行為，不是反射", size=8)
    p.say(0, 0.09, "【反應時間】：從接受刺激到產生反應的時間。傳導路徑愈長，反應時間愈【長】", size=8)


# ------------------------------------------------------------------ 4-1 植物的運輸構造
def d41(p):
    p.say(0, 3.24, "【維管束】由根、莖通到葉，在葉片形成【葉脈】，也通到花和果實。功能：運輸物質、【支持】植物體")
    # 莖的橫切面兩種
    cy, R = 2.42, 0.48
    for cx, rings, r, s in ((0.6, ((0.14, 4), (0.27, 8), (0.39, 12)), 0.04, "玉米、水稻【散生】"), (1.9, ((0.32, 8),), 0.075, "向日葵、南瓜【環狀】")):
        p.add(Circle((cx, cy), R, fc="#f1f8e9", ec=EDGE, lw=1.1))
        for rad, n in rings:
            for k in range(n):
                a = 2 * math.pi * (k + 0.3) / n
                _bundle(p.ax, cx + rad * math.cos(a), cy + rad * math.sin(a), a, r, dark=XYLEM, pale=PHLOEM)
        p.say(cx, 1.78, s, ha="center")
    p.say(1.25, 2.96, "莖的橫切面", size=7.5, ha="center", color=NOTE)
    # 一個維管束放大
    x0 = 2.85
    p.line([1.9 + 0.32 + 0.1, x0], [cy + 0.05, 2.9], lw=0.5, ls=":", color="#777777")
    p.line([1.9 + 0.32 + 0.1, x0], [cy - 0.05, 2.0], lw=0.5, ls=":", color="#777777")
    p.add(Rectangle((x0, 2.52), 0.5, 0.38, fc=PHLOEM, ec=EDGE, lw=0.8))
    p.add(Rectangle((x0, 2.44), 0.5, 0.08, fc=CAMB, ec=EDGE, lw=0.8))
    p.add(Rectangle((x0, 2.0), 0.5, 0.44, fc=XYLEM, ec=EDGE, lw=0.8))
    p.say(x0 + 0.25, 2.99, "外", size=7.5, ha="center", color=NOTE)
    p.say(x0 + 0.25, 1.9, "內（莖中心）", size=7.5, ha="center", color=NOTE)
    for y, s in ((2.74, "【韌皮部】：運養分，在【外】側"), (2.48, "【形成層】：環狀排列才有，使莖加粗"), (2.2, "【木質部】：運水和礦物質，在【內】側")):
        p.line([x0 + 0.5, x0 + 0.6], [y, y], lw=0.6, color=NOTE)
        p.say(x0 + 0.64, y, s)

    # 葉脈
    lx, ly = 0.1, 0.72
    p.add(Rectangle((lx, ly), 1.0, 0.72, fc="#f1f8e9", ec=EDGE, lw=0.9))
    for k in range(8):
        p.add(Ellipse((lx + 0.065 + k * 0.125, ly + 0.57), 0.1, 0.24, fc=LEAF, ec="#558b2f", lw=0.5))
    p.add(Wedge((lx + 0.5, ly + 0.25), 0.19, 0, 180, fc=XYLEM, ec=EDGE, lw=0.8))
    p.add(Wedge((lx + 0.5, ly + 0.25), 0.19, 180, 360, fc=PHLOEM, ec=EDGE, lw=0.8))
    p.say(lx + 0.5, 1.54, "葉片的切面", size=7.5, ha="center", color=NOTE)
    p.lead((1.2, 1.2), (lx + 0.56, ly + 0.33))
    p.say(1.25, 1.2, "木質部在【上】側")
    p.lead((1.2, 0.86), (lx + 0.56, ly + 0.16))
    p.say(1.25, 0.86, "韌皮部在【下】側")

    # 樹幹
    tx, ty = 3.2, 1.1
    for r, fc in ((0.47, BROWN), (0.4, CAMB), (0.385, "#f6e7c8"), (0.29, "#c79a5b"), (0.25, "#f6e7c8"), (0.15, "#c79a5b"), (0.11, "#f6e7c8")):
        p.add(Circle((tx, ty), r, fc=fc, ec=EDGE, lw=0.6))
    p.say(tx, 1.67, "樹幹的橫切面", size=7.5, ha="center", color=NOTE)
    x = 3.9
    p.lead((x - 0.04, 1.44), (tx + 0.4, ty + 0.17))
    p.say(x, 1.44, "【樹皮】：韌皮部和它以外的部分")
    p.lead((x - 0.04, 1.2), (tx + 0.32, ty + 0.05))
    p.say(x, 1.2, "【木材】：形成層以內的木質部")
    p.lead((x - 0.04, 0.96), (tx + 0.27, ty - 0.04))
    p.say(x, 0.96, "【年輪】：春夏細胞大、顏色【淺】")
    p.say(x, 0.74, "　　　　　秋冬細胞小、顏色【深】")

    p.say(0, 0.36, "樹皮被剝掉一圈：韌皮部斷了，養分送不到【根】→ 根壞死 → 全株死亡", size=8)
    p.say(0, 0.13, "樹幹中央空了還能活：靠近中心的老木質部，多已失去【運輸】功能", size=8)


NOTE_FIGS = {"5-1": d51, "5-3": d53, "5-4": d54, "5-2": d52, "4-1": d41}
