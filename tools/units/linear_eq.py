"""國一 第 3 章 一元一次方程式：題型產生器（題型依 Jason 提供的課本照片）。

M1–M7：3-1 代數式的化簡（P.146–147，類型 13–16、回家練習、觀念澄清）
L1–L10：3-2 一元一次方程式的列式（P.155–156，類型 1–3、回家練習）
S1–S14：3-1 代數式的化簡（P.49–51 基礎題、精熟題）
E8–E10：3-2 一元一次方程式的解法（P.159 例題 8–10，移項法則）
E11–E13：3-2 含分數的方程式、特殊型、代入與應用（P.160 類型 11–13）
R1–R9：錯題補救專練（依 Calvin 2026-12-06、12-08、12-12、12-14、12-25 的錯因設計）

每個題型函式 gen(rng, i) 回傳一題（i 為本組第幾題，從 0 起，用來輪流套用不同敘述）：
  q      題目（中文 + $數學$）
  ans    答案（中文 + $數學$）
  work   解答頁的灰色小字（可空）
  check  驗證資料，見 verify()
verify() 把「印在紙上的 LaTeX」用 sympy 重新解析，再與產生器另外算出的結果比對。
"""
from __future__ import annotations

import re
from fractions import Fraction as Fr
from math import gcd

import sympy as sp
from sympy.parsing.latex import parse_latex

CHAPTER = "第 3 章 一元一次方程式"
UNIT_DIR = "一元一次方程式"
NAMES = ["小安", "小宇", "小琪", "阿杰", "小華", "小明", "小玲", "小涵", "翰翰", "阿美", "小香"]


def S(name="x"):
    return sp.Symbol(name)


X = S()


# ---------------------------------------------------------------- LaTeX 小工具
def num(n) -> str:
    n = Fr(n)
    if n.denominator == 1:
        return str(n.numerator)
    s = "-" if n < 0 else ""
    return f"{s}\\dfrac{{{abs(n.numerator)}}}{{{n.denominator}}}"


def poly(terms, fmt=num) -> str:
    """terms: [(係數, 變數或 '')]，依給定順序輸出，例如 3x - 5 + 2x。"""
    out = ""
    for c, v in terms:
        c = Fr(c)
        if c == 0:
            continue
        mag = abs(c)
        body = (fmt(mag) if (mag != 1 or not v) else "") + v
        if not out:
            out = ("-" if c < 0 else "") + body
        else:
            out += (" - " if c < 0 else " + ") + body
    return out or "0"


def lin(a, b, v="x") -> str:
    return poly([(a, v), (b, "")])


def nil(b, a, v="x") -> str:
    """常數在前：b + ax。"""
    return poly([(b, ""), (a, v)])


def par(n) -> str:
    return f"({num(n)})" if Fr(n) < 0 else num(n)


def mul(c, inner, first=True, lb="(", rb=")") -> str:
    """係數乘括號：3(…)、-(…)、 + 2[…]、 - \\dfrac{1}{3}(…)。"""
    c = Fr(c)
    mag = "" if abs(c) == 1 else num(abs(c))
    body = f"{mag}{lb}{inner}{rb}"
    if first:
        return ("-" if c < 0 else "") + body
    return (" - " if c < 0 else " + ") + body


def P(tex: str):
    """把印出來的 LaTeX 解析成 sympy 物件（有理數）。"""
    for a, b in [("\\dfrac", "\\frac"), ("\\times", "\\cdot"), ("\\{", "("), ("\\}", ")"), ("[", "("), ("]", ")")]:
        tex = tex.replace(a, b)
    # 「2y × (-6)」這種隱含乘法接乘除號，解析器會有歧義，先把單項式括起來
    tex = re.sub(r"(-?(?:\\frac\{\d+\}\{\d+\}|\d+(?:\.\d+)?))([a-z])\s*\\(cdot|div)", r"(\1 \\cdot \2) \\\3", tex)
    # 「20(x + 1) × 0.9」同樣先把係數乘括號整個括起來
    tex = re.sub(r"(\d+(?:\.\d+)?)(\([^()]*\))\s*\\(cdot|div)", r"(\1 \\cdot \2) \\\3", tex)
    return sp.nsimplify(parse_latex(tex, backend="lark"), rational=True)


def nz(rng, lo, hi, exclude=()):
    while True:
        v = rng.randint(lo, hi)
        if v != 0 and v not in exclude:
            return v


def fr(x) -> Fr:
    x = sp.Rational(x)
    return Fr(int(x.p), int(x.q))


def coeffs(expr, v="x"):
    """一次式 → (一次項係數, 常數項)。"""
    e = sp.expand(expr)
    return fr(e.coeff(S(v), 1)), fr(e.coeff(S(v), 0))


def simp(q_tex, truth, v="x", intro="化簡：", work=""):
    a, b = coeffs(truth, v)
    ans = lin(a, b, v)
    return dict(q=f"{intro}${q_tex}$", ans=f"${ans}$", work=work, check=("simp", q_tex, ans, truth))


def word(q, ans_tex, truth, work=""):
    return dict(q=q, ans=f"${ans_tex}$", work=work, check=("expr", ans_tex, truth))


# ================================================================ 代數式的化簡 P.49–51
def s1(rng, i):
    v = rng.choice("abcmnpqxyz")
    V = S(v)
    a, b = nz(rng, -9, 9), nz(rng, -9, 9)
    form = i % 6
    tail = f" {'+' if b > 0 else '-'} {abs(b)}"
    if form == 0:
        q, t = f"{v} \\times {par(a)}{tail}", V * a + b
    elif form == 1:
        q, t = f"{par(a)} \\times {v}{tail}", a * V + b
    elif form == 2:
        q, t = (f"{v} \\times (-1)", -V) if rng.random() < 0.5 else (f"(-1) \\times {v}{tail}", -V + b)
    elif form == 3:
        a = -abs(a)
        q, t = f"(-{v}) \\times ({a}){tail}", (-V) * a + b
    elif form == 4:
        q, t = f"{abs(b)} + {v} \\times {par(a)}", abs(b) + V * a
    else:
        q, t = f"{abs(b)} - {v} \\times {par(a)}", abs(b) - V * a
    return simp(q, t, v, intro="用最簡記法表示（省略乘號、係數 1 不寫）：")


def s2(rng, i):
    n = rng.choice(NAMES)
    a, b, k = rng.randint(2, 9), rng.randint(2, 9), rng.randint(3, 5)
    T = [
        (f"媽媽比{n}大 {a} 歲，則媽媽今年幾歲？", X + a),
        (f"妹妹比{n}小 {a} 歲，則 {b} 年前妹妹是幾歲？", X - a - b),
        (f"弟弟比{n}小 {a} 歲，則弟弟今年幾歲？", X - a),
        (f"爸爸的年齡是{n}的 {k} 倍，則爸爸今年幾歲？", k * X),
        (f"則 {b} 年前{n}是幾歲？", X - b),
        (f"姊姊比{n}大 {a} 歲，則兩人今年年齡的和是幾歲？", 2 * X + a),
        (f"則 {b} 年後{n}是幾歲？", X + b),
        (f"哥哥比{n}大 {a} 歲，則 {b} 年後兩人年齡的和是幾歲？", 2 * X + a + 2 * b),
        (f"媽媽比{n}大 {a} 歲，則 {b} 年後媽媽是幾歲？", X + a + b),
        (f"爸爸的年齡是{n}的 {k} 倍多 {a} 歲，則爸爸今年幾歲？", k * X + a),
    ]
    txt, t = T[i % len(T)]
    return word(f"已知{n}今年 $x$ 歲，{txt}（以含 $x$ 的式子表示）", lin(*coeffs(t)), t)


def s3(rng, i):
    n = rng.choice(NAMES)
    a, b = rng.randint(2, 6), rng.randint(2, 9)
    m = rng.choice([30, 32, 35, 36, 40])
    c = rng.choice([20, 25, 30, 35])
    h = rng.choice([100, 200, 500])
    k = rng.choice([6, 7, 8, 9])
    kf = Fr(k, 10)
    T = [
        (f"把 $x$ 公升的果汁平均倒入 {a + 2} 個杯子，則每個杯子裡有幾公升？", f"\\dfrac{{x}}{{{a + 2}}}", X / (a + 2)),
        (f"七年乙班校外教學共需經費 $x$ 元，如果全班共有 {m} 人，則每人應分擔多少元？", f"\\dfrac{{x}}{{{m}}}", X / m),
        (f"{n}每天走 $x$ 公尺，走了 {a} 天後，又多走了 {h} 公尺，則他總共走了多少公尺？", lin(a, h), a * X + h),
        (f"老師將一籃橘子分給 $x$ 位學生，如果每位學生分 {a} 個，則橘子不夠 {b} 個，這籃橘子總共有幾個？", lin(a, -b), a * X - b),
        (f"老師將一盒蘋果分給 $x$ 位同學，如果每位同學分 {a} 個，則還剩下 {b} 個，這盒蘋果總共有幾個？", lin(a, b), a * X + b),
        (f"一個便當 $x$ 元，一杯飲料 {c} 元，買 {a} 份「便當加飲料」的套餐，共需多少元？（化簡）", lin(a, a * c), a * (X + c)),
        (f"一個長方形的長為 $x$ 公分，寬比長少 {b} 公分，則此長方形的周長為多少公分？（化簡）", lin(4, -2 * b), 2 * (X + X - b)),
        (f"一支原子筆 $x$ 元，買 {a} 支，付了 {h} 元，則應找回多少元？", nil(h, -a), h - a * X),
        (f"{n}有 $x$ 元，買書花了 {h} 元後，把剩下的錢平分給 {a} 位弟妹，則每人分到多少元？", f"\\dfrac{{x - {h}}}{{{a}}}", (X - h) / a),
        (f"一件外套的原價是 $x$ 元，現在打 {k} 折出售，則售價為多少元？", f"{num(kf)}x", kf * X),
    ]
    txt, ans, t = T[i % len(T)]
    return word("以含 $x$ 的式子表示：" + txt, ans, t)


def s4(rng, i):
    form = i % 3
    if form == 0:
        a, b = nz(rng, -9, 9), nz(rng, -9, 9, exclude=(1, -1))
        v = nz(rng, -6, 6)
        e, coef, c = nil(a, b), Fr(b), a
    else:
        q = rng.choice([2, 3, 4, 5])
        p = nz(rng, -7, 7, exclude=(q, -q, 2 * q, -2 * q))
        if gcd(abs(p), q) != 1:
            return s4(rng, i)
        coef, c = Fr(p, q), nz(rng, -9, 9)
        v = q * nz(rng, -3, 3) if rng.random() < 0.7 else nz(rng, -4, 4)
        e = lin(coef, c) if form == 1 else nil(c, coef)
    val = coef * v + c
    q_ = f"當 $x = {num(v)}$ 時，求 ${e}$ 的值。"
    return dict(q=q_, ans=f"${num(val)}$", work="", check=("value", e, "x", v, val))


def s5(rng, i):
    v = rng.choice("axym")
    V = S(v)
    terms = [(nz(rng, -9, 9), v), (nz(rng, -9, 9), v), (nz(rng, -9, 9), ""), (nz(rng, -9, 9), "")]
    if terms[0][0] + terms[1][0] == 0:
        return s5(rng, i)
    rng.shuffle(terms)
    t = sum(c * (V if x else 1) for c, x in terms)
    return simp(poly(terms), t, v)


def s6(rng, i):
    v = rng.choice("abmpy")
    V = S(v)
    form = [0, 0, 1, 1, 1, 2, 2, 2, 0, 1][i % 10]
    if form == 0:
        a, b, c = rng.randint(2, 9), nz(rng, -9, 9, exclude=(1,)), nz(rng, -9, 9)
        q = f"{a}{v} \\times {par(b)} {'+' if c > 0 else '-'} {abs(c)}"
        t = a * V * b + c
    elif form == 1:
        f1 = Fr(nz(rng, 1, 7), rng.choice([2, 3, 5]))
        f2 = Fr(nz(rng, -7, 7), rng.choice([3, 7, 9, 4]))
        if f1.denominator == 1 or f2.denominator == 1:
            return s6(rng, i)
        q = f"{num(f1)}{v} \\times {par(f2)}"
        t = f1 * V * f2
    else:
        f2 = Fr(nz(rng, -7, 7), rng.choice([2, 3, 5]))
        if f2.denominator == 1:
            return s6(rng, i)
        a = abs(f2.numerator) * nz(rng, -4, 4) if rng.random() < 0.6 else nz(rng, -12, 12)
        q = f"{poly([(a, v)])} \\div {par(f2)}"
        t = a * V / f2
    return simp(q, t, v)


def s7(rng, i):
    a = rng.randint(2, 9)
    w = Fr(rng.choice([2, 3, 4, 5, 7, 9]), rng.choice([2, 3, 5])) if i % 5 != 4 else Fr(rng.randint(3, 9))
    per, area = 2 * (a * X + w), a * X * w
    pt, at = lin(*coeffs(per)), lin(*coeffs(area))
    q = (f"一個長方形的長為 ${a}x$ 公分、寬為 ${num(w)}$ 公分，求此長方形的周長與面積。"
         "（以含 $x$ 的式子表示，並化簡）")
    return dict(q=q, ans=f"周長 ${pt}$ 公分，面積 ${at}$ 平方公分", work="",
                check=("multi", [(pt, per), (at, area)]))


def s8(rng, i):
    v = rng.choice("xya")
    V = S(v)
    a, b, c = nz(rng, 2, 6), nz(rng, -5, 5), nz(rng, -9, 9)
    d, e, f = nz(rng, 2, 4), nz(rng, -5, 5), nz(rng, -9, 9)
    form = [0, 0, 1, 2, 3, 0, 1, 2, 4, 5][i % 10]
    if form == 0:
        q, t = mul(a, lin(b, c, v)) + mul(-1, lin(e, f, v), False), a * (b * V + c) - (e * V + f)
    elif form == 1:
        s = rng.choice([1, -1])
        q, t = mul(a, lin(b, c, v)) + mul(s * d, lin(e, f, v), False), a * (b * V + c) + s * d * (e * V + f)
    elif form == 2:
        q, t = mul(-a, lin(b, c, v)), -a * (b * V + c)
    elif form == 3:
        q, t = mul(-1, lin(b, c, v)) + mul(-1, lin(e, f, v), False), -(b * V + c) - (e * V + f)
    elif form == 4:
        q, t = mul(-a, lin(b, c, v)) + mul(d, lin(e, f, v), False), -a * (b * V + c) + d * (e * V + f)
    else:
        q, t = f"({lin(b, c, v)})" + mul(-d, lin(e, f, v), False), (b * V + c) - d * (e * V + f)
    if coeffs(t, v)[0] == 0:
        return s8(rng, i)
    return simp(q, t, v)


S9_PAIRS = [("七年一班的人數", "七年二班的人數", "人"), ("大象的體重", "小象的體重", "公斤"),
            ("爺爺的年齡", "孫子的年齡", "歲"), ("父親的體重", "兒子的體重", "公斤"),
            ("甲箱的書本數", "乙箱的書本數", "本"), ("大水桶的水量", "小水桶的水量", "公升"),
            ("哥哥的存款", "弟弟的存款", "元"), ("媽媽的年齡", "女兒的年齡", "歲"),
            ("甲繩的長度", "乙繩的長度", "公分"), ("姊姊的零用錢", "妹妹的零用錢", "元")]


def s9(rng, i):
    A, B, u = S9_PAIRS[i % 10] if rng.random() < 0.8 else rng.choice(S9_PAIRS)
    k, c = rng.randint(2, 6), rng.randint(1, 9)
    more = rng.random() < 0.6
    given_big = i % 3 != 1  # 已知較大的一方，求較小的一方（要逆推，較難）
    head = f"已知{A}是{B}的 {k} 倍{'多' if more else '少'} {c} {u}，"
    sc = c if more else -c
    if given_big:
        ans, t = f"\\dfrac{{{lin(1, -sc)}}}{{{k}}}", (X - sc) / k
        q = head + f"如果{A}為 $x$ {u}，則{B}是多少{u}？"
    else:
        ans, t = lin(k, sc), k * X + sc
        q = head + f"如果{B}為 $x$ {u}，則{A}是多少{u}？"
    return word(q + "（以含 $x$ 的式子表示）", ans, t)


def s10(rng, i):
    sP = rng.choice([1, -1])           # P 在原點右邊 (+1) 或左邊 (-1)
    tgt = rng.choice("PQ")             # R 靠近 P 或 Q
    sT = sP if tgt == "P" else -sP
    d = rng.randint(2, 9)
    outside = rng.random() < 0.6
    delta = sT * d if outside else -sT * d
    given, ask = rng.choice([("Q", "R"), ("R", "Q"), ("R", "P"), ("P", "R")])

    def pos(a):
        p = {"P": sP * a, "Q": -sP * a, "O": 0}
        p["R"] = p[tgt] + delta
        return p

    sample = pos(20)
    order = "、".join(sorted("PQOR", key=lambda n: sample[n]))
    seg = "".join(sorted([tgt, "R"], key=lambda n: sample[n]))
    a = sp.Symbol("a_len")
    sym = pos(a)
    a_sol = sp.solve(sp.Eq(sym[given], X), a)[0]
    t = sp.expand(sym[ask].subs(a, a_sol))
    ans = lin(*coeffs(t))
    q = (f"數線上 {order} 四點由左至右依序排列，$O$ 為原點，且 $\\overline{{{seg}}} = {d}$，"
         f"$\\overline{{OP}} = \\overline{{OQ}}$。若 ${given}$ 點所表示的數為 $x$，求 ${ask}$ 點所表示的數。"
         "（以含 $x$ 的式子表示）")
    pts = [(pos(n)[given], pos(n)[ask]) for n in (20, 35)]
    return dict(q=q, ans=f"${ans}$", work="", check=("points", ans, pts))


def _frac_inner(rng, m):
    """括號內至少有一個分數，乘上 m 後都是整數。回傳 (x 係數, 常數)。"""
    ds = [d for d in (2, 3, 4, 5, 6) if m % d == 0]
    d = rng.choice(ds)
    a = Fr(rng.choice([n for n in range(-5, 6) if n and gcd(abs(n), d) == 1]), d)
    kind = rng.choice(["frac", "int"])
    b = Fr(rng.choice([n for n in range(-5, 6) if n and gcd(abs(n), d) == 1]), rng.choice(ds)) if kind == "frac" else Fr(nz(rng, -5, 5))
    if rng.random() < 0.3:      # 分數放在常數項、x 係數為整數
        a, b = Fr(nz(rng, -5, 5)), a
    return a, b


def s11(rng, i):
    m1, m2 = rng.choice([2, 3, 4, 6, 8, 10, 12]), rng.choice([2, 3, 4, 6, 8, 10, 12])
    a, b = _frac_inner(rng, m1)
    c, d = _frac_inner(rng, m2)
    s = rng.choice([1, -1])
    in1 = lin(a, b) if rng.random() < 0.7 else nil(b, a)
    in2 = lin(c, d) if rng.random() < 0.5 else nil(d, c)
    q = mul(m1, in1) + mul(s * m2, in2, False)
    t = m1 * (a * X + b) + s * m2 * (c * X + d)
    if coeffs(t)[0] == 0:
        return s11(rng, i)
    return simp(q, t)


def s12(rng, i):
    a, b = nz(rng, -4, 4), nz(rng, -9, 9)
    c, d, e, f = nz(rng, 2, 4), rng.randint(1, 4), nz(rng, 2, 4), nz(rng, -5, 5)
    s1_, s2_ = rng.choice([1, -1]), rng.choice([1, -1])
    form = [0, 0, 1, 2, 0, 0, 1, 2, 0, 0][i % 10]
    if form == 0:
        inner = poly([(d, "x")]) + mul(s2_ * e, lin(1, f), False)
        q = f"({lin(a, b)})" + mul(s1_ * c, inner, False, "[", "]")
        t = (a * X + b) + s1_ * c * (d * X + s2_ * e * (X + f))
    elif form == 1:
        inner = poly([(d + 1, "x")]) + mul(-1, lin(1, f), False)
        q = mul(c, inner, True, "[", "]") + f" + ({lin(a, b)})"
        t = c * ((d + 1) * X - (X + f)) + (a * X + b)
    else:
        g, h = nz(rng, 2, 3), nz(rng, -5, 5)
        in2 = "x" + mul(-g, lin(1, h), False)
        in1 = poly([(d, "x")]) + mul(s2_ * e, in2, False, "[", "]")
        q = poly([(abs(a), "x")]) + mul(-c, in1, False, "\\{", "\\}")
        t = abs(a) * X - c * (d * X + s2_ * e * (X - g * (X + h)))
    if coeffs(t)[0] == 0:
        return s12(rng, i)
    return simp(q, t, work="由內往外去括號")


def s13(rng, i):
    def fc():
        d = rng.choice([2, 3, 4, 5, 6])
        n = rng.choice([n for n in (1, 2, 3, 5) if n < d + 2 and gcd(n, d) == 1 and n != d])
        return Fr(n, d)
    p, r = fc(), fc()
    a, b, c, d = nz(rng, -4, 4), nz(rng, -6, 6), nz(rng, -4, 4), nz(rng, -6, 6)
    s = rng.choice([1, -1])
    q = mul(p, lin(a, b)) + mul(s * r, lin(c, d), False)
    t = p * (a * X + b) + s * r * (c * X + d)
    if coeffs(t)[0] == 0:
        return s13(rng, i)
    return simp(q, t)


def s14(rng, i):
    c1, c2 = rng.sample([2, 3, 4, 5, 6], 2)
    a1, b1 = nz(rng, -4, 5), nz(rng, -9, 9)
    a2, b2 = nz(rng, -4, 5), nz(rng, -9, 9)
    s = rng.choice([1, -1])
    q = f"\\dfrac{{{lin(a1, b1)}}}{{{c1}}} {'+' if s > 0 else '-'} \\dfrac{{{lin(a2, b2)}}}{{{c2}}}"
    L = c1 * c2 // gcd(c1, c2)
    A = L // c1 * a1 + s * (L // c2) * a2
    B = L // c1 * b1 + s * (L // c2) * b2
    if A == 0:
        return s14(rng, i)
    g = gcd(gcd(abs(A), abs(B)), L)
    A, B, D = A // g, B // g, L // g
    if D == 1:
        ans = lin(A, B)
    elif A < 0 and B <= 0:
        ans = f"-\\dfrac{{{lin(-A, -B)}}}{{{D}}}"
    else:
        ans = f"\\dfrac{{{lin(A, B)}}}{{{D}}}"
    t = sp.Rational(1, c1) * (a1 * X + b1) + s * sp.Rational(1, c2) * (a2 * X + b2)
    return dict(q=f"化簡：${q}$", ans=f"${ans}$", work=f"通分，分母取 ${L}$", check=("simp", q, ans, t))


# ================================================================ 依題意列方程式 P.155–156
def eq(q, eq_tex, s, v="x", solved=True):
    work = f"解：${v} = {num(s)}$" if solved else ""
    return dict(q="依題意列出一元一次方程式：" + q, ans=f"${eq_tex}$", work=work, check=("eq", eq_tex, v, s))


def l1(rng, i):
    v = rng.choice("amntxy")
    a, k = rng.randint(2, 12), rng.randint(2, 5)
    s = nz(rng, -9, 12)
    d = rng.choice([2, 3, 4, 5])
    f = Fr(rng.choice([n for n in (1, 2, 3, 4) if n < d and gcd(n, d) == 1]), d)
    sf = d * nz(rng, -4, 5)
    T = [
        (f"比 ${v}$ 大 {a} 的數是 ${num(s + a)}$。", f"{v} + {a} = {num(s + a)}", s),
        (f"比 ${v}$ 小 {a} 的數是 ${num(s - a)}$。", f"{v} - {a} = {num(s - a)}", s),
        (f"比 ${v}$ 的 {k} 倍小 {a} 的數是 ${num(k * s - a)}$。", f"{k}{v} - {a} = {num(k * s - a)}", s),
        (f"比 ${v}$ 的 {k} 倍多 {a} 的數是 ${num(k * s + a)}$。", f"{k}{v} + {a} = {num(k * s + a)}", s),
        (f"${num(f * sf - a)}$ 是比 ${v}$ 的 ${num(f)}$ 倍小 {a} 的數。", f"{num(f)}{v} - {a} = {num(f * sf - a)}", sf),
        (f"${num(f * sf + a)}$ 是比 ${v}$ 的 ${num(f)}$ 倍大 {a} 的數。", f"{num(f)}{v} + {a} = {num(f * sf + a)}", sf),
    ]
    txt, e, sol = T[i % len(T)]
    return eq(txt, e, sol, v)


def l2(rng, i):
    form = i % 7
    who = rng.choice(NAMES)
    if form == 0:
        b, s = rng.randint(2, 6), rng.randint(8, 14)
        return eq(f"{who}今年 $a$ 歲，{b} 年前他是 {s - b} 歲。", f"a - {b} = {s - b}", s, "a")
    if form == 1:
        d, y = rng.randint(2, 6), rng.randint(8, 18)
        more = rng.random() < 0.5
        return eq(f"男生比女生{'多' if more else '少'} {d} 人，女生人數為 $y$ 人，男生人數為 {y + d if more else y - d} 人。",
                  f"y {'+' if more else '-'} {d} = {y + d if more else y - d}", y, "y")
    if form == 2:
        k, p = rng.choice([6, 7, 8, 9]), rng.choice([300, 400, 500, 600, 800, 1000])
        zh = "六七八九"[k - 6]
        return eq(f"某商品的原價是 $p$ 元，打{zh}折後的售價為 {p * k // 10} 元。", f"{num(Fr(k, 10))}p = {p * k // 10}", p, "p")
    if form == 3:
        n, x = rng.randint(2, 5), rng.choice([60, 72, 84, 96, 108, 120, 150])
        return eq(f"一打原子筆 $x$ 元，買 {12 * n} 枝需要 {n * x} 元。", f"{n}x = {n * x}", x)
    if form == 4:
        a, b, c, x = rng.randint(2, 6), rng.randint(2, 6), rng.choice([8, 10, 12]), rng.choice([12, 15, 18, 20, 25, 30])
        return eq(f"一枝原子筆 $x$ 元，一枝鉛筆 {c} 元，買 {a} 枝原子筆和 {b} 枝鉛筆共付 {a * x + b * c} 元。",
                  f"{a}x + {b * c} = {a * x + b * c}", x)
    if form == 5:
        n, c = rng.randint(6, 30), rng.choice([80, 120, 150, 250, 300])
        return eq(f"{n} 人出遊共花費 $x$ 元，平均每人分攤 {c} 元。", f"\\dfrac{{x}}{{{n}}} = {c}", n * c)
    d = rng.choice([2, 3, 4, 5])
    f = Fr(rng.choice([n for n in (1, 2, 3, 4) if n < d and gcd(n, d) == 1]), d)
    y, c = d * rng.randint(6, 15), rng.randint(1, 6)
    return eq(f"已知甲重 {num(f * y + c)} 公斤，乙重 $y$ 公斤，且甲的體重比乙體重的 ${num(f)}$ 倍還多 {c} 公斤。",
              f"{num(f)}y + {c} = {num(f * y + c)}", y, "y")


def _left(e, u):
    return f"會剩下 {e} {u}" if e > 0 else f"會不足 {-e} {u}"


def l3(rng, i, total=None):
    thing, u, who = [("汽水", "瓶", "學生"), ("書", "本", "學生"), ("飲料", "杯", "小朋友"), ("糖果", "顆", "同學")][i % 4]
    p = rng.randint(3, 6)
    q_ = p + rng.randint(1, 2)
    n = rng.randint(8, 25)
    e1 = rng.randint(1, (q_ - p) * n - 1) if rng.random() < 0.8 else -rng.randint(1, 5)
    e2 = e1 - (q_ - p) * n
    # 情境要合理：剩下的要少於人數（否則每人還能再多分 1 個）
    if abs(e2) > 40 or e1 >= n:
        return l3(rng, i, total)
    total = (i % 2 == 1) if total is None else total
    head = f"將一箱{thing}分給一群{who}，若每人分 {p} {u}，{_left(e1, u)}；若每人分 {q_} {u}，{_left(e2, u)}。"
    if not total:
        it = eq(head + f"以 $x$ 表示{who}人數，列出 $x$ 的一元一次方程式。", f"{lin(p, e1)} = {lin(q_, e2)}", n)
        it["work"] += f"　想法：兩邊都是{thing}的總數"
        return it
    tot = p * n + e1
    it = eq(head + f"以 $y$ 表示{thing}的總數，列出 $y$ 的一元一次方程式。",
            f"\\dfrac{{{lin(1, -e1, 'y')}}}{{{p}}} = \\dfrac{{{lin(1, -e2, 'y')}}}{{{q_}}}", tot, "y")
    it["work"] += "　想法：兩邊都是人數＝（總數 - 剩下，或 + 不足）÷ 每人分的數量"
    return it


def l4(rng, i, total=None):
    cls = i % 4 < 2
    p = rng.randint(20, 30) if cls else rng.randint(4, 9)
    q_ = p + rng.randint(1, 2)
    c = rng.randint(8, 20)
    r1 = rng.randint(1, (q_ - p) * c - 1)
    r2 = (q_ - p) * c - r1
    # 情境要合理：多出的人要少於一班（組）人數，否則可以再多編一班；少的人也要少於一班人數
    if r1 >= p or r2 >= q_:
        return l4(rng, i, total)
    x = p * c + r1
    g, gs = ("班", "班級數") if cls else ("組", "組數")
    head = "某國中七年級新生報到後開始編班" if cls else "某社團新生報到後開始分組"
    q = f"{head}，若一{g}編 {p} 人，會多 {r1} 人；若一{g}編 {q_} 人，會少 {r2} 人，且兩種方式的{gs}相等。"
    total = (i % 2 == 0) if total is None else total
    if total:
        it = eq(q + "以 $x$ 表示新生人數，列出 $x$ 的一元一次方程式。",
                f"\\dfrac{{x - {r1}}}{{{p}}} = \\dfrac{{x + {r2}}}{{{q_}}}", x)
        it["work"] += f"　想法：兩邊都是{gs}＝（新生人數 - 多的，或 + 少的）÷ 每{g}人數"
        return it
    it = eq(q + f"以 $y$ 表示{gs}，列出 $y$ 的一元一次方程式。", f"{p}y + {r1} = {q_}y - {r2}", c, "y")
    it["work"] += "　想法：兩邊都是新生人數"
    return it


def l5(rng, i):
    form = i % 4
    n = rng.randint(8, 25)
    x = rng.randint(2, n - 2)
    who = rng.choice(NAMES)
    if form == 0:
        tot = 2 * x + 3 * (n - x)
        q = (f"在班際籃球賽中，{who}投進了 3 分球與 2 分球一共 {n} 球，得到 {tot} 分。已知投進 2 分球 $x$ 球，"
             "則依題意可列出方程式為何？")
        e = f"2x + 3({n} - x) = {tot}"
    elif form == 1:
        hi, lo = rng.choice([(10, 5), (50, 10)])
        tot = hi * x + lo * (n - x)
        q = f"存錢筒裡有 {hi} 元與 {lo} 元硬幣共 {n} 枚，總共 {tot} 元。設 {hi} 元硬幣有 $x$ 枚，則依題意可列出方程式為何？"
        e = f"{hi}x + {lo}({n} - x) = {tot}"
    elif form == 2:
        tot = 2 * x + 4 * (n - x)
        q = f"農場裡有雞和兔子共 {n} 隻，總共有 {tot} 隻腳。設雞有 $x$ 隻，則依題意可列出方程式為何？"
        e = f"2x + 4({n} - x) = {tot}"
    else:
        a, b = rng.choice([(3, 1), (4, 1), (5, 2), (4, 2)])
        tot = a * x - b * (n - x)
        q = (f"一份測驗共 {n} 題，答對一題得 {a} 分，答錯一題扣 {b} 分，{who}全部作答後得到 ${num(tot)}$ 分。"
             "設他答對 $x$ 題，則依題意可列出方程式為何？")
        e = f"{a}x{mul(-b, f'{n} - x', False)} = {num(tot)}"
    return eq(q, e, x)


def l6(rng, i):
    subj = ["數學", "自然", "國文", "英語", "社會"][i % 5]
    for _ in range(500):
        n, hi, lo = rng.randint(20, 36), rng.choice([72, 75, 76, 78, 80, 82, 84]), rng.choice([42, 45, 46, 48, 50, 52, 54])
        x = rng.randint(6, n - 6)
        tot = hi * x + lo * (n - x)
        if tot % n == 0:
            break
    else:
        raise RuntimeError("l6")
    avg = tot // n
    q = (f"某國中七年甲班學生有 {n} 人，第一次段考{subj}平均分數為 {avg} 分，其中及格者的平均分數為 {hi} 分，"
         f"不及格者的平均分數為 {lo} 分。若及格人數有 $x$ 人，則依題意可列出方程式為何？")
    return eq(q, f"{hi}x + {lo}({n} - x) = {avg} \\times {n}", x)


def l7(rng, i):
    who = rng.choice(NAMES)
    form = i % 3
    if form == 0:
        a, b = rng.choice([(2, 3), (2, 4), (3, 6), (2, 6), (3, 4), (4, 6)])
        x = a * b // gcd(a, b) * rng.choice([1, 2])
        t = Fr(x, a) + Fr(x, b)
        q = (f"{who}沿相同的路徑上、下山，共花 {num(t)} 小時，已知上山時速 {a} 公里，下山時速 {b} 公里。"
             "若山路長 $x$ 公里，則依題意可列出方程式為何？")
        return eq(q, f"\\dfrac{{x}}{{{a}}} + \\dfrac{{x}}{{{b}}} = {num(t)}", x)
    a, b = rng.choice([(12, 4), (15, 5), (12, 6), (20, 5), (10, 5), (15, 3), (12, 3)])  # 騎車、走路時速
    x = a * b // gcd(a, b)
    if form == 1:
        t = Fr(x, a) + Fr(x, b)
        q = (f"{who}騎車到圖書館再走路回家，共花 {num(t)} 小時，已知騎車時速 {a} 公里，走路時速 {b} 公里。"
             "若家到圖書館的路長 $x$ 公里，則依題意可列出方程式為何？")
        return eq(q, f"\\dfrac{{x}}{{{a}}} + \\dfrac{{x}}{{{b}}} = {num(t)}", x)
    t = Fr(x, b) - Fr(x, a)
    q = (f"{who}騎車到圖書館再走路回家，已知騎車時速 {a} 公里，走路時速 {b} 公里，走路比騎車多花 {num(t)} 小時。"
         "若家到圖書館的路長 $x$ 公里，則依題意可列出方程式為何？")
    return eq(q, f"\\dfrac{{x}}{{{b}}} - \\dfrac{{x}}{{{a}}} = {num(t)}", x)


def l8(rng, i, total=None):
    who = rng.choice(NAMES)
    act, cup, u, tname = [(f"{who}將瓶裝乳酸飲料倒在相同大小的杯子裡", "杯", "c.c.", "瓶裝乳酸飲料的容量"),
                          ("媽媽將一壺茶倒在相同大小的碗裡", "碗", "毫升", "一壺茶的總量"),
                          (f"{who}將水桶中的水倒入相同大小的水壺", "壺", "公升", "水桶中水的總量")][i % 3]
    cap = rng.choice([2, 3, 4]) if u == "公升" else rng.choice([100, 150, 200, 250, 300])
    p = rng.randint(2, 4)
    q_ = p + rng.randint(1, 3)
    r2 = rng.choice([1, 2, 3]) if u == "公升" else rng.choice([20, 50, 80, 100])
    r1 = r2 + (q_ - p) * cap
    head = f"{act}，倒滿 {p} {cup}時，還剩下 {r1} {u}；倒滿 {q_} {cup}時，還剩下 {r2} {u}。"
    total = (i % 2 == 0) if total is None else total
    if total:
        it = eq(head + f"以 $y$ 表示{tname}，列出 $y$ 的一元一次方程式。",
                f"\\dfrac{{y - {r1}}}{{{p}}} = \\dfrac{{y - {r2}}}{{{q_}}}", p * cap + r1, "y")
        it["work"] += f"　想法：兩邊都是一{cup}的容量＝（總量 - 剩下的）÷ {cup}數"
        return it
    it = eq(head + f"以 $x$ 表示一{cup}的容量，列出 $x$ 的一元一次方程式。", f"{p}x + {r1} = {q_}x + {r2}", cap)
    it["work"] += "　想法：兩邊都是總量"
    return it


def l9(rng, i):
    n1, n2 = rng.sample(NAMES, 2)
    item, u = [("起司蛋糕", "塊"), ("手搖飲", "杯"), ("鉛筆盒", "個"), ("筆記本", "本")][i % 4]
    n, k, x = rng.randint(2, 5), rng.randint(2, 4), rng.choice([30, 35, 40, 45, 50, 60])
    rem = rng.choice([20, 30, 40, 50, 60])
    A, B = n * x + k * rem, n * x + rem
    q = (f"{n1}原有 {A} 元，{n2}原有 {B} 元，兩人一起到店裡各買相同的{item} {n} {u}，"
         f"結果{n1}剩下的錢數是{n2}剩下錢數的 {k} 倍。設{item}每{u} $x$ 元，則依題意可列出方程式為何？")
    it = eq(q, f"{A} - {n}x = {k}({B} - {n}x)", x)
    it["work"] += "　想法：剩下的錢＝原有的 - 花掉的"
    return it


def l10(rng, i):
    t1, t2, u, who = [("巧克力", "水果糖", "個", "學生"), ("鉛筆", "橡皮擦", "個", "學生"), ("蘋果", "橘子", "個", "同學"),
                      ("貼紙", "卡片", "張", "小朋友")][i % 4]
    a, b = rng.randint(3, 9), rng.randint(3, 9)
    e1, e2 = nz(rng, -9, 9), nz(rng, -9, 9)
    x = rng.randint(12, 35)
    tot = (a * x + e1) + (b * x + e2)

    def st(e):
        return f"剩下 {e} {u}" if e > 0 else f"不夠 {-e} {u}"

    q = (f"老師將{t1}與{t2}平分給 $x$ 位{who}，每位可分得{t1} {a} {u}、{t2} {b} {u}，最後{t1}{st(e1)}，{t2}{st(e2)}。"
         f"已知原有{t1}、{t2}共 {tot} {u}，則依題意可列出方程式為何？")
    it = eq(q, f"({lin(a, e1)}) + ({lin(b, e2)}) = {tot}", x)
    it["work"] += f"　{t1}原有 ${lin(a, e1)}$，{t2}原有 ${lin(b, e2)}$"
    return it


# ================================================================ 3-1 代數式的化簡 P.146–147
def _fracsum(parts, L):
    """parts: [(符號, (a, b), 分母)] 表示 ±(ax+b)/分母；整數項用分母 1。回傳最簡的單一分式 LaTeX。"""
    A = sum(s * a * (L // d) for s, (a, b), d in parts)
    B = sum(s * b * (L // d) for s, (a, b), d in parts)
    g = gcd(gcd(abs(A), abs(B)), L)
    A, B, D = A // g, B // g, L // g
    if D == 1:
        return lin(A, B), A
    if A < 0 and B <= 0:
        return f"-\\dfrac{{{lin(-A, -B)}}}{{{D}}}", A
    if A < 0:
        return f"\\dfrac{{{nil(B, A)}}}{{{D}}}", A
    return f"\\dfrac{{{lin(A, B)}}}{{{D}}}", A


def m1(rng, i):
    c1, c2 = rng.sample([2, 3, 4, 5, 6], 2)
    L = c1 * c2 // gcd(c1, c2)
    a1, b1 = nz(rng, 1, 4), nz(rng, -5, 5)
    a2, b2 = nz(rng, 1, 4), nz(rng, -5, 5)
    form = i % 5
    f1 = f"\\dfrac{{{lin(a1, b1)}}}{{{c1}}}"
    f2 = f"\\dfrac{{{lin(a2, b2)}}}{{{c2}}}"
    if form == 0:      # (2x-4)/3 - (9-3x)/5
        f2 = f"\\dfrac{{{nil(b2, a2)}}}{{{c2}}}"
        q, parts = f"{f1} - {f2}", [(1, (a1, b1), c1), (-1, (a2, b2), c2)]
    elif form == 1:    # -(2x-1)/3 + (3x+2)/4
        q, parts = f"-{f1} + {f2}", [(-1, (a1, b1), c1), (1, (a2, b2), c2)]
    elif form == 2:    # 1 - (x-2)/3 - (x+1)/2
        n = rng.randint(1, 6)
        q, parts = f"{n} - {f1} - {f2}", [(1, (0, n), 1), (-1, (a1, b1), c1), (-1, (a2, b2), c2)]
    elif form == 3:    # 6 - 3(x-1)/2 + (2x-3)/3
        n, k = rng.randint(1, 6), rng.choice([2, 3, 5])
        if gcd(k, c1) != 1:
            return m1(rng, i)
        q = f"{n} - \\dfrac{{{k}({lin(1, b1)})}}{{{c1}}} + {f2}"
        parts = [(1, (0, n), 1), (-1, (k, k * b1), c1), (1, (a2, b2), c2)]
    else:              # -(x+1)/2 - (3x-2)/5
        q, parts = f"-{f1} - {f2}", [(-1, (a1, b1), c1), (-1, (a2, b2), c2)]
    ans, A = _fracsum(parts, L)
    if A == 0:
        return m1(rng, i)
    t = sum(s * sp.Rational(1, d) * (a * X + b) for s, (a, b), d in parts)
    return dict(q=f"化簡：${q}$", ans=f"${ans}$", work=f"通分，分母取 ${L}$；分數前是負號時，分子每一項都要變號",
                check=("simp", q, ans, t))


def m2(rng, i):
    form = i % 5
    p, q_ = rng.randint(2, 4), rng.randint(2, 4)
    d = rng.choice([5, 10, 15, 20, 30, 50, 80])
    if form == 0:
        A, C, k, m = rng.choice([100, 120, 150, 200]), rng.choice([50, 60, 80]), rng.randint(2, 3), rng.choice([20, 50, 80, 120, 180])
        v = rng.choice([100, 200, 300, 500])
        t = A * X + C * (k * X + m)
        q = (f"已知動物園的門票成人每人 {A} 元，兒童每人 {C} 元。某日入園參觀的成人有 $x$ 人，兒童人數比成人人數的 {k} 倍多 {m} 人。"
             f"（1）該日門票總收入是多少元？（2）若 $x = {v}$，總收入是多少元？")
        lab = ("元", "元")
    elif form == 1:
        v = rng.choice([200, 250, 280, 300, 320])
        t = p * X + q_ * (X - d)
        q = (f"已知電影院的全票每張 $x$ 元，學生票每張比全票便宜 {d} 元。買 {p} 張全票、{q_} 張學生票，"
             f"（1）共花多少元？（2）若全票每張 {v} 元，共花多少元？")
        lab = ("元", "元")
    elif form == 2:
        d = rng.choice([5, 10, 15])
        v = rng.choice([25, 30, 35, 40, 45])
        t = p * X + q_ * (X + d)
        q = (f"已知一杯珍珠奶茶的售價是 $x$ 元，一杯梅子綠茶比珍珠奶茶多 {d} 元。"
             f"（1）買 {p} 杯珍珠奶茶和 {q_} 杯梅子綠茶共多少元？（2）當 $x = {v}$ 時，共多少元？")
        lab = ("元", "元")
    elif form == 3:
        d = rng.choice([5, 10, 15, 20])
        N = rng.choice([500, 1000])
        t = p * X + q_ * (X - d)
        t2 = N - t
        q = (f"麵店一碗酸辣麵 $x$ 元，一碗肉羹麵比酸辣麵便宜 {d} 元。"
             f"（1）買 {p} 碗酸辣麵與 {q_} 碗肉羹麵共需付多少元？（2）承（1），付 {N} 元可找回多少元？")
        a1, a2 = lin(*coeffs(t)), lin(*coeffs(t2))
        return dict(q="列式並化簡：" + q, ans=f"（1）${a1}$ 元　（2）${a2}$ 元",
                    work=f"（2）${N} - ({a1})$，括號前是負號，括號內每一項都要變號", check=("multi", [(a1, t), (a2, t2)]))
    else:
        n, m, k, c = rng.randint(5, 20), rng.randint(2, 5), rng.randint(2, 4), rng.randint(1, 5)
        a = S("a")
        t = n * a + m * (k * a + c)
        a1 = lin(*coeffs(t, "a"), "a")
        q = f"若磚頭每塊 $a$ 公斤，磁磚每箱 $({lin(k, c, 'a')})$ 公斤，則 {n} 塊磚頭與 {m} 箱磁磚共重多少公斤？"
        return dict(q="列式並化簡：" + q, ans=f"${a1}$ 公斤", work="", check=("multi", [(a1, t)]))
    a1 = lin(*coeffs(t))
    val = t.subs(X, v)
    return dict(q="列式並化簡：" + q, ans=f"（1）${a1}$ {lab[0]}　（2）${val}$ {lab[1]}", work="",
                check=("multi", [(a1, t), (str(val), val)]))


def m3(rng, i):
    H, c = rng.randint(5, 9), rng.randint(2, 5)
    if i % 2 == 0:   # 左上缺角（講解）：上邊 x-b、缺角寬 c 高 d、左邊 e、右邊 H
        b, d = rng.randint(1, 5), rng.randint(2, H - 2)
        e = H - d
        t = (X - b + c) * H - c * d
        fig = dict(pts=[(2.6, 7), (10, 7), (10, 0), (0, 0), (0, 3.1), (2.6, 3.1)],
                   labels=[(6.3, 7.35, f"$x - {b}$", "center", "bottom"), (10.3, 3.5, f"${H}$", "left", "center"),
                           (-0.3, 1.55, f"${e}$", "right", "center"), (2.3, 5.05, f"${d}$", "right", "center"),
                           (1.3, 3.4, f"${c}$", "center", "bottom")])
        work = f"補成大長方形再扣掉缺角：$({lin(1, c - b)}) \\times {H} - {c} \\times {d}$"
    else:            # 左下缺角（演練）：上邊 ax+b、左邊 x、右邊 H、缺角下緣寬 c
        a, b = rng.randint(1, 3), rng.randint(1, 6)
        t = (a * X + b) * H - c * (H - X)
        fig = dict(pts=[(0, 7), (10, 7), (10, 0), (4, 0), (4, 2.6), (0, 2.6)],
                   labels=[(5, 7.35, f"${lin(a, b)}$", "center", "bottom"), (10.3, 3.5, f"${H}$", "left", "center"),
                           (-0.3, 4.8, "$x$", "right", "center"), (2, 2.25, f"${c}$", "center", "top")])
        work = f"補成大長方形再扣掉缺角：$({lin(a, b)}) \\times {H} - {c} \\times ({H} - x)$"
    it = word("下圖中每個角都是直角，以含 $x$ 的式子表示此圖形的面積，並化簡。", lin(*coeffs(t)), t, work)
    it["fig"] = fig
    return it


def m4(rng, i):
    if i % 3 != 2:
        N, k, c = rng.choice([100, 120, 150, 200, 240, 300]), rng.randint(2, 5), rng.randint(2, 9)
        less = rng.random() < 0.7
        sc = -c if less else c
        jia = k * X + sc
        bing = N - jia - X
        diff = jia - bing
        a1, a2, a3 = lin(*coeffs(jia)), lin(*coeffs(bing)), lin(*coeffs(diff))
        q = (f"將 {N} 分成甲、乙、丙三數，設乙數為 $x$，甲數比乙數的 {k} 倍{'少' if less else '多'} {c}。"
             "（1）甲數為多少？（2）丙數為多少？（3）若甲數比丙數大，則甲、丙兩數的差為多少？")
        return dict(q=q, ans=f"（1）${a1}$　（2）${a2}$　（3）${a3}$",
                    work=f"（2）${N} - ({a1}) - x$　（3）$({a1}) - ({a2})$，減去括號時每一項都要變號",
                    check=("multi", [(a1, jia), (a2, bing), (a3, diff)]))
    p, q_ = rng.sample([2, 3, 4, 5], 2)
    N = rng.choice([48, 60, 64, 72, 80, 96, 120])
    t = X / p + (N - X) / q_
    ans, _ = _fracsum([(1, (1, 0), p), (1, (-1, N), q_)], p * q_ // gcd(p, q_))
    q = (f"將 {N} 分成甲、乙兩數，設甲數為 $x$。（1）乙數為多少？"
         f"（2）甲數的 $\\dfrac{{1}}{{{p}}}$ 與乙數的 $\\dfrac{{1}}{{{q_}}}$ 之和為多少？")
    a1 = nil(N, -1)
    return dict(q=q, ans=f"（1）${a1}$　（2）${ans}$", work="", check=("multi", [(a1, N - X), (ans, t)]))


def m5(rng, i):
    form = i % 4
    if form == 0:
        v = rng.choice("xy")
        d1, d2 = rng.sample([2, 3, 4, 5, 6], 2)
        f1 = Fr(rng.choice([n for n in range(1, 8) if gcd(n, d1) == 1]), d1)
        f2 = Fr(rng.choice([n for n in range(1, 8) if gcd(n, d2) == 1]), d2)
        s = rng.choice([1, -1, -1])
        if f1 + s * f2 == 0:
            return m5(rng, i)
        return simp(f"{num(f1)}{v} {'+' if s > 0 else '-'} {num(f2)}{v}", (f1 + s * f2) * S(v), v)
    if form == 1:
        return s6(rng, 5)
    if form == 2:
        v = "x"
        a, b, c = nz(rng, 2, 6), nz(rng, -5, 5), nz(rng, -9, 9)
        d, e, f = nz(rng, 2, 5), nz(rng, 1, 5), -rng.randint(1, 9)
        q, t = mul(a, lin(b, c, v)) + mul(-d, lin(e, f, v), False), a * (b * X + c) - d * (e * X + f)
        if coeffs(t)[0] == 0:
            return m5(rng, i)
        ex = poly([(a * b, "x"), (a * c, ""), (-d * e, "x"), (-d * f, "")])
        return simp(q, t, work=f"去括號：${ex}$")
    return s13(rng, i)


def m6(rng, i):
    for _ in range(200):
        a, b, c, d, h = rng.randint(2, 9), nz(rng, -5, 9), rng.randint(2, 9), nz(rng, -5, 9), rng.randint(3, 9)
        if (a + c) * h % 2 == 0 and (b + d) * h % 2 == 0 and a != c:
            break
    t = ((a * X + b) + (c * X + d)) * h / 2
    q = (f"若一梯形的上底為 $({lin(a, b)})$ 公分，下底為 $({lin(c, d)})$ 公分，高為 {h} 公分，"
         "則此梯形的面積為多少平方公分？（以含 $x$ 的式子表示，並化簡）")
    return word(q, lin(*coeffs(t)), t, f"（上底 + 下底）× 高 ÷ 2 ＝ $({lin(a + c, b + d)}) \\times {h} \\div 2$")


def m7(rng, i):
    form = i % 10
    a, b, c = rng.randint(2, 6), rng.randint(2, 9), rng.randint(2, 5)
    N = rng.choice([20, 30, 40, 50])
    k = rng.choice([6, 7, 8, 9])
    # (敘述, 對錯, 說明, 改正後的寫法)；解答頁只印「×　應為 改正」，不印說明
    T = [
        (f"${N} - {a}x = {N - a}x$", False, f"${N}$ 和 ${a}x$ 不是同類項，不能合併", f"${N} - {a}x$（不能合併）"),
        ("若有一個二位數的十位數字為 $x$，個位數字為 $y$，則此二位數的值為 $xy$", False, "應為 $10x + y$；$xy$ 是 $x \\times y$", "$10x + y$"),
        (f"${b} \\div {a}x = \\dfrac{{{b}}}{{{a}}}x$", False, f"${b} \\div {a}x = \\dfrac{{{b}}}{{{a}x}}$，$x$ 在分母", f"$\\dfrac{{{b}}}{{{a}x}}$"),
        ("四個連續偶數中，最小的數為 $x$，則其餘三數分別為 $x + 2$、$x + 4$ 和 $x + 6$", True, "", ""),
        (f"$({lin(a, -b)}) \\times (-{c}) = {a}x - {b} - {c}$", False, f"要用分配律：${lin(-a * c, b * c)}$", f"${lin(-a * c, b * c)}$"),
        (f"$-({lin(a, -b)}) = {lin(-a, -b)}$", False, f"括號內每一項都要變號：${lin(-a, b)}$", f"${lin(-a, b)}$"),
        (f"$-{c}({lin(a, -b)}) = {lin(-a * c, b * c)}$", True, f"$-{c} \\times (-{b}) = +{b * c}$", ""),
        (f"原價 $x$ 元的商品打 {k} 折，售價是 ${k}x$ 元", False, f"應為 ${num(Fr(k, 10))}x$ 元", f"${num(Fr(k, 10))}x$ 元"),
        (f"${N} - ({lin(a, -b)}) = {lin(-a, N - b)}$", False, f"減去括號時每一項都要變號：${lin(-a, N + b)}$", f"${lin(-a, N + b)}$"),
        ("三個連續奇數中，最小的數為 $x$，則其餘兩數分別為 $x + 1$ 和 $x + 3$", False, "連續奇數相差 2，應為 $x + 2$ 和 $x + 4$", "$x + 2$ 和 $x + 4$"),
    ]
    st, ok, why, fix = T[form]
    chk = None
    if "=" in st and st.startswith("$") and "\\div" not in st:
        l, r = st.strip("$").split("=")
        chk = (l, r, ok)
    return dict(q="判斷下列敘述是否正確，正確的打「○」，錯誤的打「×」並改正：\n" + st + "。",
                ans="○" if ok else f"×　應為 {fix}", work=why, check=("tf", chk))


# ================================================================ 錯題補救專練
def r1(rng, i):
    """括號前是負號或負數：第二項也要變號（Calvin 2026-12-06 最主要的錯）。"""
    a, b = rng.randint(2, 6), rng.randint(2, 9)
    c, d, k, m = rng.randint(2, 5), rng.randint(2, 9), rng.randint(2, 5), rng.randint(2, 4)
    N = rng.choice([50, 100, 120, 200])
    form = i % 5
    if form == 0:
        q, t, ex = f"-{k}({lin(a, -b)})", -k * (a * X - b), None
    elif form == 1:
        q, t = f"{N} - ({lin(a, -b)})", N - (a * X - b)
        ex = poly([(N, ""), (-a, "x"), (b, "")])
    elif form == 2:
        q, t = f"{m}({lin(a, b)}) - {k}({lin(c, -d)})", m * (a * X + b) - k * (c * X - d)
        ex = poly([(m * a, "x"), (m * b, ""), (-k * c, "x"), (k * d, "")])
    elif form == 3:
        q, t = f"{N} - ({lin(a, -b)}) - x", N - (a * X - b) - X
        ex = poly([(N, ""), (-a, "x"), (b, ""), (-1, "x")])
    else:
        q, t = f"({lin(a, -b)}) - ({lin(c, -d)})", (a * X - b) - (c * X - d)
        ex = poly([(a, "x"), (-b, ""), (-c, "x"), (d, "")])
    if coeffs(t)[0] == 0:
        return r1(rng, i)
    return simp(q, t, work=(f"去括號：${ex}$；" if ex else "") + "負號乘進去，括號內每一項都變號（負負得正）")


def r2(rng, i):
    """未知數是「總量」的列式：（總量 ∓ 餘數）÷ 每份 ＝ 份數。"""
    return [l3, l4, l8][i % 3](rng, i, total=True)


# ================================================================ 解一元一次方程式（移項法則）P.159
def dec(n) -> str:
    """十分位小數：Fr(-14, 10) → 1.4（正負號由 poly 處理）。"""
    n = Fr(n)
    assert 10 % n.denominator == 0, n
    s = f"{float(n):.1f}"
    return s[:-2] if s.endswith(".0") else s


def solve_item(eq_tex, s, v="x", intro="解下列方程式：", work=""):
    return dict(q=f"{intro}${eq_tex}$", ans=f"${v} = {num(s)}$", work=work, check=("eq", eq_tex, v, s))


def _tenths_eq(rng, s, neg_lead):
    """ax + b = cx + d（係數皆為十分位小數）；neg_lead=True 時移項後 x 的係數 a−c 為負。"""
    while True:
        a = Fr(nz(rng, -9, 9), 10)
        c = Fr(nz(rng, -12, 12), 10)
        if a == c or (neg_lead and a - c >= 0):
            continue
        b = Fr(nz(rng, -30, 30), 10)
        d = (a - c) * s + b
        if d == 0 or 10 % d.denominator or abs(d) > 5:
            continue
        return a, b, c, d


def e8(rng, i):
    """P.159 例題 8：ax ± b = c、x/k ± b = c、(p/q)x ± b = c。"""
    v = "xy"[i % 2]
    form = i % 3
    if form == 0:
        a, s, b = nz(rng, -9, 9, (1, -1)), nz(rng, -9, 9), nz(rng, -15, 15)
        return solve_item(f"{lin(a, b, v)} = {a * s + b}", s, v)
    if form == 1:
        k = rng.randint(2, 6)
        s, b = k * nz(rng, -6, 8), nz(rng, -12, 12)
        sign = "-" if rng.random() < 0.3 else ""
        coef = -1 if sign else 1
        return solve_item(f"{sign}\\dfrac{{{v}}}{{{k}}}{' - ' if b < 0 else ' + '}{abs(b)} = {coef * s // k + b}", s, v)
    q = rng.choice([3, 4, 5, 6, 7])
    p = rng.choice([n for n in range(1, q) if gcd(n, q) == 1 and n > 1] or [1])
    p = -p if rng.random() < 0.3 else p
    s, b = q * nz(rng, -5, 6), nz(rng, -15, 15)
    return solve_item(f"{poly([(Fr(p, q), v), (b, '')])} = {Fr(p, q) * s + b}", s, v)


def e9(rng, i):
    """P.159 例題 9：兩邊都有 x（整數係數，或十分位小數係數）。"""
    if i % 2 == 0:
        while True:
            a, c = nz(rng, -9, 9), nz(rng, -9, 9)
            if a == c:
                continue
            s = rng.choice([nz(rng, -8, 8)] * 3 + [Fr(nz(rng, -4, 4), rng.choice([2, 3, 5]))])
            b = nz(rng, -20, 20)
            d = (a - c) * s + b
            if Fr(d).denominator == 1 and d != 0:
                return solve_item(f"{lin(a, b)} = {lin(c, d)}", s)
    s = rng.choice([nz(rng, -6, 6), nz(rng, -6, 6), Fr(rng.choice([-1, 1]), 2)])
    a, b, c, d = _tenths_eq(rng, Fr(s), neg_lead=rng.random() < 0.5)
    return solve_item(f"{poly([(a, 'x'), (b, '')], dec)} = {poly([(c, 'x'), (d, '')], dec)}", s)


def e10(rng, i):
    """P.159 例題 10：含括號，先用分配律去括號再移項。"""
    v = "xy"[i % 2]
    form = i % 4
    s = nz(rng, -9, 9)
    if form == 0:   # a(x+b) = c(x+d)
        while True:
            a, c, b = rng.randint(2, 7), rng.randint(2, 7), nz(rng, -6, 6)
            if a == c:
                continue
            d_num = a * (s + b) - c * s
            if d_num % c == 0 and d_num // c != 0:
                return solve_item(f"{a}({lin(1, b, v)}) = {c}({lin(1, d_num // c, v)})", s, v)
    if form == 1:   # a(x+b) - c(x+d) = e
        a, c, b, d = rng.randint(2, 6), rng.randint(2, 6), nz(rng, -6, 6), nz(rng, -6, 6)
        if a == c:
            return e10(rng, i)
        e = a * (s + b) - c * (s + d)
        return solve_item(f"{a}({lin(1, b, v)}) - {c}({lin(1, d, v)}) = {e}", s, v)
    if form == 2:   # ay + c(y+d) = e
        a, c, d = nz(rng, -6, 8), rng.randint(2, 6), nz(rng, -15, 15)
        if a + c == 0:
            return e10(rng, i)
        return solve_item(f"{a}{v} + {c}({lin(1, d, v)}) = {a * s + c * (s + d)}", s, v)
    # a(x - b) - (cx - d) = e
    a, b, c, d = rng.randint(2, 6), nz(rng, -6, 6), rng.randint(2, 6), nz(rng, -9, 9)
    if a == c:
        return e10(rng, i)
    e = a * (s - b) - (c * s - d)
    return solve_item(f"{a}({lin(1, -b, v)}) - ({lin(c, -d, v)}) = {e}", s, v)


def r3(rng, i):
    """小數方程式，移項後 x 的係數是負數：除以負數時答案要變號（Calvin 2026-12-08 的錯）。"""
    s = [nz(rng, -6, 6), Fr(rng.choice([-1, 1]), 2), -rng.randint(1, 6), Fr(rng.choice([-1, 1]), rng.choice([2, 5])),
         nz(rng, -6, 6)][i % 5]
    a, b, c, d = _tenths_eq(rng, Fr(s), neg_lead=True)
    return solve_item(f"{poly([(a, 'x'), (b, '')], dec)} = {poly([(c, 'x'), (d, '')], dec)}", s,
                      intro="解下列方程式，並把答案代回原式驗算：", work="移項後 $x$ 的係數是負數，兩邊同除以負數，答案要變號")


# ================================================================ 含分數、特殊型方程式與應用 P.160
def _fterm(a, b, m, first=True, sign=1):
    """±(ax+b)/m 的 LaTeX；m == 1 時不寫分數線（整數係數一次式加括號）。"""
    if m == 1:
        body = lin(a, b)
        if first:
            return ("-" if sign < 0 else "") + (f"({body})" if sign < 0 else body)
        return (" - " if sign < 0 else " + ") + f"({body})"
    body = f"\\dfrac{{{lin(a, b)}}}{{{m}}}"
    if first:
        return ("-" if sign < 0 else "") + body
    return (" - " if sign < 0 else " + ") + body


def _two_dens(rng):
    while True:
        m, n = rng.sample([2, 3, 4, 5, 6, 7], 2)
        if m * n // gcd(m, n) <= 30:
            return m, n


def _num_val(a, b, m, s):
    return Fr(a * s + b, m)


def e11(rng, i):
    """P.160 類型 11：含分數的方程式，先同乘分母的最小公倍數化成整數係數。"""
    form = i % 3
    while True:
        s = nz(rng, -8, 8)
        m, n = _two_dens(rng)
        a, c = nz(rng, -5, 7), nz(rng, -5, 7)
        b, d = nz(rng, -12, 12), nz(rng, -12, 12)
        L = m * n // gcd(m, n)
        if form == 0:
            if (a * s + b) * n % m or a * n == c * m:
                continue
            # (ax+b)/m = (cx+d')/n：由解反推 d'
            rhs_num = Fr(a * s + b, m) * n
            if rhs_num.denominator != 1:
                continue
            d = int(rhs_num) - c * s
            if d == 0:
                continue
            return solve_item(f"{_fterm(a, b, m)} = {_fterm(c, d, n)}", s)
        if a * n == c * m:
            continue
        k = _num_val(a, b, m, s) - _num_val(c, d, n, s)
        if k == 0:
            continue
        if form == 1 and k.denominator != 1:
            continue
        if form == 2 and k.denominator == 1:
            continue
        if form == 2 and L % k.denominator:
            continue
        return solve_item(f"{_fterm(a, b, m)}{_fterm(c, d, n, first=False, sign=-1)} = {num(k)}", s)


def r4(rng, i):
    """去分母時「每一項」都要乘公分母，整數項、不帶分母的項也要乘（Calvin 2026-12-12 的錯）。"""
    form = i % 5
    while True:
        s = nz(rng, -8, 8)
        m, n = _two_dens(rng)
        a, c = nz(rng, -5, 6), nz(rng, -5, 6)
        b, d = nz(rng, -12, 12), nz(rng, -12, 12)
        if a * n == c * m:
            continue
        if form in (0, 1):     # (ax+b)/m ± (cx+d)/n = k
            sg = -1 if form == 0 else 1
            k = _num_val(a, b, m, s) + sg * _num_val(c, d, n, s)
            if k.denominator != 1 or k == 0 or a * n + sg * c * m == 0:
                continue
            tex = f"{_fterm(a, b, m)}{_fterm(c, d, n, first=False, sign=sg)} = {num(k)}"
        elif form == 2:        # (ax+b)/m - k = (cx+d)/n
            k = _num_val(a, b, m, s) - _num_val(c, d, n, s)
            if k.denominator != 1 or k <= 0:
                continue
            tex = f"{_fterm(a, b, m)} - {num(k)} = {_fterm(c, d, n)}"
        elif form == 3:        # px - (cx+d)/n = k（px 沒有分母）
            p = nz(rng, -4, 5)
            if p * n == c:
                continue
            k = p * s - _num_val(c, d, n, s)
            if k.denominator != 1 or k == 0:
                continue
            tex = f"{lin(p, 0)}{_fterm(c, d, n, first=False, sign=-1)} = {num(k)}"
        else:                  # (ax+b)/m = k - (cx+d)/n
            k = _num_val(a, b, m, s) + _num_val(c, d, n, s)
            if k.denominator != 1 or k == 0 or a * n + c * m == 0:
                continue
            tex = f"{_fterm(a, b, m)} = {num(k)}{_fterm(c, d, n, first=False, sign=-1)}"
        return solve_item(tex, s, intro="解下列方程式（去分母時每一項都要乘公分母）：",
                          work="整數項、沒有分母的項也要乘公分母")


def e12(rng, i):
    """P.160 類型 12：特殊型的一元一次方程式（x = 常數 + 一串分數項；多層括號）。"""
    if i % 2 == 0:
        r = [2, 3, 2, 3, 4][(i // 2) % 5]
        t = 3 if r <= 3 else 2
        p = r - 1
        c = rng.choice([1, 2, 3, -1, -2])
        terms = []
        for k in range(1, t + 1):
            den = r ** k
            terms.append(f"\\dfrac{{{'' if p == 1 else p}x}}{{{den}}}")
        s = c * r ** t
        return dict(solve_item(f"x = {c} + " + " + ".join(terms), s), wide=True)
    while True:
        s = nz(rng, -9, 9)
        if (i // 2) % 2 == 0:   # ax - {bx - [(x+p) - (cx+q)]} = e
            a, b, c = rng.randint(2, 6), rng.randint(2, 6), rng.randint(2, 4)
            p, q = nz(rng, -9, 9), nz(rng, -9, 9)
            coef = a - b + 1 - c
            if coef == 0:
                continue
            e = a * s - (b * s - ((s + p) - (c * s + q)))
            tex = f"{a}x - \\{{{b}x - [({lin(1, p)}) - ({lin(c, q)})]\\}} = {e}"
        else:                    # ax - {k - m[x + (x+p)]} = e
            a, k, mm, p = rng.randint(2, 7), nz(rng, -6, 6), rng.randint(2, 4), nz(rng, -6, 6)
            e = a * s - (k - mm * (s + (s + p)))
            tex = f"{a}x - \\{{{k} - {mm}[x + ({lin(1, p)})]\\}} = {e}"
        return dict(solve_item(tex, s), wide=True)


def e13(rng, i):
    """P.160 類型 13：代入求值與解方程式（表格題拆成單題）。"""
    v = "x"
    if i % 2 == 0:   # 給 x 值求代數式的值
        if rng.random() < 0.5:
            q = rng.choice([2, 3, 4])
            s = Fr(nz(rng, -7, 7), q)
            if s.denominator == 1:
                s = Fr(1, q)
            a = q * rng.choice([1, 2, -1, 3])
        else:
            s = Fr(nz(rng, -6, 6))
            q = rng.choice([2, 3])
            a = Fr(rng.choice([1, 2, -1]), q)
        b = nz(rng, -9, 9)
        expr = lin(a, b)
        val = a * s + b
        return dict(q=f"當 ${v} = {num(s)}$ 時，求 ${expr}$ 的值。", ans=f"${num(val)}$",
                    work="", check=("value", expr, v, sp.Rational(s.numerator, s.denominator), val))
    # 給代數式的值，求 x
    if rng.random() < 0.5:
        a, b = nz(rng, -6, 6, (1, -1)), nz(rng, -9, 9)
        s = rng.choice([Fr(nz(rng, -8, 8)), Fr(nz(rng, -7, 7), 2)])
        if (a * s + b).denominator != 1:
            s = Fr(nz(rng, -8, 8))
    else:
        q = rng.choice([2, 3, 4, 5])
        a = Fr(rng.choice([n for n in range(1, q + 2) if gcd(n, q) == 1]), q)
        b = rng.choice([0, nz(rng, -6, 6)])
        s = Fr(nz(rng, -6, 6)) * q / gcd(q, 1)
        if rng.random() < 0.4:
            s = Fr(rng.choice([1, 2, 3]), a.numerator)
    val = a * s + b
    expr = lin(a, b)
    return dict(q=f"若 ${expr} = {num(val)}$，求 ${v}$ 的值。", ans=f"${v} = {num(s)}$", work="",
                check=("eq", f"{expr} = {num(val)}", v, s))


# ---------------------------------------------------------------- 題型表
# 代號 → 產生器。題型的小節、課本出處、名稱、常見錯因放在題型庫 題型/<單元>/<代號>.yaml。
def r5(rng, i):
    """減號後面的分數：分子先加括號，乘完公分母再一項一項變號（Calvin 2026-12-14 R4、E12 的錯）。

    每題都有「− (cx+d)/n」，而且分子的兩項都不是 0，變號錯了答案一定不對。
    """
    form = i % 4
    while True:
        s = nz(rng, -8, 8)
        m, n = _two_dens(rng)
        a, c = nz(rng, -5, 6), nz(rng, -5, 6)
        b, d = nz(rng, -12, 12), nz(rng, -12, 12)
        if form == 0:      # (ax+b)/m - (cx+d)/n = k
            if a * n == c * m:
                continue
            k = _num_val(a, b, m, s) - _num_val(c, d, n, s)
            if k.denominator != 1 or k == 0:
                continue
            tex = f"{_fterm(a, b, m)}{_fterm(c, d, n, first=False, sign=-1)} = {num(k)}"
        elif form == 1:    # px - (cx+d)/n = k
            p = nz(rng, -4, 5)
            if p * n == c:
                continue
            k = p * s - _num_val(c, d, n, s)
            if k.denominator != 1 or k == 0:
                continue
            tex = f"{lin(p, 0)}{_fterm(c, d, n, first=False, sign=-1)} = {num(k)}"
        elif form == 2:    # k - (cx+d)/n = (ax+b)/m
            if a * n == -c * m:
                continue
            k = _num_val(a, b, m, s) + _num_val(c, d, n, s)
            if k.denominator != 1 or k == 0:
                continue
            tex = f"{num(k)}{_fterm(c, d, n, first=False, sign=-1)} = {_fterm(a, b, m)}"
        else:              # (ax+b)/m - (cx+d)/n = ex + f
            e = nz(rng, -4, 4)
            if Fr(a, m) - Fr(c, n) == e:
                continue
            f = _num_val(a, b, m, s) - _num_val(c, d, n, s) - e * s
            if f.denominator != 1 or f == 0:
                continue
            tex = f"{_fterm(a, b, m)}{_fterm(c, d, n, first=False, sign=-1)} = {lin(e, int(f))}"
        return solve_item(tex, s, intro="解下列方程式（減號後面的分數，分子先加括號再變號）：",
                          work="−(cx+d) 乘開後兩項都要變號")


def r6(rng, i):
    """時間差與總時間的列式：總時間用加、時間差用減，等號右邊放小時數（Calvin 2026-12-14 L7 的錯）。"""
    who = rng.choice(NAMES)
    ctx = (i // 2) % 3
    diff = i % 2 == 0
    if ctx == 0:
        a, b = rng.choice([(12, 4), (15, 5), (12, 6), (20, 5), (10, 5), (15, 3), (12, 3), (18, 6)])
        fast, slow = "騎車", "走路"
        trip = f"{who}騎車到圖書館再走路回家"
        road = "家到圖書館的路長"
    elif ctx == 1:
        b, a = rng.choice([(2, 3), (2, 4), (3, 6), (2, 6), (3, 4), (4, 6)])
        a, b = max(a, b), min(a, b)
        fast, slow = "下山", "上山"
        trip = f"{who}沿相同的路徑上、下山"
        road = "山路長"
    else:
        a, b = rng.choice([(60, 40), (60, 30), (80, 40), (90, 60), (60, 20), (80, 60)])
        fast, slow = "回程", "去程"
        trip = f"{who}開車從甲地到乙地再沿原路回來"
        road = "甲、乙兩地的距離"
    unit = "公里"
    x = a * b // gcd(a, b) * rng.choice([1, 2])
    if ctx == 1:   # 上山寫在前面，照課本的說法
        speeds = f"已知{slow}時速 {b} {unit}，{fast}時速 {a} {unit}"
    else:
        speeds = f"已知{fast}時速 {a} {unit}，{slow}時速 {b} {unit}"
    if diff:
        t = Fr(x, b) - Fr(x, a)
        if rng.random() < 0.5:
            cond = f"{slow}比{fast}多花 {num(t)} 小時"
        else:
            cond = f"{fast}比{slow}少花 {num(t)} 小時"
        q = f"{trip}，{speeds}，{cond}。若{road} $x$ {unit}，則依題意可列出方程式為何？"
        return eq(q, f"\\dfrac{{x}}{{{b}}} - \\dfrac{{x}}{{{a}}} = {num(t)}", x)
    t = Fr(x, a) + Fr(x, b)
    q = f"{trip}，共花 {num(t)} 小時，{speeds}。若{road} $x$ {unit}，則依題意可列出方程式為何？"
    return eq(q, f"\\dfrac{{x}}{{{a}}} + \\dfrac{{x}}{{{b}}} = {num(t)}", x)


# ================================================================ 混合練習卷一～四（2026-12-14，固定題目）
# 題目照 Jason 那邊的「凱文 混合練習卷 一～四」：每張 6 題計算＋4 題應用題（剩下與不足、時間差／總時間）。
# 應用題要列式並解出未知數；解答給方程式、解與答案的意思。
def _wp(q, eq_tex, v, s, meaning):
    return dict(q=q, ans=f"${eq_tex}$，${v} = {num(s)}$，{meaning}", work="", check=("eq", eq_tex, v, s))


_MIX = {
    "X1": [
        ("8 - (3x - 4) = x", 3),
        ("5x - 2(x + 3) = 9", 5),
        ("-4x + 9 = 2x - 15", 4),
        ("\\dfrac{x + 3}{2} - \\dfrac{x - 1}{3} = 3", 7),
        ("3x - \\dfrac{2x - 5}{3} = 11", 4),
        ("4x - \\{3 - [x - (2x + 1)]\\} = -10", -2),
        ("將一疊貼紙分給一群同學，若每人分 7 張，會剩下 5 張；若每人分 8 張，會不足 3 張。以 $x$ 表示同學人數，列出方程式並求出 $x$。",
         "7x + 5 = 8x - 3", "x", 8, "同學 8 人"),
        ("將一箱書分給一群學生，若每人分 4 本，會剩下 9 本；若每人分 6 本，會不足 5 本。以 $y$ 表示書的總數，列出方程式並求出 $y$，再算出學生有幾人。",
         "\\dfrac{y - 9}{4} = \\dfrac{y + 5}{6}", "y", 37, "書 37 本，學生 7 人"),
        ("小明騎車到圖書館再走路回家，共花 4 小時，已知騎車時速 12 公里，走路時速 4 公里。若家到圖書館的路長 $x$ 公里，列出方程式並求出 $x$。",
         "\\dfrac{x}{12} + \\dfrac{x}{4} = 4", "x", 12, "路長 12 公里"),
        ("阿華沿相同的路徑上、下山，已知上山時速 2 公里，下山時速 4 公里，上山比下山多花 2 小時。若山路長 $x$ 公里，列出方程式並求出 $x$。",
         "\\dfrac{x}{2} - \\dfrac{x}{4} = 2", "x", 8, "山路 8 公里"),
    ],
    "X2": [
        ("10 - 3(x - 2) = x", 4),
        ("2(x - 3) - (4x - 1) = 7", -6),
        ("-0.3x + 1.4 = 0.5x - 2.6", 5),
        ("\\dfrac{2x + 1}{5} - \\dfrac{x - 2}{2} = 1", 2),
        ("x - \\dfrac{x + 4}{3} = 2 - x", 2),
        ("5x - \\{x - [3x - (x - 6)]\\} = 30", 4),
        ("將一袋糖果分給一群小朋友，若每人分 6 顆，會剩下 4 顆；若每人分 7 顆，會不足 3 顆。以 $x$ 表示小朋友人數，列出方程式並求出 $x$。",
         "6x + 4 = 7x - 3", "x", 7, "小朋友 7 人"),
        ("將一箱汽水分給一群學生，若每人分 3 瓶，會不足 2 瓶；若每人分 2 瓶，會剩下 8 瓶。以 $y$ 表示汽水的總數，列出方程式並求出 $y$，再算出學生有幾人。",
         "\\dfrac{y + 2}{3} = \\dfrac{y - 8}{2}", "y", 28, "汽水 28 瓶，學生 10 人"),
        ("小美騎車到公園再走路回家，已知騎車時速 10 公里，走路時速 5 公里，走路比騎車多花 1 小時。若家到公園的路長 $x$ 公里，列出方程式並求出 $x$。",
         "\\dfrac{x}{5} - \\dfrac{x}{10} = 1", "x", 10, "路長 10 公里"),
        ("小傑沿相同的路徑上、下山，共花 8 小時，已知上山時速 3 公里，下山時速 5 公里。若山路長 $x$ 公里，列出方程式並求出 $x$。",
         "\\dfrac{x}{3} + \\dfrac{x}{5} = 8", "x", 15, "山路 15 公里"),
    ],
    "X3": [
        ("3x - (5 - 2x) = 15", 4),
        ("7 - 2(3x - 1) = 3x - 18", 3),
        ("-5x - 6 = x + 18", -4),
        ("\\dfrac{x - 2}{4} - \\dfrac{x - 5}{6} = 1", 8),
        ("-0.7x - 0.6 = 0.3x + 2.4", -3),
        ("\\dfrac{3x - 1}{2} - 2(x - 1) = -1", 5),
        ("將一盒色筆分給一群學生，若每人分 3 支，會剩下 11 支；若每人分 5 支，會剩下 1 支。以 $x$ 表示學生人數，列出方程式並求出 $x$。",
         "3x + 11 = 5x + 1", "x", 5, "學生 5 人"),
        ("將一袋餅乾分給一群小朋友，若每人分 8 片，會不足 6 片；若每人分 6 片，會剩下 4 片。以 $y$ 表示餅乾的總數，列出方程式並求出 $y$，再算出小朋友有幾人。",
         "\\dfrac{y + 6}{8} = \\dfrac{y - 4}{6}", "y", 34, "餅乾 34 片，小朋友 5 人"),
        ("媽媽開車到阿姨家，去程時速 30 公里，回程時速 45 公里，去程比回程多花 1 小時。若家到阿姨家的路長 $x$ 公里，列出方程式並求出 $x$。",
         "\\dfrac{x}{30} - \\dfrac{x}{45} = 1", "x", 90, "路長 90 公里"),
        ("小宇騎車到運動場再跑步回家，共花 3 小時，已知騎車時速 12 公里，跑步時速 6 公里。若家到運動場的路長 $x$ 公里，列出方程式並求出 $x$。",
         "\\dfrac{x}{12} + \\dfrac{x}{6} = 3", "x", 12, "路長 12 公里"),
    ],
    "X4": [
        ("6 - (x - 8) = 3x + 2", 3),
        ("4(x + 1) - 3(2x - 3) = 5", 4),
        ("0.2x - 3 = 0.7x + 2", -10),
        ("\\dfrac{5x - 2}{3} - \\dfrac{x + 4}{2} = 2", 4),
        ("-3x - \\dfrac{4 - x}{2} = 3", -2),
        ("2x - \\{4 - [3 - (x - 5)]\\} = 13", 9),
        ("將一箱書分給一群學生，若每人分 5 本，會不足 4 本；若每人分 4 本，會剩下 6 本。以 $x$ 表示學生人數，列出方程式並求出 $x$。",
         "5x - 4 = 4x + 6", "x", 10, "學生 10 人"),
        ("將一袋糖果分給一群小朋友，若每人分 6 顆，會不足 4 顆；若每人分 8 顆，會不足 18 顆。以 $y$ 表示糖果的總數，列出方程式並求出 $y$，再算出小朋友有幾人。",
         "\\dfrac{y + 4}{6} = \\dfrac{y + 18}{8}", "y", 38, "糖果 38 顆，小朋友 7 人"),
        ("小安騎車到書店再走路回家，已知騎車時速 12 公里，走路時速 4 公里，騎車比走路少花 1 小時。若家到書店的路長 $x$ 公里，列出方程式並求出 $x$。",
         "\\dfrac{x}{4} - \\dfrac{x}{12} = 1", "x", 6, "路長 6 公里"),
        ("翰翰沿相同的路徑上、下山，共花 5 小時，已知上山時速 4 公里，下山時速 6 公里。若山路長 $x$ 公里，列出方程式並求出 $x$。",
         "\\dfrac{x}{4} + \\dfrac{x}{6} = 5", "x", 12, "山路 12 公里"),
    ],
}


def _mix(code):
    def gen(rng, i):
        row = _MIX[code][i % len(_MIX[code])]
        if len(row) == 2:
            return dict(solve_item(row[0], row[1], intro="解方程式："), wide=True)
        return dict(_wp(*row), wide=True)
    gen.__name__ = code.lower()
    return gen


# ================================================================ 3-3 應用問題（習作 P.57–59，課本 P.193–198 例 3–7、精熟題）
# 2026-12-15 依 Jason 拍的習作 P.57–59 照片。每題要自己設未知數、列式、解出答案。
# 解答：設什麼為 x、方程式、解、答案的意思（列式不唯一，等價的式子算對）。
def _ap(q, setv, eq_tex, v, s, meaning):
    return dict(q=q, ans=f"設{setv}：${eq_tex}$，${v} = {num(s)}$；{meaning}", work="",
                check=("eq", eq_tex, v, s), wide=True)


def _d(n) -> str:
    """小數到百分位：Fr(21, 20) → 1.05。"""
    n = Fr(n)
    assert 100 % n.denominator == 0, n
    s = f"{float(n):.2f}".rstrip("0").rstrip(".")
    return s


_W1 = [("綜合水果禮盒", "盒", "鮮花", "束", "某公司"), ("蛋糕", "個", "飲料", "杯", "班長"),
       ("筆記本", "本", "原子筆", "枝", "老師"), ("大人票", "張", "兒童票", "張", "王先生"),
       ("便當", "個", "湯", "碗", "店長")]


def w1(rng, i):
    """例 3：一個甲加一個乙共 S 元，買 a 個甲、b 個乙共 T 元，求其中一種的單價。"""
    A, ua, B, ub, who = _W1[i % len(_W1)]
    while True:
        pa, pb = rng.randrange(60, 500, 10), rng.randrange(20, 300, 10)
        a, b = rng.randint(2, 6), rng.randint(2, 8)
        if a != b and pa > pb:
            break
    S_, T_ = pa + pb, a * pa + b * pb
    ask_b = i % 2 == 0
    item, u, s = (B, ub, pb) if ask_b else (A, ua, pa)
    q = (f"{A}一{ua}和{B}一{ub}共 {S_} 元，{who}共買了{A} {a} {ua}和{B} {b} {ub}，"
         f"合計 {T_} 元，則{item}一{u}多少元？")
    eq_tex = f"{a}({S_} - x) + {b}x = {T_}" if ask_b else f"{a}x + {b}({S_} - x) = {T_}"
    return _ap(q, f"{item}一{u} $x$ 元", eq_tex, "x", s, f"{item}一{u} {s} 元")


_W2 = [("糖果", "顆", "全班同學"), ("鉛筆", "枝", "一群學生"), ("橘子", "個", "一群小朋友"), ("貼紙", "張", "球隊隊員")]


def w2(rng, i):
    """例 4：平分東西，剩下與不夠，求人數和總數。"""
    thing, u, who = _W2[i % len(_W2)]
    while True:
        p = rng.randint(3, 8)
        q_ = p + rng.randint(1, 2)
        n = rng.randint(8, 35)
        e1 = rng.randint(1, (q_ - p) * n - 1) if rng.random() < 0.8 else -rng.randint(1, 6)
        e2 = e1 - (q_ - p) * n
        if abs(e2) <= 45 and e1 < n and e2 != 0:
            break
    tot = p * n + e1
    q = (f"將一袋{thing}平分給{who}，如果每人分 {p} {u}，{_left(e1, u)}；如果每人分 {q_} {u}，"
         f"{_left(e2, u)}，則共有多少人？這一袋{thing}共有多少{u}？").replace("不足", "不夠")
    meaning = f"{n} 人，{thing} {tot} {u}"
    if i % 2 == 0:
        return _ap(q, "人數 $x$ 人", f"{lin(p, e1)} = {lin(q_, e2)}", "x", n, meaning)
    eq_tex = f"\\dfrac{{{lin(1, -e1)}}}{{{p}}} = \\dfrac{{{lin(1, -e2)}}}{{{q_}}}"
    return _ap(q, f"{thing}共 $x$ {u}", eq_tex, "x", tot, meaning)


_ZH = "零一二三四五六七八九"
_DISC = {90: "九折", 80: "八折", 70: "七折", 60: "六折", 85: "八五折", 75: "七五折", 95: "九五折", 65: "六五折"}
_W3 = [("雙球鞋", "商店"), ("件外套", "服飾店"), ("台電風扇", "家電行"), ("個書包", "文具店"), ("支手錶", "鐘錶行")]


def w3(rng, i):
    """例 5：成本加成當定價，打折賣出，賺或賠，求成本。"""
    item, shop = _W3[i % len(_W3)]
    while True:
        k = rng.randint(2, 6)
        d = rng.choice(list(_DISC))
        m = Fr(10 + k, 10)
        f = m * Fr(d, 100) - 1
        c = rng.randrange(200, 6001, 100)
        P_ = c * f
        if f != 0 and P_.denominator == 1 and abs(P_) >= 20 and (i % 5 != 4 or f < 0):
            break
    P_ = int(P_)
    gain = f"老闆可賺 {P_} 元" if P_ > 0 else f"老闆會賠 {-P_} 元"
    q = (f"{shop}促銷某{item}，如果以成本加{_ZH[k]}成當定價，售出時按定價打{_DISC[d]}，則{gain}。"
         f"如果這{item}的成本是 $x$ 元，則：(1) 以含 $x$ 的一元一次式表示定價（須化簡）。"
         f"(2) 列出一元一次方程式。(3) 求成本。")
    if P_ > 0:
        eq_tex = f"{_d(m)}x \\times {_d(Fr(d, 100))} - x = {P_}"
    else:
        eq_tex = f"x - {_d(m)}x \\times {_d(Fr(d, 100))} = {-P_}"
    it = _ap(q, "成本 $x$ 元", eq_tex, "x", c, f"成本 {c} 元")
    it["ans"] = f"(1) ${_d(m)}x$ 元　(2) ${eq_tex}$　(3) {c} 元"
    return it


# 情境：(去程說法, 速率說法, 時間單位, 距離問句, 速率組合(去, 回), 去的動作, 回的動作)
_W4 = [
    ("有一台堆高機，貨叉由底部上升到頂部，再下降回到底部", "上升的速率為每秒 {a} 公分，下降的速率為每秒 {b} 公分",
     "秒", "貨叉底部到頂部的距離為多少公分", [(30, 40), (20, 30), (25, 50), (40, 60), (30, 45), (20, 25)], "上升", "下降"),
    ("{who}從家裡跑步到公園，再沿原路走路回家", "跑步每分鐘 {a} 公尺，走路每分鐘 {b} 公尺",
     "分鐘", "家到公園的距離為多少公尺", [(150, 60), (120, 80), (200, 50), (180, 60), (150, 100), (160, 80)], "跑步", "走路"),
    ("一艘船從甲港順流開到乙港，再逆流開回甲港", "順流時速 {a} 公里，逆流時速 {b} 公里",
     "小時", "甲、乙兩港的距離為多少公里", [(30, 20), (24, 16), (36, 18), (40, 24), (25, 20)], "去程", "回程"),
    ("{who}搭纜車上山，再沿原路走路下山", "纜車每分鐘 {a} 公尺，走路每分鐘 {b} 公尺",
     "分鐘", "山下到山上的距離為多少公尺", [(200, 50), (150, 60), (120, 40), (180, 60)], "上山", "下山"),
]


def w4(rng, i):
    """例 6：來回兩段速率不同，給總時間（或時間差），求距離。"""
    trip, sp_, tu, ask, pairs, go, back = _W4[i % len(_W4)]
    who = rng.choice(NAMES)
    a, b = rng.choice(pairs)
    L = a * b // gcd(a, b)
    diff = i % 3 == 2
    while True:
        x = L * rng.randint(1, 4)
        t = Fr(x, a) - Fr(x, b) if diff else Fr(x, a) + Fr(x, b)
        if t.denominator == 1 and t != 0 and abs(t) <= 60:
            break
    trip = trip.format(who=who)
    speeds = sp_.format(a=a, b=b)
    stay = "（不計停留時間）" if i % len(_W4) == 0 else ""
    if diff:
        slow, fast, s1, s2 = (go, back, a, b) if a < b else (back, go, b, a)
        q = f"{trip}，{speeds}，{slow}比{fast}多花 {abs(t)} {tu}，則{ask}？"
        eq_tex = f"\\dfrac{{x}}{{{s1}}} - \\dfrac{{x}}{{{s2}}} = {abs(t)}"
    else:
        q = f"{trip}，共花 {t} {tu}{stay}，{speeds}，則{ask}？"
        eq_tex = f"\\dfrac{{x}}{{{a}}} + \\dfrac{{x}}{{{b}}} = {t}"
    unit_ = ask[ask.index("多少") + 2:]
    return _ap(q, f"距離 $x$ {unit_}", eq_tex, "x", x, f"{x} {unit_}")


_W5 = [("100 元鈔票", "500 元鈔票", 100, 500, "張", "總價值為"), ("100 元鈔票", "1000 元鈔票", 100, 1000, "張", "總價值為"),
       ("5 元硬幣", "10 元硬幣", 5, 10, "枚", "總金額為"), ("10 元硬幣", "50 元硬幣", 10, 50, "枚", "總金額為"),
       ("優待票（每張 {s} 元）", "全票（每張 {l} 元）", None, None, "張", "收入")]


def w5(rng, i):
    """例 7：兩種面額共 N 張（枚），總值 T，求其中一種的數量。"""
    A, B, sm, lg, u, tv = _W5[i % len(_W5)]
    if sm is None:
        sm, lg = rng.choice([(150, 250), (120, 200), (60, 100), (180, 300), (200, 350)])
        A, B = A.format(s=sm), B.format(l=lg)
    n = rng.randint(6, 30)
    k = rng.randint(1, n - 1)          # 小面額的數量
    T_ = sm * k + lg * (n - k)
    ask_small = i % 3 != 2
    if "優待" in A:
        q = f"某場表演賣出{A}和{B}共 {n} {u}，{tv} {T_} 元，則{(A if ask_small else B).split("（")[0]}賣出多少{u}？"
    else:
        q = f"有{A}和{B}共 {n} {u}，{tv} {T_} 元，則{A if ask_small else B}有多少{u}？"
    nm = (A if ask_small else B).split("（")[0]
    if ask_small:
        return _ap(q, f"{nm} $x$ {u}", f"{sm}x + {lg}({n} - x) = {T_}", "x", k, f"{nm} {k} {u}")
    return _ap(q, f"{nm} $x$ {u}", f"{sm}({n} - x) + {lg}x = {T_}", "x", n - k, f"{nm} {n - k} {u}")


_W6 = [("冰棒", "支", "超商", 20), ("布丁", "個", "麵包店", 25), ("筆記本", "本", "文具店", 40),
       ("原子筆", "枝", "書局", 15), ("飲料", "瓶", "超市", 30)]


def w6(rng, i):
    """精熟題 1：再多買幾個就全部打折，反而比現在便宜 c 元。"""
    item, u, shop, p = _W6[i % len(_W6)]
    who = rng.choice(NAMES)
    while True:
        d = rng.choice([90, 80, 85, 95, 75])
        m = 1 if i % 4 != 3 else 2
        x = rng.randint(5, 30)
        c = p * x - p * (x + m) * Fr(d, 100)
        if c.denominator == 1 and 10 <= c:
            break
    c = int(c)
    final = i % 2 == 0
    q = (f"已知{item} 1 {u} {p} 元，{who}去{shop}買一些{item}，結帳時店員告訴{who}：「如果你再多買 {m} {u}{item}"
         f"就可以全部打{_DISC[d]}，價錢會比現在便宜 {c} 元。」{who}說：「好！我多買 {m} {u}。」"
         + (f"最後{who}買了多少{u}{item}？" if final else f"{who}原本想買多少{u}{item}？"))
    eq_tex = f"{p}x - {p}(x + {m}) \\times {_d(Fr(d, 100))} = {c}"
    meaning = f"原本 {x} {u}，最後買 {x + m} {u}" if final else f"原本想買 {x} {u}"
    return _ap(q, f"原本想買 $x$ {u}", eq_tex, "x", x, meaning)


def w7(rng, i):
    """精熟題 2：正方形剪兩次長條，兩條面積相等（或相差 k），求原邊長。"""
    who = rng.choice(NAMES)
    mode = 0 if i % 3 != 2 else rng.choice([1, -1])
    while True:
        a = rng.randint(2, 6)
        b = rng.randint(a + 1, 10)
        x = rng.randint(b + 3, 30)
        k = b * (x - a) - a * x
        if (mode == 0 and k == 0) or (mode == 1 and k > 0) or (mode == -1 and k < 0):
            break
    if mode == 0:
        cond, eq_tex = "兩次剪下的長條面積相等", f"{a}x = {b}(x - {a})"
    elif mode == 1:
        cond, eq_tex = f"第二次剪下的長條面積比第一次多 {k} 平方公分", f"{b}(x - {a}) - {a}x = {k}"
    else:
        cond, eq_tex = f"第一次剪下的長條面積比第二次多 {-k} 平方公分", f"{a}x - {b}(x - {a}) = {-k}"
    q = (f"{who}將一張正方形紙片剪去寬為 {a} 公分的長條後，再從剩下的長方形紙片上，沿著平行短邊的方向，"
         f"剪下寬為 {b} 公分的長條。如果{cond}，求原正方形紙片的邊長。")
    return _ap(q, "邊長 $x$ 公分", eq_tex, "x", x, f"邊長 {x} 公分")


def wm(rng, i):
    """應用題綜合：一頁 7 題，W1–W7 各一題（2026-12-15 Jason 指定）。情境輪替用亂數，每張不同。"""
    return GEN[f"W{i % 7 + 1}"](rng, rng.randrange(60))


# ================================================================ 補救：比較關係（2026-12-25）
_ONE_ANS = "依序寫出定價、售價、哪一個比較大，再列方程式並求成本："


def r7(rng, i):
    """成本、定價、售價先分三步寫，再判斷賺賠列式（Calvin 2026-12-25 W3 五次錯四次）。賺賠各半、順序打散。"""
    gain = i % 10 in (0, 1, 4, 6, 9)
    item = ["外套", "書包", "手錶", "球鞋", "電風扇"][i % 5]
    while True:
        k, d = rng.randint(2, 6), rng.choice(list(_DISC))
        m = Fr(10 + k, 10)
        sell = m * Fr(d, 100)
        c = rng.randrange(200, 3001, 100)
        diff = c * (sell - 1)
        if (diff > 0) == gain and diff.denominator == 1 and abs(diff) >= 10 and 1000 % sell.denominator == 0:
            break
    P_ = abs(int(diff))
    st = f"{float(sell):.3f}".rstrip("0").rstrip(".")
    eq_tex = f"{st}x - x = {P_}" if gain else f"x - {st}x = {P_}"
    q = (f"{_ONE_ANS}{item}的成本是 $x$ 元，加{_ZH[k]}成當定價，再按定價打{_DISC[d]}賣出，"
         f"結果{'賺' if gain else '賠'} {P_} 元。")
    big = "售價" if gain else "成本"
    return dict(q=q, ans=f"定價 ${_d(m)}x$，售價 ${st}x$，{big}較大；${eq_tex}$，成本 {c} 元", work="",
                check=("eq", eq_tex, "x", c), wide=True)


_CMP = "先寫出哪一個量比較大，再列方程式並求 $x$："


def r8(rng, i):
    """比較關係的列式：大 − 小 = 差。剪長條、多買打折、時間差輪流出（Calvin 2026-12-25 W7、W6 與 12-14 L7）。"""
    kind = i % 3
    if kind == 0:                                   # 剪長條：第一次多／第二次多
        while True:
            a = rng.randint(2, 6)
            b, x = rng.randint(a + 1, 10), rng.randint(12, 30)
            k = a * x - b * (x - a)
            if k != 0 and (k > 0) == (i % 2 == 0) and abs(k) <= 60:
                break
        big = "第一次" if k > 0 else "第二次"
        small = "第二次" if k > 0 else "第一次"
        rel = f"{big}的面積比{small}多" if rng.random() < 0.5 else f"{small}的面積比{big}少"
        q = (f"正方形紙片的邊長是 $x$ 公分，先剪去寬 {a} 公分的長條，再從剩下的長方形沿平行短邊的方向剪下寬 {b} 公分的長條，"
             f"{rel} {abs(k)} 平方公分。")
        eq_tex = f"{a}x - {b}(x - {a}) = {k}" if k > 0 else f"{b}(x - {a}) - {a}x = {-k}"
        bigtxt = f"{big}較大"
    elif kind == 1:                                 # 多買 m 個打折，反而便宜
        thing, u, _, p = _W6[(i // 3) % len(_W6)]
        while True:
            d, m, x = rng.choice([90, 80, 85, 75]), rng.randint(1, 2), rng.randint(6, 30)
            c = p * x - p * (x + m) * Fr(d, 100)
            if c.denominator == 1 and c >= 10:
                break
        q = f"{thing} 1 {u} {p} 元，原本要買 $x$ {u}；如果多買 {m} {u}就全部打{_DISC[d]}，總價反而比原本便宜 {c} 元。"
        eq_tex = f"{p}x - {p}(x + {m}) \\times {_d(Fr(d, 100))} = {c}"
        bigtxt = "原價較大"
    else:                                           # 時間差：慢的花的時間多
        a, b = rng.choice([(200, 50), (150, 60), (120, 80), (150, 100), (180, 60)])
        L = a * b // gcd(a, b)
        while True:
            x = L * rng.randint(1, 4)
            t = Fr(x, b) - Fr(x, a)
            if t.denominator == 1:
                break
        rel = f"走路比跑步多花 {t} 分鐘" if rng.random() < 0.5 else f"跑步比走路少花 {t} 分鐘"
        q = f"家到公園的路長 $x$ 公尺，跑步去每分鐘 {a} 公尺，走路回來每分鐘 {b} 公尺，{rel}。"
        eq_tex = f"\\dfrac{{x}}{{{b}}} - \\dfrac{{x}}{{{a}}} = {t}"
        bigtxt = "走路時間較大"
    return dict(q=_CMP + q, ans=f"{bigtxt}；${eq_tex}$，$x = {x}$", work="", check=("eq", eq_tex, "x", x), wide=True)


def r9(rng, i):
    """最後一步：把 x 的係數化成 1（Calvin 2026-12-25 E13 (6)(8) 兩份都錯在 −3x=−6、2/3 x=4 這一步）。"""
    kind = i % 5
    while True:
        s = nz(rng, -12, 12)
        if abs(s) < 2:
            continue
        if kind == 0:                               # −3x = −6
            a = Fr(-rng.randint(2, 9))
            b = 0
        elif kind in (1, 3):                        # 2/3 x = 4、−3/4 x = 6
            n, m = rng.choice([(2, 3), (3, 4), (3, 2), (4, 3), (2, 5), (5, 2), (4, 5), (5, 3)])
            a = Fr(n, m) * (1 if kind == 1 else -1)
            b = 0
        elif kind == 2:                             # −3x − 2 = −8
            a, b = Fr(-rng.randint(2, 7)), nz(rng, -9, 9)
        else:                                       # 2/3 x − 1 = 3
            n, m = rng.choice([(2, 3), (3, 4), (3, 2), (2, 5), (4, 3)])
            a, b = Fr(n, m) * rng.choice([1, -1]), nz(rng, -6, 6)
        r = a * s + b
        if r.denominator == 1 and r != 0 and (a * s).denominator == 1:
            break
    return solve_item(f"{poly([(a, 'x'), (b, '')])} = {num(r)}", s)


# ================================================================ 三天複習（2026-12-25～27，一天一張；純應用題 7 題、計算混應用 10 題）
def _pick(gen, i, pred=lambda it: True):
    """用 gen 出題，直到符合 pred（指定賺賠、時間差、第幾次較大等）。"""
    def f(rng):
        while True:
            it = gen(rng, i)
            if pred(it):
                return it
    return f


def _old(q, ans, eq_tex, s):
    """舊錯題重現：題目固定。"""
    return lambda rng: dict(q=q, ans=ans, work="舊錯題", check=("eq", eq_tex, "x", Fr(s)), wide=True)


def _has(*ws):
    return lambda it: all(w in it["q"] for w in ws)


_GAIN, _LOSS = _has("賺"), _has("賠")
_CUT1 = lambda it: it["ans"].startswith("第一次較大")   # noqa: E731
_CUT2 = lambda it: it["ans"].startswith("第二次較大")   # noqa: E731

def _ONE(it):
    """(ax+b)/m − (cx+d)/n，而且 n 是 m 的倍數（乘完公分母，減號後面的係數是 1）。"""
    d = [int(v) for v in re.findall(r"\}\{(\d+)\}", it["q"])]
    return len(d) == 2 and d[1] % d[0] == 0


def _step(q, n, unit_, *fs):
    """先數字、再換成 x：（1）用 n 算，（2）用 x 表示。fs＝每個答案的（函數, 印出的式子）。"""
    nums = [num(Fr(f(Fr(n)))) for f, _ in fs]
    ans = "（1）" + "、".join(f"${v}$" for v in nums) + f" {unit_}　（2）" + "、".join(f"${t}$" for _, t in fs) + f" {unit_}"
    pairs = [(v, f(sp.Integer(n))) for v, (f, _) in zip(nums, fs)] + [(t, f(X)) for f, t in fs]
    return lambda rng: dict(q=q, ans=ans.replace(" 　", "　").rstrip(), work="", check=("multi", pairs), wide=True)


def _ex(tex, ans, truth):
    """代數式：只能化簡。"""
    return lambda rng: dict(q=f"${tex}$", ans=f"${ans}$", work="沒有等號，分母要留著", check=("simp", tex, ans, truth))


def _eqn(tex, s):
    """方程式：求 x。"""
    return lambda rng: dict(q=f"${tex}$", ans=f"$x = {s}$", work="有等號，兩邊可以同乘公分母", check=("eq", tex, "x", Fr(s)))


def _only(q, opts, k, s, want):
    """四選一：把 s 代入每個選項，只有第 k 個（0 起算）的「左右相等」是 want。解答印代號加選項內容。"""
    tag = [f"({c}) ${o}$" for c, o in zip("ABCD", opts)]
    text = q + "\n" + "　　".join(tag[:2]) + "\n" + "　　".join(tag[2:])
    return lambda rng: dict(q=text, ans=f"{'ABCD'[k]}　${opts[k]}$", work="", check=("only", opts, k, s, want))


def _fill(q, ans, eq_tex, s, v="x", pairs=()):
    """填答題：eq_tex 的解是 s；pairs 是另外要核對的（印出的式子, 真值）。"""
    return lambda rng: dict(q=q, ans=ans, work="", check=("all", [("eq", eq_tex, v, Fr(s)), ("multi", list(pairs))]))


def _step2(q, tex, truth, unit_):
    """用 x 表示的總數：把每一份加起來再化簡。"""
    return lambda rng: dict(q=q, ans=f"${tex}$ {unit_}", work="", check=("multi", [(tex, truth)]))


def _sq(q, cells, ans, eq_tex, s, pairs):
    """3×3 方格題：cells 是九格由左到右、由上到下的字，印在題目右邊。"""
    f = _fill(q, ans, eq_tex, s, pairs=pairs)
    return lambda rng: {**f(rng), "cells": cells}


_T = {
    # 第 1 天：帶步驟，先找誰大
    "T1": ("建議 30 分鐘。先寫哪一個量比較大，用「大減小等於差」列式，再求解：", [
        _pick(r7, 0, _GAIN), _pick(r7, 2, _LOSS), _pick(r8, 0, _CUT1), _pick(r8, 4), _pick(r8, 2),
        _pick(r7, 3, _LOSS), _pick(r8, 3, _CUT2)]),
    # 第 2 天：計算 5 題＋應用 5 題，(1)(2)(6)(7) 是舊錯題
    "T2": ("建議 35 分鐘。(1)–(5) 解方程式；(6)–(10) 列方程式並求解：", [
        _old("$-3x - 2 = -8$", "$x = 2$", "-3x - 2 = -8", 2),
        _old("$\\dfrac{2}{3}x = 4$", "$x = 6$", "\\dfrac{2}{3}x = 4", 6),
        _pick(r9, 4, _has("-\\dfrac")), _pick(r5, 1), _pick(r5, 0),
        _old("手錶的成本是 $x$ 元，加四成當定價，再按定價打六五折賣出，結果賠 225 元。",
             "$x - 0.91x = 225$，成本 2500 元", "x - 0.91x = 225", 2500),
        _old("正方形紙片的邊長是 $x$ 公分，先剪去寬 6 公分的長條，再從剩下的長方形沿平行短邊的方向剪下寬 7 公分的長條，"
             "第一次的面積比第二次多 26 平方公分。",
             "$6x - 7(x - 6) = 26$，$x = 16$", "6x - 7(x - 6) = 26", 16),
        _pick(r8, 2), _pick(r8, 7), _pick(r7, 4, _GAIN)]),
    # 第 3 天：驗收，題目用完整敘述、沒有提示、題型打散
    "T3": ("建議 30 分鐘。不看舊卷，寫出設 $x$、方程式、答案和單位，再代回檢查：", [
        _pick(w6, 0), _pick(w3, 4, _LOSS), _pick(w4, 5), _pick(w2, 2), _pick(w7, 2, _has("第一次剪下的長條面積比第二次多")),
        _pick(w3, 1, _GAIN), _pick(w5, 2, lambda it: 3 <= it["check"][3])]),
    # 2026-12-26 補救：減號後面的分數乘完公分母後係數是 1，漏了整個變號；(1)(4)(6)(9) 是舊錯題
    "T4": ("建議 20 分鐘。減號後面的分子先加括號，再把每一項變號：", [
        _old("$2x - \\dfrac{3x + 11}{2} = -2$", "$x = 7$", "2x - \\dfrac{3x + 11}{2} = -2", 7),
        _pick(r5, 1), _pick(r5, 1),
        _old("$-4x - \\dfrac{-3x + 8}{2} = 16$", "$x = -8$", "-4x - \\dfrac{-3x + 8}{2} = 16", -8),
        _pick(r5, 1),
        _old("$\\dfrac{-4x + 11}{3} - \\dfrac{5x - 10}{6} = 14$", "$x = -4$",
             "\\dfrac{-4x + 11}{3} - \\dfrac{5x - 10}{6} = 14", -4),
        _pick(r5, 0, _ONE), _pick(r5, 0, _ONE),
        _old("$\\dfrac{6x + 7}{5} + \\dfrac{x - 6}{4} = -3$", "$x = -2$", "\\dfrac{6x + 7}{5} + \\dfrac{x - 6}{4} = -3", -2),
        _pick(r5, 1)]),
    # 2026-12-27 3-1 第 12 回：打星號（還不會）的題目，先用數字算，再把數字換成 x
    "T5": ("建議 35 分鐘。(1) 先用數字列式算一次；(2) 把數字換成 $x$，照同樣的算法列式並化簡：", [
        _step("飲料每杯 30 元，買 4 杯；麵包買 5 個，付 500 元。（1）麵包每個 20 元，應找回多少元？（2）麵包每個 $x$ 元，應找回多少元？",
              20, "元", (lambda n: 500 - 30 * 4 - n * 5, "380 - 5x")),
        _step("把 40 分成大、小兩數，求「大數的 3 倍」與「小數的 2 倍」的和。（1）大數是 25 時，和是多少？（2）大數是 $x$ 時，和是多少？",
              25, "", (lambda n: 3 * n + 2 * (40 - n), "x + 80")),
        _step("用 4 個 50 元硬幣和幾張 100 元鈔票，剛好買 5 瓶相同的果汁。（1）鈔票有 3 張，1 瓶多少元？（2）鈔票有 $x$ 張，1 瓶多少元？",
              3, "元", (lambda n: (50 * 4 + 100 * n) / 5, "20x + 40")),
        _step("5 個人的體重是連續偶數，求最重的人和 5 人平均各是多少公斤。（1）最輕的人是 40 公斤。（2）最輕的人是 $x$ 公斤。",
              40, "公斤", (lambda n: n + 8, "x + 8"), (lambda n: (n + n + 2 + n + 4 + n + 6 + n + 8) / 5, "x + 4")),
        _step("從家裡到公園，去時每小時走 4 公里，回程每小時走 6 公里，來回共要花幾小時？（1）家裡到公園 12 公里。（2）家裡到公園 $x$ 公里。",
              12, "小時", (lambda n: n / 4 + n / 6, "\\dfrac{5}{12}x")),
        _step("把紅緞帶的三分之一和藍緞帶的四分之一重疊黏在一起，黏好後全長共是多少公分？（1）重疊處長 10 公分。（2）重疊處長 $x$ 公分。",
              10, "公分", (lambda n: n * 3 + n * 4 - n, "6x")),
        _step("哥哥給弟弟 20 元後，哥哥的錢剛好是弟弟的 2 倍，弟弟原有多少元？（1）哥哥原有 100 元。（2）哥哥原有 $x$ 元。",
              100, "元", (lambda n: (n - 20) / 2 - 20, "\\dfrac{1}{2}x - 30"))]),
    # 2026-12-27：代數式只能化簡，方程式才能去分母求 x；同一個式子兩種題目混著出
    "T6": ("建議 25 分鐘。沒有等號的只化簡，分母要留著；有等號的可以去分母，求出 $x$：", [
        _ex("\\dfrac{x + 3}{2} - \\dfrac{x - 1}{3}", "\\dfrac{x + 11}{6}", (X + 3) / 2 - (X - 1) / 3),
        _eqn("\\dfrac{x + 3}{2} - \\dfrac{x - 1}{3} = 3", 7),
        _eqn("\\dfrac{7 - 5x}{3} + \\dfrac{4 - 3x}{5} = -15", 8),
        _ex("\\dfrac{7 - 5x}{3} + \\dfrac{4 - 3x}{5}", "\\dfrac{47 - 34x}{15}", (7 - 5 * X) / 3 + (4 - 3 * X) / 5),
        _ex("2x - \\dfrac{x - 5}{4}", "\\dfrac{7x + 5}{4}", 2 * X - (X - 5) / 4),
        _eqn("2x - \\dfrac{x - 5}{4} = 17", 9),
        _ex("3(x - 2) - 2(4 - x)", "5x - 14", 3 * (X - 2) - 2 * (4 - X)),
        _eqn("3(x - 2) - 2(4 - x) = 1", 3),
        _eqn("\\dfrac{2(2x - 3)}{3} - \\dfrac{4 - x}{2} = 7", 6),
        _ex("\\dfrac{2(2x - 3)}{3} - \\dfrac{4 - x}{2}", "\\dfrac{11x - 24}{6}", 2 * (2 * X - 3) / 3 - (4 - X) / 2)]),
    # 2026-12-28 3-2 第 13 回：代入檢查（1–5）、移項變號與整體（6–8）、列式（9、10）
    "T7": ("建議 35 分鐘。每題都要寫過程（寫不下寫背面），求出答案後代回原式檢查：", [
        _fill("把 $x = 4$ 代入 $3(x - 2) = x + 2$，左邊是多少？右邊是多少？4 是不是它的解？",
              "左邊 6，右邊 6，是", "3(x - 2) = x + 2", 4, pairs=[("6", 3 * (4 - 2)), ("6", 4 + 2)]),
        _only("4 是下列哪一個方程式的解？（把 4 代入每一個選項的左右兩邊）",
              ["3x - 5 = x + 1", "2(x + 1) = 3x", "\\dfrac{x}{2} = x - 3", "\\dfrac{x + 2}{3} = \\dfrac{x}{2}"], 3, 4, True),
        _fill("$x = 3$ 是方程式 $2(x + a) = 5x - 1$ 的解，求 $a$。", "$a = 4$", "2(3 + a) = 5 \\times 3 - 1", 4, "a"),
        _fill("當 $x = -2$ 時，$a(3x - 1) + 5$ 與 $ax + 20$ 的值相等，求 $a$。", "$a = -3$",
              "a \\times (3 \\times (-2) - 1) + 5 = a \\times (-2) + 20", -3, "a"),
        _only("先解 $2x + 1 = 7 - x$，再找出下列哪一個方程式的解和它不同？",
              ["2x + x = 7 - 1", "3(x + 2) = 2(8 - x)", "\\dfrac{x + 4}{2} = \\dfrac{6 - x}{3}", "\\dfrac{x + 4}{3} = \\dfrac{6 - x}{2}"], 2, 2, False),
        _fill("解 $8 + \\dfrac{x}{3} = -1$。", "$x = -27$", "8 + \\dfrac{x}{3} = -1", -27),
        _fill("$3x + 1$ 的倒數是 $-\\dfrac{1}{5}$，求 $x$。", "$x = -2$", "3x + 1 = -5", -2),
        _fill("已知 $\\dfrac{0.37}{0.59}x + 7 = 3$，求 $\\dfrac{37}{59}x$ 的值。", "$-4$",
              "\\dfrac{37}{59}x + 7 = 3", Fr(-4 * 59, 37), pairs=[("\\dfrac{0.37}{0.59}", sp.Rational(37, 59))]),
        _fill("甲票每張 $x$ 元，乙票比甲票便宜 50 元。甲票賣出 200 張，乙票比甲票多賣 30 張，總收入 96000 元。"
              "\n（1）乙票賣幾張？每張幾元？（用 $x$ 表示）　（2）列出方程式，不用解。",
              "（1）230 張、$x - 50$ 元　（2）$200x + 230(x - 50) = 96000$", "200x + 230(x - 50) = 96000", 250,
              pairs=[("230", 200 + 30), ("200x + 230(x - 50)", 200 * X + (200 + 30) * (X - 50))]),
        _fill("圖書館原有 $x$ 人，後來有 $\\dfrac{2}{5}$ 的人離開，留下的人數比離開人數的一半多 8 人。"
              "\n（1）離開幾人？留下幾人？（用 $x$ 表示）　（2）列出方程式，用 $x = 20$ 代入檢查。",
              "（1）$\\dfrac{2}{5}x$ 人、$x - \\dfrac{2}{5}x$ 人　（2）$x - \\dfrac{2}{5}x = \\dfrac{1}{2} \\times \\dfrac{2}{5}x + 8$",
              "x - \\dfrac{2}{5}x = \\dfrac{1}{2} \\times (\\dfrac{2}{5}x) + 8", 20)]),
    # 2026-12 第 15 回打星號的 5 題：每題兩種形態、每種兩題（T8、T9），T10 是每種形態一題的綜合卷
    "T8": ("建議 40 分鐘。先寫「$x$ 是什麼」，再列方程式、求解，答案要有單位（寫不下寫背面）：", [
        _fill("阿古準備了一些盒子裝彈珠。每盒裝 6 顆，會有 4 顆裝不下；每盒裝 8 顆，會剩 2 個空盒。設盒子有 $x$ 個，盒子和彈珠各有多少？",
              "$6x + 4 = 8(x - 2)$，盒子 10 個、彈珠 64 顆", "6x + 4 = 8(x - 2)", 10, pairs=[("64", 6 * 10 + 4)]),
        _fill("倉庫有一些箱子裝水。每箱裝 4 瓶，會有 6 瓶裝不下；每箱裝 6 瓶，會剩 3 個空箱。設箱子有 $x$ 個，箱子和水各有多少？",
              "$4x + 6 = 6(x - 3)$，箱子 12 個、水 54 瓶", "4x + 6 = 6(x - 3)", 12, pairs=[("54", 4 * 12 + 6)]),
        _fill("把橘子裝進籃子。每籃裝 6 個，會有 6 個裝不下；每籃裝 9 個，會剩 3 個空籃。設橘子有 $x$ 個（注意：$x$ 是橘子），橘子和籃子各有多少？",
              "$\\dfrac{x - 6}{6} = \\dfrac{x}{9} + 3$，橘子 72 個、籃子 11 個", "\\dfrac{x - 6}{6} = \\dfrac{x}{9} + 3", 72,
              pairs=[("11", sp.Integer(72) / 9 + 3)]),
        _fill("同學到餐廳坐桌子。每桌坐 4 人，會有 2 人沒位子；每桌坐 6 人，會剩 4 張空桌。設同學有 $x$ 人（注意：$x$ 是人數），同學和桌子各有多少？",
              "$\\dfrac{x - 2}{4} = \\dfrac{x}{6} + 4$，同學 54 人、桌子 13 張", "\\dfrac{x - 2}{4} = \\dfrac{x}{6} + 4", 54,
              pairs=[("13", sp.Integer(54) / 6 + 4)]),
        _fill("小風騎車 45 公里。先用固定的時速騎 2 小時，再上坡半小時，時速比原來少 6 公里，最後恢復原來的時速騎半小時到終點。上坡的時速是多少公里？",
              "$2x + 0.5(x - 6) + 0.5x = 45$，$x = 16$，上坡時速 10 公里", "2x + 0.5(x - 6) + 0.5x = 45", 16, pairs=[("10", 16 - 6)]),
        _fill("小雨騎車 40 公里。先用固定的時速騎 1 小時，再下坡半小時，時速比原來多 8 公里，最後恢復原來的時速騎半小時到終點。下坡的時速是多少公里？",
              "$x + 0.5(x + 8) + 0.5x = 40$，$x = 18$，下坡時速 26 公里", "x + 0.5(x + 8) + 0.5x = 40", 18, pairs=[("26", 18 + 8)]),
        _fill("大華路跑 26 公里，共花 2.5 小時。前段每小時跑 12 公里，後段每小時跑 8 公里。前段跑了多少公里？（先設前段跑 $x$ 小時）",
              "$12x + 8(2.5 - x) = 26$，$x = 1.5$，前段 18 公里", "12x + 8(2.5 - x) = 26", Fr(3, 2), pairs=[("18", 12 * sp.Rational(3, 2))]),
        _fill("小明騎車 48 公里，共花 3 小時。前段每小時騎 18 公里，後段每小時騎 12 公里。後段騎了多少公里？（先設前段騎 $x$ 小時）",
              "$18x + 12(3 - x) = 48$，$x = 2$，後段 12 公里", "18x + 12(3 - x) = 48", 2, pairs=[("12", 12 * (3 - 2))]),
        _sq("右圖每一橫列、直行、對角線的三數和都是 18。（1）用 $x$ 表示 $a$、$b$、$c$。（2）求 $x$。", ["9", "4", "5", "", "$x$", "", "$a$", "$b$", "$c$"],
            "（1）$a = 13 - x$、$b = 14 - x$、$c = 9 - x$　（2）$x = 6$", "(13 - x) + (14 - x) + (9 - x) = 18", 6,
            [("13 - x", 18 - 5 - X), ("14 - x", 18 - 4 - X), ("9 - x", 18 - 9 - X)]),
        _sq("右圖每一橫列、直行、對角線的三數和都是 21。（1）用 $x$ 表示 $a$、$b$、$c$。（2）求 $x$。", ["4", "9", "8", "", "$x$", "", "$a$", "$b$", "$c$"],
            "（1）$a = 13 - x$、$b = 12 - x$、$c = 17 - x$　（2）$x = 7$", "(13 - x) + (12 - x) + (17 - x) = 21", 7,
            [("13 - x", 21 - 8 - X), ("12 - x", 21 - 9 - X), ("17 - x", 21 - 4 - X)])]),
    "T9": ("建議 40 分鐘。問「共有」就要把每一份加起來並化簡；用 $x$ 表示時，答案留著 $x$：", [
        _step2("大明站在樓梯的第 $x$ 階，上方的階數是下方的 3 倍，樓梯共有多少階？（提示：下方有 $x - 1$ 階，他站的那一階也要算）",
               "4x - 3", X + 3 * (X - 1), "階"),
        _step2("小華站在樓梯的第 $x$ 階，上方的階數比下方多 5 階，樓梯共有多少階？", "2x + 4", X + (X - 1) + 5, "階"),
        _step2("排隊買票，小美從前面數是第 $x$ 個，後面的人數是前面的 4 倍，隊伍共有多少人？", "5x - 4", X + 4 * (X - 1), "人"),
        _step2("書架上有一排書，字典從左邊數是第 $x$ 本，右邊的本數比左邊的 2 倍少 3 本，這排書共有多少本？", "3x - 5", X + 2 * (X - 1) - 3, "本"),
        _step2("三人各有一些貼紙。如果甲多買 4 張、乙少買 3 張、丙的張數變成 3 倍，三人就都是 $x$ 張。三人原本共有多少張？",
               "\\dfrac{7}{3}x - 1", (X - 4) + (X + 3) + X / 3, "張"),
        _step2("三人各有一些彈珠。如果甲送人 5 顆、乙多買 2 顆、丙送人一半，三人就都是 $x$ 顆。三人原本共有多少顆？",
               "4x + 3", (X + 5) + (X - 2) + 2 * X, "顆"),
        _fill("三人共有 49 元。如果甲多 3 元、乙少 2 元、丙的錢變成 2 倍，三人就都是 $x$ 元。求 $x$，再寫出三人原本各有多少元。",
              "$(x - 3) + (x + 2) + \\dfrac{x}{2} = 49$，$x = 20$；甲 17、乙 22、丙 10 元", "(x - 3) + (x + 2) + \\dfrac{x}{2} = 49", 20,
              pairs=[("17", 20 - 3), ("22", 20 + 2), ("10", 20 // 2)]),
        _fill("三人共有 63 張卡片。如果甲少 4 張、乙多 1 張、丙送人一半，三人就都是 $x$ 張。求 $x$，再寫出三人原本各有多少張。",
              "$(x + 4) + (x - 1) + 2x = 63$，$x = 15$；甲 19、乙 14、丙 30 張", "(x + 4) + (x - 1) + 2x = 63", 15,
              pairs=[("19", 15 + 4), ("14", 15 - 1), ("30", 2 * 15)]),
        _sq("右圖每一橫列、直行、對角線的三數和都相等，但沒有告訴你和是多少。求 $x$ 和這個和。", ["", "5", "", "3", "$x$", "$x + 4$", "", "9", ""],
            "$3 + x + (x + 4) = 5 + x + 9$，$x = 7$，和是 21", "3 + x + (x + 4) = 5 + x + 9", 7, [("21", 5 + 7 + 9)]),
        _sq("右圖每一橫列、直行、對角線的三數和都相等，但沒有告訴你和是多少。求 $x$ 和這個和。", ["", "6", "", "2", "$x$", "$2x - 2$", "", "14", ""],
            "$2 + x + (2x - 2) = 6 + x + 14$，$x = 10$，和是 30", "2 + x + (2x - 2) = 6 + x + 14", 10, [("30", 6 + 10 + 14)])]),
    "T10": ("建議 40 分鐘。十種題目混在一起。寫出過程，答案要回答題目問的（寫不下寫背面）：", [
        _step2("小傑站在樓梯的第 $x$ 階，上方的階數是下方的 5 倍，樓梯共有多少階？（用 $x$ 表示並化簡）", "6x - 5", X + 5 * (X - 1), "階"),
        _fill("老師把糖果裝盒。每盒裝 7 顆，會有 5 顆裝不下；每盒裝 9 顆，會剩 3 個空盒。盒子和糖果各有多少？",
              "$7x + 5 = 9(x - 3)$，盒子 16 個、糖果 117 顆", "7x + 5 = 9(x - 3)", 16, pairs=[("117", 7 * 16 + 5)]),
        _fill("三人共有 47 元。如果甲多 5 元、乙少 3 元、丙的錢變成 3 倍，三人的錢就一樣多。三人原本各有多少元？",
              "$(x - 5) + (x + 3) + \\dfrac{x}{3} = 47$，$x = 21$；甲 16、乙 24、丙 7 元", "(x - 5) + (x + 3) + \\dfrac{x}{3} = 47", 21,
              pairs=[("16", 21 - 5), ("24", 21 + 3), ("7", 21 // 3)]),
        _sq("右圖每一橫列、直行、對角線的三數和都是 24。（1）用 $x$ 表示 $a$、$b$、$c$。（2）求 $x$。", ["5", "10", "9", "", "$x$", "", "$a$", "$b$", "$c$"],
            "（1）$a = 15 - x$、$b = 14 - x$、$c = 19 - x$　（2）$x = 8$", "(15 - x) + (14 - x) + (19 - x) = 24", 8,
            [("15 - x", 24 - 9 - X), ("14 - x", 24 - 10 - X), ("19 - x", 24 - 5 - X)]),
        _fill("阿德騎車 36 公里。先用固定的時速騎 1.5 小時，再上坡半小時，時速比原來少 3 公里，最後恢復原來的時速騎半小時到終點。上坡的時速是多少公里？",
              "$1.5x + 0.5(x - 3) + 0.5x = 36$，$x = 15$，上坡時速 12 公里", "1.5x + 0.5(x - 3) + 0.5x = 36", 15, pairs=[("12", 15 - 3)]),
        _step2("三人各有一些郵票。如果甲多買 6 張、乙送人 2 張、丙的張數變成 4 倍，三人就都是 $x$ 張。三人原本共有多少張？（用 $x$ 表示並化簡）",
               "\\dfrac{9}{4}x - 4", (X - 6) + (X + 2) + X / 4, "張"),
        _fill("學生坐車去旅行。每車坐 5 人，會有 4 人沒位子；每車坐 8 人，會剩 4 輛空車。設學生有 $x$ 人，學生和車子各有多少？",
              "$\\dfrac{x - 4}{5} = \\dfrac{x}{8} + 4$，學生 64 人、車子 12 輛", "\\dfrac{x - 4}{5} = \\dfrac{x}{8} + 4", 64,
              pairs=[("12", sp.Integer(64) / 8 + 4)]),
        _step2("排隊進場，小玲從前面數是第 $x$ 個，後面的人數比前面的 3 倍多 2 人，隊伍共有多少人？（用 $x$ 表示並化簡）", "4x - 1", X + 3 * (X - 1) + 2, "人"),
        _fill("全程 24 公里，小安先跑步、後走路，共花 3 小時。跑步每小時 10 公里，走路每小時 4 公里。走路走了多少公里？",
              "$10x + 4(3 - x) = 24$，$x = 2$，走路 4 公里", "10x + 4(3 - x) = 24", 2, pairs=[("4", 4 * (3 - 2))]),
        _sq("右圖每一橫列、直行、對角線的三數和都相等，但沒有告訴你和是多少。求 $x$ 和這個和。", ["", "4", "", "2", "$x$", "$2x - 2$", "", "8", ""],
            "$2 + x + (2x - 2) = 4 + x + 8$，$x = 6$，和是 18", "2 + x + (2x - 2) = 4 + x + 8", 6, [("18", 4 + 6 + 8)])]),
}


def _day(code):
    def gen(rng, i):
        head, rows = _T[code]
        it = dict(rows[i % len(rows)](rng))
        q = it["q"]
        k = q.find("：")
        if 0 < k < 40 and (q[:k].startswith("解下列") or q[: k + 1] in (_ONE_ANS, _CMP)):
            q = q[k + 1:]                 # 換成這一天的共同指示語
        it.update(q=head + q, wide=code not in ("T4", "T6"))   # T4、T6 全是算式，照固定格式排兩欄
        return it
    gen.__name__ = code.lower()
    return gen


GEN = {
    "WM": wm,
    "W1": w1, "W2": w2, "W3": w3, "W4": w4, "W5": w5, "W6": w6, "W7": w7,
    "M1": m1, "M2": m2, "M3": m3, "M4": m4, "M5": m5, "M6": m6, "M7": m7,
    "L1": l1, "L2": l2, "L3": l3, "L4": l4, "L5": l5, "L6": l6, "L7": l7, "L8": l8, "L9": l9, "L10": l10,
    "S1": s1, "S2": s2, "S3": s3, "S4": s4, "S5": s5, "S6": s6, "S7": s7, "S8": s8, "S9": s9, "S10": s10,
    "S11": s11, "S12": s12, "S13": s13, "S14": s14,
    "R1": r1, "R2": r2, "R3": r3,
    "E8": e8, "E9": e9, "E10": e10,
    "E11": e11, "E12": e12, "E13": e13, "R4": r4,
    "R5": r5, "R6": r6, "R7": r7, "R8": r8, "R9": r9,
    "T1": _day("T1"), "T2": _day("T2"), "T3": _day("T3"), "T4": _day("T4"), "T5": _day("T5"), "T6": _day("T6"),
    "T7": _day("T7"), "T8": _day("T8"), "T9": _day("T9"), "T10": _day("T10"),
    "X1": _mix("X1"), "X2": _mix("X2"), "X3": _mix("X3"), "X4": _mix("X4"),
}


def load_types():
    """讀題型庫 YAML，組成 TYPES：代號 → sec、ref、name、n、errors、pre、gen。"""
    import os

    import yaml

    root = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "題型", UNIT_DIR)
    types = {}
    for code, gen in GEN.items():
        path = os.path.join(root, f"{code}.yaml")
        if not os.path.exists(path):
            raise SystemExit(f"題型庫缺少 {path}；先跑 uv run python tools/init_type_library.py")
        with open(path, encoding="utf-8") as f:
            y = yaml.safe_load(f)
        types[code] = dict(sec=y["小節"], ref=y["課本出處"], name=y["名稱"], n=y.get("每組題數", 10),
                           errors=y.get("常見錯因", []), pre=y.get("前置題型", []), gen=gen)
    return types


class _Lazy(dict):
    """第一次取用時才讀 YAML（init_type_library.py 建檔時還沒有 YAML）。"""

    def _load(self):
        if not dict.__len__(self):
            dict.update(self, load_types())

    def __getitem__(self, k):
        self._load()
        return dict.__getitem__(self, k)

    def __iter__(self):
        self._load()
        return dict.__iter__(self)

    def items(self):
        self._load()
        return dict.items(self)

    def __contains__(self, k):
        self._load()
        return dict.__contains__(self, k)


TYPES = _Lazy()

def verify(item) -> None:
    """用印出來的 LaTeX 重算一次，不符就丟例外。"""
    c = item["check"]
    if c[0] == "simp":
        assert sp.simplify(P(c[1]) - P(c[2])) == 0, item
        assert sp.simplify(P(c[2]) - sp.nsimplify(c[3], rational=True)) == 0, item
    elif c[0] == "expr":
        assert sp.simplify(P(c[1]) - sp.nsimplify(c[2], rational=True)) == 0, item
    elif c[0] == "multi":
        for tex, truth in c[1]:
            assert sp.simplify(P(tex) - sp.nsimplify(truth, rational=True)) == 0, item
    elif c[0] == "value":
        val = sp.Rational(c[4].numerator, c[4].denominator)
        assert P(c[1]).subs(S(c[2]), c[3]) == val, item
        assert P(item["ans"].strip("$")) == val, item
    elif c[0] == "points":
        for g, a in c[2]:
            assert P(c[1]).subs(X, g) == a, item
    elif c[0] == "tf":
        if c[1]:
            assert (sp.simplify(P(c[1][0]) - P(c[1][1])) == 0) == c[1][2], item
    elif c[0] == "eq":
        e = P(c[1])
        s = sp.Rational(Fr(c[3]).numerator, Fr(c[3]).denominator)
        assert sp.solve(sp.Eq(e.lhs, e.rhs), S(c[2])) == [s], (item, s)
    elif c[0] == "only":
        hit = []
        for tex in c[1]:
            e = P(tex)
            hit.append(sp.simplify((e.lhs - e.rhs).subs(X, c[3])) == 0)
        assert [k for k, h in enumerate(hit) if h == c[4]] == [c[2]], (item, hit)
    elif c[0] == "all":
        for sub in c[1]:
            verify({**item, "check": sub})
    else:
        raise ValueError(c[0])


# 練習卷（每種題型一張 B5、10 題）：名稱 → (輸出檔名, 題型清單)
SHEETS = {
    "第15回補救": ("20270102_數學_第15回打星號補救", ["T8", "T9", "T10"]),
    "第13回補救": ("補救_2026-12-28", ["T7"]),
    "第12回補救": ("補救_2026-12-27", ["T5", "T6"]),
    "三天複習": ("三天複習_2026-12-25至27", ["T1", "T2", "T3"]),
    "P146-147": ("3-1_代數式的化簡_P146-147", ["M1", "M2", "M3", "M4", "M5", "M6", "M7"]),
    "P155-156": ("3-2_列式_P155-156", [f"L{k}" for k in range(1, 11)]),
    "P49-51": ("3-1_代數式的化簡_P49-51", [f"S{k}" for k in range(1, 15)]),
    "P159": ("3-2_移項法則_P159", ["E8", "E9", "E10"]),
    "P160": ("3-2_含分數方程式_P160", ["E11", "E12", "E13"]),
    "混合": ("3-2_混合練習卷_一至四", ["X1", "X2", "X3", "X4"]),
    "P57-59": ("3-3_應用問題_習作P57-59", ["WM"]),   # 一頁 7 題、每種一題；用 --copies 10 出 10 頁
    "P57-59分卷": ("3-3_應用問題分卷_習作P57-59", ["W1", "W2", "W3", "W4", "W5", "W6", "W7"]),
}
