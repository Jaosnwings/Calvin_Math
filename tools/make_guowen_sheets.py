"""國文「小抄＋小考」練習紙：一天一張 B5，正面是今天要背的，背面馬上小考，解答放最後。

用法：
    python tools/make_guowen_sheets.py 國文/第三次段考/小抄小考/內容.yaml

輸出同資料夾的 <檔名>.pdf；YAML 寫「解答分開: true」時，解答另存 <檔名>_解答.pdf（PDF 由 Chromium 列印，需要 node 的 playwright）。
檢查：注音題、國字題的答案一定要出現在當天正面；每一面不能超出一頁。
"""
from __future__ import annotations

import html
import json
import subprocess
import sys
from pathlib import Path

import yaml

ORDER = ["注音", "國字", "解釋", "填空", "選擇"]
HEAD = {
    "注音": "寫出「」裡的注音",
    "國字": "寫出「」裡的國字",
    "解釋": "寫出意思",
    "填空": "填空",
    "選擇": "選擇（把代號寫在括號裡）",
}
NUM = "一二三四五"

CSS = """
@page { size: 176mm 250mm; margin: 0; }
* { box-sizing: border-box; }
body { margin: 0; font-family: "Noto Sans CJK TC", "Microsoft JhengHei", sans-serif; color: #111; }
.page { width: 176mm; height: 250mm; padding: 11mm 12mm 10mm; position: relative;
        page-break-after: always; overflow: hidden; display: flex; flex-direction: column; }
.hd { display: flex; justify-content: space-between; font-size: 9pt; color: #333;
      border-bottom: 0.6pt solid #333; padding-bottom: 1.5mm; }
.hd b { color: #000; }
.ttl { display: flex; justify-content: space-between; align-items: baseline; margin: 3mm 0 1mm; }
.ttl h1 { font-size: 14.5pt; margin: 0; }
.ttl span { font-size: 9.5pt; white-space: nowrap; }
.tip { font-size: 9.5pt; color: #333; margin: 0 0 2.5mm; }
.read { font-family: "Noto Serif CJK TC", "PMingLiU", serif; font-size: 13pt; line-height: 1.75;
        border-left: 2.2pt solid #555; padding: 0.5mm 0 0.5mm 3mm; margin: 0 0 3mm; }
table.w { width: 100%; border-collapse: collapse; }
table.w td { border-bottom: 0.4pt solid #bbb; padding: 1.25mm 1.5mm; vertical-align: middle; font-size: 10.5pt; }
table.w td.c { font-family: "Noto Serif CJK TC", "PMingLiU", serif; font-size: 15pt; white-space: nowrap; width: 1%; padding-right: 4mm; }
table.w td.z { white-space: nowrap; width: 1%; color: #b00020; font-size: 10.5pt; padding-right: 4mm; }
table.w th { text-align: left; white-space: nowrap; font-size: 8.5pt; color: #555; font-weight: normal; border-bottom: 0.8pt solid #333; padding: 0 1.5mm 1mm; }
h2 { font-size: 11pt; margin: 3.5mm 0 1mm; }
ul.p { margin: 0; padding-left: 5mm; font-size: 10.5pt; line-height: 1.6; }
.qsec { font-size: 11pt; font-weight: bold; margin: 3mm 0 0.5mm; }
.qs { flex: 1; display: flex; flex-direction: column; }
.grp { display: flex; flex-direction: column; }
.grp.grow { flex: 1; }
.row2 .q { white-space: nowrap; }
.row2 { display: grid; grid-template-columns: 1fr 1fr; column-gap: 6mm; }
.q { font-size: 11.5pt; line-height: 1.5; padding: 1.2mm 0; }
.q .k { font-family: "Noto Serif CJK TC", "PMingLiU", serif; font-size: 14pt; }
.q.exp { flex: 1; min-height: 9mm; max-height: 19mm; }
.q .o { display: block; padding-left: 9mm; font-size: 10.5pt; }
.ft { display: flex; justify-content: space-between; font-size: 8pt; color: #555; margin-top: auto; padding-top: 1.5mm; }
.ans h3 { font-size: 10pt; margin: 2.6mm 0 0.6mm; }
.ans h3 small { color: #666; font-weight: normal; }
.ans p { margin: 0; font-size: 9.2pt; line-height: 1.5; }
.ans p b { font-weight: bold; }
"""


def e(s) -> str:
    return html.escape(str(s))


def front_text(d: dict) -> str:
    parts = [d.get("read", "")]
    for w in d.get("words", []):
        parts += [str(x) for x in w]
    parts += d.get("points", [])
    return "".join(parts)


def check(days: list[dict]) -> None:
    bad = []
    for i, d in enumerate(days, 1):
        ft = front_text(d).replace(" ", "").replace("　", "")
        for q in d["quiz"]:
            if q["t"] not in ORDER:
                bad.append(f"第{i}天：題型不認得 {q['t']}")
            if q["t"] in ("注音", "國字"):
                for piece in str(q["a"]).replace("　", " ").split():
                    if piece not in ft:
                        bad.append(f"第{i}天：{q['q']} 的答案「{piece}」正面沒有")
            if q["t"] == "選擇" and (q["a"] not in "ABCD" or len(q["o"]) != 4):
                bad.append(f"第{i}天：選擇題格式錯 {q['q']}")
    if bad:
        sys.exit("檢查沒過：\n" + "\n".join(bad))


def label(i: int, d: dict) -> str:
    return d.get("label") or f"第 {i} 天"


def page_front(subject: str, i: int, d: dict, pno: int) -> str:
    rows = "".join(
        f"<tr><td class=c>{e(w[0])}</td><td class=z>{e(w[1])}</td><td>{e(w[2])}</td></tr>"
        for w in d.get("words", [])
    )
    read = f"<div class=read>{e(d['read'])}</div>" if d.get("read") else ""
    pts = "".join(f"<li>{e(p)}</li>" for p in d.get("points", []))
    pts = f"<h2>一定要記住</h2><ul class=p>{pts}</ul>" if pts else ""
    return f"""<section class=page>
<div class=hd><span>{e(subject)}｜{e(d['lesson'])}</span><b>{e(d['src'])}</b></div>
<div class=ttl><h1>{e(label(i, d))} 小抄：{e(d['topic'])}</h1><span>日期：＿＿＿＿＿</span></div>
<p class=tip>讀 5 分鐘：念出聲音，把意思蓋住自己講一遍。讀完翻到背面小考，考的時候不能翻回來看。</p>
{read}
<table class=w><tr><th>詞語</th><th>讀音</th><th>意思</th></tr>{rows}</table>
{pts}
<div class=ft><span>孩子複習｜國文小抄</span><span>{pno}</span></div>
</section>"""


def page_back(subject: str, i: int, d: dict, pno: int) -> str:
    qs = d["quiz"]
    full = "100（每題 10 分）" if len(qs) == 10 else len(qs)  # 十題的卷子每題 10 分
    out, n, sec = [], 0, 0
    for t in ORDER:
        grp = [q for q in qs if q["t"] == t]
        if not grp:
            continue
        out.append(f"<div class=qsec>{NUM[sec]}、{HEAD[t]}</div>")
        sec += 1
        items = []
        for q in grp:
            n += 1
            if t in ("注音", "國字"):
                items.append(f"<div class=q>({n}) <span class=k>{e(q['q'])}</span>（　　　　）</div>")
            elif t == "解釋":
                items.append(f"<div class='q exp'>({n}) <span class=k>{e(q['q'])}</span>：</div>")
            elif t == "填空":
                items.append(f"<div class=q>({n}) {e(q['q'])}</div>")
            else:
                opts = "　".join(f"({c}) {e(o)}" for c, o in zip("ABCD", q["o"]))
                items.append(f"<div class=q>({n}) （　　）{e(q['q'])}<span class=o>{opts}</span></div>")
        if t in ("注音", "國字"):
            out.append(f"<div class=row2>{''.join(items)}</div>")
        elif t == "解釋":
            out.append(f"<div class='grp grow' style='max-height:{19 * len(items)}mm'>{''.join(items)}</div>")
        else:
            out.append(f"<div class=grp>{''.join(items)}</div>")
    return f"""<section class=page>
<div class=hd><span>{e(subject)}｜{e(d['lesson'])}</span><b>{e(d['src'])}</b></div>
<div class=ttl><h1>{e(label(i, d))} 小考：{e(d['topic'])}</h1><span>姓名：＿＿＿＿　分數：＿＿ / {full}</span></div>
<p class=tip>不會的寫「？」，不要空著。寫完用紅筆對答案，寫錯的詞在旁邊抄 2 遍。</p>
<div class=qs>{''.join(out)}</div>
<div class=ft><span>孩子複習｜國文小考</span><span>{pno}</span></div>
</section>"""


def answers(subject: str, days: list[dict], title: str) -> str:
    blocks = []
    for i, d in enumerate(days, 1):
        n, parts = 0, []
        for t in ORDER:
            for q in [q for q in d["quiz"] if q["t"] == t]:
                n += 1
                a = q["a"]
                if t == "選擇":  # 解答印代號加答案文字，方便家長對
                    a = f"{a} {q['o']['ABCD'.index(a)]}"
                parts.append(f"<b>({n})</b> {e(a)}")
        blocks.append(
            f"<h3>{e(label(i, d))}　{e(d['lesson'])} <small>{e(d['topic'])}</small></h3><p>{'　'.join(parts)}</p>"
        )
    # 解答連續排，一頁放不下由瀏覽器自動分頁
    return f"""<section class='ans' style='padding:11mm 12mm 10mm; width:176mm'>
<div class=hd><span>{e(subject)}｜解答</span><b>{e(title)}</b></div>
{''.join(blocks)}
</section>"""


def main() -> None:
    src = Path(sys.argv[1])
    data = yaml.safe_load(src.read_text(encoding="utf-8"))
    days, subject = data["days"], data["科目"]
    check(days)
    pages, pno = [], 0
    for i, d in enumerate(days, 1):
        pno += 1
        pages.append(page_front(subject, i, d, pno))
        pno += 1
        pages.append(page_back(subject, i, d, pno))
    ans_title = data.get("解答標題") or f"小抄小考 第 1–{len(days)} 天"
    split = bool(data.get("解答分開"))  # true：解答另存一個 PDF，題目 PDF 可以整份交給孩子
    head = "<!doctype html><html lang='zh-Hant'><head><meta charset='utf-8'>"
    jobs = []
    if not split:
        pages.append(answers(subject, days, ans_title))
    stem = src.parent / data["檔名"]
    docs = [(stem, "".join(pages))]
    if split:
        docs.append((src.parent / (data["檔名"] + "_解答"), answers(subject, days, ans_title)))
    for st, body in docs:
        h = st.with_suffix(".html")
        h.write_text(f"{head}<title>{e(st.name)}</title><style>{CSS}</style></head><body>{body}</body></html>", encoding="utf-8")
        jobs.append((h, st.with_suffix(".pdf")))
    js = """
const { chromium } = require('playwright');
(async () => {
  const [h, p] = process.argv.slice(1);
  const b = await chromium.launch();
  const pg = await b.newPage();
  await pg.goto('file://' + h);
  await pg.evaluate(() => document.fonts.ready);
  const over = await pg.evaluate(() => [...document.querySelectorAll('.page')]
    .map((s, i) => [i + 1, s.scrollHeight - s.clientHeight]).filter(x => x[1] > 1));
  await pg.pdf({ path: p, width: '176mm', height: '250mm', printBackground: true });
  await b.close();
  console.log(JSON.stringify(over));
})();
"""
    for out_html, out_pdf in jobs:
        r = subprocess.run(
            ["node", "-e", js, str(out_html.resolve()), str(out_pdf.resolve())],
            capture_output=True, text=True,
        )
        if r.returncode:
            sys.exit(r.stderr)
        over = json.loads(r.stdout.strip().splitlines()[-1])
        out_html.unlink()
        if over:
            sys.exit(f"版面超出一頁（頁, 超出 px）：{over}")
        print(f"✓ {out_pdf}")

if __name__ == "__main__":
    main()
