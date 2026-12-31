"""電動時間銀行：網站＋給 AI 用的登記指令。只用 Python 標準函式庫。

網站：python app.py serve
AI 登記考卷（只有主機上的人或 AI 能執行，網站上沒有新增、修改、刪除考卷的入口）：
  python app.py add --kind school --subject ma --points 82 --title "一上 翰林 第 13 回" --date 2026-12-30
  python app.py add --kind word --subject ma --points 90 --title "習作 應用問題 第 1 回" --date 2026-12-30 --corrected
  python app.py add --kind school --subject ma --points 55 --title "一上 翰林 第 12 回" --date 2026-12-30 --turnin
  python app.py corrected --id 3 --title "一上 翰林 第 13 回"    # 確認訂正完成，時間才入帳
  python app.py list
另有 photo（補照片）、edit（改）、delete（刪）。照片（--photo 或 photo）一律從標準輸入讀，見 README。
家長特別加時（不用收取，直接可以用）與首頁小人的頭像：
  python app.py bonus --minutes 5 --note "爸爸特別加"
  python app.py bonus-delete --id 1 --minutes 5 --note "爸爸特別加"
  python app.py face < 頭像.png        # 拿掉：python app.py face --remove
"""
import argparse, hashlib, hmac, json, os, secrets, sqlite3, sys, threading, time, unicodedata
from contextlib import contextmanager
from datetime import date, datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).parent
DATA = Path(os.environ.get("DATA_DIR", HERE / "data"))
WEB = HERE / "web" / "dist"          # React 打包後的檔案
TW = timezone(timedelta(hours=8))
LOGIN_DAYS = 90
PHOTO_MAX = 2 * 1024 * 1024          # 每張照片的上限
PHOTO_COUNT = 8                      # 每張考卷的批改照、訂正照各幾張


class Bad(Exception):
    def __init__(self, msg, code=400):
        super().__init__(msg)
        self.code = code


@contextmanager
def tx():
    """一個請求一個交易；BEGIN IMMEDIATE 讓同時按兩次也只會成功一次。"""
    c = sqlite3.connect(DATA / "bank.db", timeout=10, isolation_level=None)
    c.row_factory = sqlite3.Row
    try:
        c.execute("PRAGMA foreign_keys=ON")
        c.execute("BEGIN IMMEDIATE")
        yield c
        c.execute("COMMIT")
    except BaseException:
        if c.in_transaction:
            c.execute("ROLLBACK")
        raise
    finally:
        c.close()


def init():
    DATA.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(DATA / "bank.db")
    c.executescript((HERE / "schema.sql").read_text("utf-8"))
    c.close()


def agreement(c):
    """價目表上印得到的約定。"""
    return [[tuple(r) for r in c.execute(q)] for q in (
        "SELECT code, name, weight FROM subject ORDER BY code",
        "SELECT kind, min_points, minutes FROM tier ORDER BY kind, min_points",
        "SELECT code, name, minutes FROM reward ORDER BY code",
        "SELECT home_per_day FROM setting ORDER BY id")]


def default_agreement():
    c = sqlite3.connect(":memory:")
    c.executescript((HERE / "schema.sql").read_text("utf-8"))
    out = agreement(c)
    c.close()
    return out


DEFAULTS = default_agreement()


def pdf_ok(c):
    """約定和預設值一樣，事先印好的價目表 PDF 才算數。"""
    return agreement(c) == DEFAULTS


def now():
    return int(time.time())


def plain(t):
    """考卷名稱只拿來比對用的寫法（全形半形、空白不分），存的還是原名。"""
    return "".join(unicodedata.normalize("NFKC", t).split())


def used(p, t=None):
    """計時的分鐘數：不滿一分鐘算一分鐘，最多到按開始時的存款。"""
    end = p["ended_at"] or t or now()
    return min(p["max_minutes"], max(1, -(-(end - p["started_at"]) // 60)))


def close_expired(c):
    c.execute("UPDATE play SET ended_at = started_at + max_minutes*60 "
              "WHERE ended_at IS NULL AND started_at + max_minutes*60 <= ?", (now(),))


def balance(c, skip=None, hold=False):
    """帳面存款＝存入－已核准－待審核（含孩子還沒收的；待審核先用計時的分鐘數佔住）。
    hold：家長扣款算上限時，計時中那筆要用它最多能玩的分鐘數佔住。"""
    total = c.execute("SELECT COALESCE((SELECT SUM(minutes) FROM score WHERE corrected_at IS NOT NULL),0)"
                      " + COALESCE((SELECT SUM(minutes) FROM score_reward),0)"
                      " + COALESCE((SELECT SUM(minutes) FROM bonus),0)").fetchone()[0]
    for p in c.execute("SELECT * FROM play"):
        if p["id"] != skip:
            if p["approved_minutes"] is not None:
                total -= p["approved_minutes"]
            else:
                total -= p["max_minutes"] if hold and p["ended_at"] is None else used(p)
    return total


def tiers(c, kind):
    """分級，由高到低；最後一個就是達標線。"""
    return c.execute("SELECT * FROM tier WHERE kind=? ORDER BY min_points DESC", (kind,)).fetchall()


def frozen(c, r):
    """這張考卷訂正完可以拿到幾分鐘；已訂正就是 0。"""
    if r["corrected_at"]:
        return 0
    if r["minutes"] or r["kind"] != "school":
        return r["minutes"]
    return c.execute("SELECT r.minutes * s.weight FROM reward r, subject s WHERE r.code='fix' AND s.code=?",
                     (r["subject"],)).fetchone()[0]


# 每張考卷已入帳幾分鐘（和 balance() 的存入同一個算法）
EARNED = ("SELECT s.id, CASE WHEN s.corrected_at IS NULL THEN 0 ELSE s.minutes END"
          " + COALESCE((SELECT SUM(r.minutes) FROM score_reward r WHERE r.score_id=s.id),0) AS m FROM score s")


def uncollected(c):
    """每張考卷入帳了、孩子還沒按收取的分鐘數：{考卷編號: 分鐘}。"""
    return dict(c.execute(f"SELECT e.id, MAX(0, e.m - COALESCE(k.minutes,0)) FROM ({EARNED}) e "
                          "LEFT JOIN coin k ON k.score_id=e.id"))


def coins(c):
    """等待收取的分鐘數合計。"""
    return sum(uncollected(c).values())


def usable(c):
    """孩子可以玩的分鐘數＝帳面存款－等待收取；負的是欠款，收取時先補。
    家長扣款的上限仍用帳面（balance），故意不收也扣得到。"""
    return balance(c) - coins(c)


def collect(c):
    """收取新時間：同一個交易算出分鐘數並記下，兩台同時按只有一台拿得到。"""
    got = coins(c)
    c.execute(f"INSERT INTO coin(score_id,minutes) SELECT id, m FROM ({EARNED}) WHERE m>0 "
              "ON CONFLICT(score_id) DO UPDATE SET minutes=max(minutes,excluded.minutes)")
    return got


def image_type(b):
    """看檔頭和檔尾認格式；不是完整的 JPEG／PNG／WebP 回 None。"""
    if b.startswith(b"\xff\xd8\xff") and b.endswith(b"\xff\xd9"):
        return "image/jpeg"
    if b.startswith(b"\x89PNG\r\n\x1a\n") and b.endswith(b"IEND\xaeB`\x82"):
        return "image/png"
    if b[:4] == b"RIFF" and b[8:12] == b"WEBP" and int.from_bytes(b[4:8], "little") == len(b) - 8:
        return "image/webp"
    return None


def image_size(b):
    """照片的寬高（像素），網頁先照比例留位置；讀不出來回 None。"""
    n = lambda i, j, order="big": int.from_bytes(b[i:j], order)
    w = h = 0
    if b[:4] == b"\x89PNG":
        w, h = n(16, 20), n(20, 24)
    elif b[:2] == b"\xff\xd8":
        i = 2
        while i + 9 <= len(b) and b[i] == 0xff:
            if 0xc0 <= b[i + 1] <= 0xcf and b[i + 1] not in (0xc4, 0xc8, 0xcc):    # SOF 段記著寬高
                w, h = n(i + 7, i + 9), n(i + 5, i + 7)
                break
            i += 1 if b[i + 1] == 0xff else 2 + n(i + 2, i + 4)
    elif b[12:16] == b"VP8X":
        w, h = n(24, 27, "little") + 1, n(27, 30, "little") + 1
    elif b[12:16] == b"VP8 ":
        w, h = n(26, 28, "little") & 0x3fff, n(28, 30, "little") & 0x3fff
    elif b[12:16] == b"VP8L":
        v = n(21, 25, "little")
        w, h = (v & 0x3fff) + 1, (v >> 14 & 0x3fff) + 1
    return (w, h) if w and h else None


SIZES = {}      # 寬高只放記憶體：state 每 15 秒讀一次，不要每次都讀整張照片


def photos(c, sid):
    """一張考卷的照片清單；認得出寬高的多帶 w、h。"""
    out = []
    for p in c.execute("SELECT id, stage, added_at, length(image) AS n FROM photo WHERE score_id=? ORDER BY id", (sid,)).fetchall():
        key = (str(DATA), p["id"], p["added_at"], p["n"])
        if key not in SIZES:
            SIZES[key] = image_size(c.execute("SELECT image FROM photo WHERE id=?", (p["id"],)).fetchone()[0])
        out.append(dict(id=p["id"], stage=p["stage"], **dict(zip("wh", SIZES[key] or ()))))
    return out


def read_photo():
    """從標準輸入讀一張照片。要在開交易之前讀完，傳得慢才不會鎖住網站。"""
    b = sys.stdin.buffer.read(PHOTO_MAX + 1)
    if not b:
        raise Bad("沒有收到照片。用 docker exec 傳照片要加 -i")
    if len(b) > PHOTO_MAX:
        raise Bad("照片超過 2 MB，請先縮圖")
    if not image_type(b):
        raise Bad("只收完整的 JPEG、PNG、WebP（HEIC、PDF 等不收；傳到一半被截斷的也不收）")
    return b


def add_photo(c, sid, stage, img):
    """附一張照片；這張考卷同一階段已經有同一張就回 False。"""
    r = c.execute("SELECT p.score_id, p.stage, s.title FROM photo p JOIN score s ON s.id=p.score_id "
                  "WHERE length(p.image)=? AND p.image=?", (len(img), img)).fetchone()
    if r:
        if r["score_id"] != sid:
            raise Bad(f"相同的照片已經附在編號 {r['score_id']}「{r['title']}」", 409)
        if r["stage"] == stage:
            return False
        if r["stage"] == "graded":
            raise Bad("這張照片已經附成批改照，不能再當訂正照。如果同一張照片上已看得到訂正完成，"
                      "不帶 --photo 再跑一次 corrected", 409)
        raise Bad("這張照片已經附成訂正照，不能再當批改照", 409)
    if c.execute("SELECT COUNT(*) FROM photo WHERE score_id=? AND stage=?", (sid, stage)).fetchone()[0] >= PHOTO_COUNT:
        raise Bad(f"批改照、訂正照各最多 {PHOTO_COUNT} 張")
    c.execute("INSERT INTO photo(score_id,stage,added_at,image) VALUES (?,?,?,?)", (sid, stage, now(), img))
    return True


def day_of(t):
    """epoch 秒換成台灣時間的日期。"""
    return datetime.fromtimestamp(t, TW).strftime("%Y-%m-%d")


def add_bonus(c, minutes, note, again=False):
    """家長特別加時：不是考卷獎勵，不用收取。"""
    minutes = integer(minutes, 1, 600, "分鐘數")
    note = note.strip()
    if not note or len(note) > 60:
        raise Bad("要填原因，最多 60 字")
    t = now()
    if not again:       # 指令重跑不會加兩次
        for r in c.execute("SELECT * FROM bonus WHERE minutes=?", (minutes,)):
            if day_of(r["created_at"]) == day_of(t) and plain(r["note"]) == plain(note):
                raise Bad(f"今天已經加過一樣的了（編號 {r['id']}）。真的要再加一次，請加 --again", 409)
    return c.execute("INSERT INTO bonus(note,minutes,created_at) VALUES (?,?,?)", (note, minutes, t)).lastrowid


def delete_bonus(c, bid, minutes, note):
    r = c.execute("SELECT * FROM bonus WHERE id=?", (bid,)).fetchone()
    if not r:
        raise Bad("找不到這筆特別加時", 404)
    if (r["minutes"], plain(r["note"])) != (minutes, plain(note)):
        raise Bad(f"編號 {bid} 是「{r['note']}」{r['minutes']} 分鐘，和指定的不符")
    c.execute("DELETE FROM bonus WHERE id=?", (bid,))


def save_face(img):
    """頭像放資料夾、不進資料庫；先寫暫存檔再換上，網站不會讀到半張。img 是 None 就拿掉。"""
    face = DATA / "face.png"
    if img is None:
        face.unlink(missing_ok=True)
        return
    tmp = DATA / f"face.{os.getpid()}.tmp"
    try:
        with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as f:
            f.write(img)
        os.replace(tmp, face)
    finally:
        tmp.unlink(missing_ok=True)


def face_version():
    """頭像換了網頁才重抓；沒有頭像是 None。"""
    try:
        return str((DATA / "face.png").stat().st_mtime_ns)
    except FileNotFoundError:
        return None


def state(c):
    close_expired(c)
    day = lambda s: datetime.fromtimestamp(s, TW).strftime("%Y-%m-%d %H:%M")
    plays = [dict(p, used=used(p), day=day(p["started_at"]),
                  state="run" if not p["ended_at"] else "wait" if p["approved_minutes"] is None else "done")
             for p in c.execute("SELECT * FROM play ORDER BY id DESC")]
    mine, left = uncollected(c), usable(c)
    return {
        "now": now(), "today": datetime.now(TW).strftime("%Y-%m-%d"), "balance": max(0, left),
        "frozen": sum(frozen(c, r) for r in c.execute("SELECT * FROM score").fetchall()),
        "debt": max(0, -left),
        "coins": sum(mine.values()),
        "used_total": sum(p["used"] if p["state"] == "wait" else p["approved_minutes"] for p in plays if p["state"] != "run"),
        "pdf_ok": pdf_ok(c),
        "face": face_version(),
        "bonuses": [dict(r, day=day_of(r["created_at"])) for r in c.execute("SELECT * FROM bonus ORDER BY id DESC")],
        "setting": dict(c.execute("SELECT home_per_day FROM setting").fetchone()),
        "rewards": [dict(r) for r in c.execute("SELECT * FROM reward ORDER BY code DESC")],
        "subjects": [dict(r) for r in c.execute("SELECT * FROM subject ORDER BY rowid")],
        "kinds": [dict(r, pass_score=tiers(c, r["code"])[-1]["min_points"],
                       tiers=[{"min_points": t["min_points"], "minutes": t["minutes"]} for t in tiers(c, r["code"])])
                  for r in c.execute("SELECT * FROM exam_kind ORDER BY rowid").fetchall()],
        "scores": [dict(r, frozen=frozen(c, r), uncollected=mine[r["id"]], rewards={x["reward"]: x["minutes"] for x in c.execute(
            "SELECT * FROM score_reward WHERE score_id=?", (r["id"],))}, photos=photos(c, r["id"]))
            for r in c.execute("SELECT * FROM score ORDER BY exam_date DESC, id DESC").fetchall()],
        "plays": plays,
    }


def integer(v, lo, hi, what):
    if isinstance(v, bool) or not isinstance(v, int) or not lo <= v <= hi:
        raise Bad(f"{what}要是 {lo} 到 {hi} 的整數")
    return v


def save_score(c, d, sid=None):
    k = c.execute("SELECT * FROM exam_kind WHERE code=?", (str(d.get("kind")),)).fetchone()
    s = c.execute("SELECT * FROM subject WHERE code=?", (str(d.get("subject")),)).fetchone()
    if not k or not s:
        raise Bad("考卷種類或科目不對")
    if k["code"] == "word" and s["code"] != "ma":
        raise Bad("整張應用題的練習卷只能登記數學")
    pts = d.get("points")
    if isinstance(pts, bool) or not isinstance(pts, (int, float)) or not 0 <= pts <= 100:
        raise Bad("分數要在 0 到 100 之間")
    title = str(d.get("title") or "").strip()[:60]
    if not title:
        raise Bad("要填考卷名稱，才能避免同一張登記兩次")
    old = None
    if sid is not None:
        old = c.execute("SELECT * FROM score WHERE id=?", (sid,)).fetchone()
        if not old:
            raise Bad("找不到這筆考卷", 404)
    for r in c.execute("SELECT id, title, exam_date FROM score WHERE subject=? AND id IS NOT ?", (s["code"], sid)):
        if plain(r["title"]) == plain(title):
            raise Bad(f"這張考卷已經登記過了（{r['exam_date']} 的「{r['title']}」，編號 {r['id']}）。"
                      "如果是另一張，請把名稱寫清楚，例如加上學期、出處、回次", 409)
    try:
        day = date.fromisoformat(str(d.get("date")))
    except ValueError:
        raise Bad("日期格式要是 YYYY-MM-DD")
    if day > datetime.now(TW).date():
        raise Bad("考試日期不能是未來")
    school = k["code"] == "school"
    if d.get("turnin") and not school:
        raise Bad("主動交考卷的獎勵只給學校考卷")
    done = bool(d.get("corrected")) or pts == 100
    st = c.execute("SELECT * FROM setting").fetchone()
    mins = next((t["minutes"] for t in tiers(c, k["code"]) if pts >= t["min_points"]), 0) * (s["weight"] if k["weighted"] else 1)
    if mins and not school and st["home_per_day"]:
        n = c.execute("SELECT COUNT(*) FROM score WHERE kind<>'school' AND exam_date=? AND minutes>0 AND id IS NOT ?",
                      (day.isoformat(), sid)).fetchone()[0]
        if n >= st["home_per_day"]:
            mins = 0          # 當天的練習卷已存滿：照樣登記，存 0 分鐘
    # 種類、科目、分數沒改就沿用登記當下的分鐘數；練習卷換了日期要重算當天張數
    if old and (old["kind"], old["subject"], old["points"]) == (k["code"], s["code"], pts) \
            and (school or old["exam_date"] == day.isoformat()):
        mins = old["minutes"]
    want = {"turnin"} if d.get("turnin") else set()
    if done and school and not mins:      # 這張沒存到分鐘數，訂正完才有訂正獎勵
        want.add("fix")
    row = (k["code"], s["code"], title, day.isoformat(), pts)
    try:
        if sid is None:
            sid = c.execute("INSERT INTO score(kind,subject,title,exam_date,points,minutes,created_at,corrected_at) "
                            "VALUES (?,?,?,?,?,?,?,?)", (*row, mins, now(), now() if done else None)).lastrowid
        else:
            c.execute("UPDATE score SET kind=?,subject=?,title=?,exam_date=?,points=?,minutes=?,corrected_at=? WHERE id=?",
                      (*row, mins, (old["corrected_at"] or now()) if done else None, sid))
    except sqlite3.IntegrityError:
        raise Bad("這張考卷已經登記過了", 409)
    if old and old["subject"] != s["code"]:      # 換科目：權重不同，小獎勵照新科目重給
        c.execute("DELETE FROM score_reward WHERE score_id=?", (sid,))
    have = {r["reward"] for r in c.execute("SELECT * FROM score_reward WHERE score_id=?", (sid,))}
    for code in {"turnin", "fix"} - want:
        c.execute("DELETE FROM score_reward WHERE score_id=? AND reward=?", (sid, code))
    for code in want:
        if code not in have:
            c.execute("INSERT INTO score_reward SELECT ?, code, minutes*? FROM reward WHERE code=?",
                      (sid, s["weight"], code))
    return sid


def corrected(c, sid):
    """確認訂正完成：凍結的時間入帳，或給沒達標的訂正獎勵。"""
    r = c.execute("SELECT * FROM score WHERE id=?", (sid,)).fetchone()
    if not r:
        raise Bad("找不到這筆考卷", 404)
    if r["corrected_at"]:
        raise Bad("這張考卷已經確認過訂正了", 409)
    turnin = c.execute("SELECT 1 FROM score_reward WHERE score_id=? AND reward='turnin'", (sid,)).fetchone()
    save_score(c, dict(r, date=r["exam_date"], turnin=bool(turnin), corrected=True), sid)


def named(c, sid, title):
    """用編號改資料的指令都要名稱相符：刪掉的編號可能被新考卷沿用。"""
    r = c.execute("SELECT * FROM score WHERE id=?", (sid,)).fetchone()
    if not r:
        raise Bad("找不到這筆考卷", 404)
    if plain(r["title"]) != plain(title.strip()[:60]):
        raise Bad(f"編號 {sid} 是「{r['title']}」，和指定的名稱不符")
    return r


def edit(c, sid, title, new):
    """改一張考卷；new 裡是 None 的欄位沿用舊值。"""
    r = named(c, sid, title)
    pick = lambda k, old: old if new[k] is None else new[k]
    points = pick("points", r["points"])
    turnin = bool(c.execute("SELECT 1 FROM score_reward WHERE score_id=? AND reward='turnin'", (sid,)).fetchone())
    if new["turnin"] is not None:
        turnin = new["turnin"] == "yes"
    kind = pick("kind", r["kind"])
    if turnin and kind != "school":
        raise Bad("主動交考卷的獎勵只給學校考卷；改成練習卷請加 --turnin no")
    if new["corrected"] is not None:
        done = new["corrected"] == "yes"
    else:       # 原本滿分自動入帳的，改成不到 100 分就要重新確認訂正
        done = bool(r["corrected_at"]) and not (r["points"] == 100 and points != 100)
    save_score(c, dict(kind=kind, subject=pick("subject", r["subject"]), points=points, turnin=turnin, corrected=done,
                       title=pick("new_title", r["title"]), date=pick("date", r["exam_date"])), sid)


def start(c):
    close_expired(c)
    if c.execute("SELECT 1 FROM play WHERE ended_at IS NULL").fetchone():
        raise Bad("已經在計時了", 409)
    b = usable(c)
    if b <= 0:      # 帳面還有剩，表示收取之後就能玩
        raise Bad("先收取新時間，才能開始" if balance(c) > 0 else "存款是 0，先存時間才能開始", 409)
    c.execute("INSERT INTO play(started_at,max_minutes) VALUES (?,?)", (now(), b))


def stop(c):
    close_expired(c)
    c.execute("UPDATE play SET ended_at=? WHERE ended_at IS NULL", (now(),))


def review(c, pid, d):
    p = c.execute("SELECT * FROM play WHERE id=?", (pid,)).fetchone()
    if not p:
        raise Bad("找不到這筆紀錄", 404)
    if not p["ended_at"]:
        raise Bad("還在計時，結束後才能審核", 409)
    top = max(0, balance(c, skip=pid, hold=True))
    m = integer(d.get("minutes"), 0, 1440, "分鐘數")
    if m > top:
        raise Bad(f"最多只能扣 {top} 分鐘，存款不會變成負的")
    c.execute("UPDATE play SET approved_minutes=?, reviewed_at=? WHERE id=?", (m, now(), pid))


def add_play(c, d):
    """忘了按開始：家長補登一筆，直接扣款。"""
    top = max(0, balance(c, hold=True))
    m = integer(d.get("minutes"), 1, 1440, "分鐘數")
    if m > top:
        raise Bad(f"最多只能扣 {top} 分鐘，存款不會變成負的")
    t = now()
    c.execute("INSERT INTO play VALUES (NULL,?,?,?,?,?)", (t - m * 60, m, t, m, t))


def rules(c, d):
    for table, col, key, lo, hi, what in (("subject", "weight", "weights", 0, 50, "權重"),
                                          ("reward", "minutes", "rewards", 0, 60, "小獎勵分鐘數")):
        vals = d.get(key)
        codes = {r[0] for r in c.execute(f"SELECT code FROM {table}")}
        if not isinstance(vals, dict) or set(vals) != codes:
            raise Bad("約定的欄位不完整")
        for code, v in vals.items():
            c.execute(f"UPDATE {table} SET {col}=? WHERE code=?", (integer(v, lo, hi, what), code))
    rows = d.get("tiers")
    if not isinstance(rows, list) or not all(isinstance(t, dict) for t in rows) or len(rows) > 18:
        raise Bad("約定的欄位不完整")
    c.execute("DELETE FROM tier")
    for kind, in c.execute("SELECT code FROM exam_kind ORDER BY rowid").fetchall():
        mine = sorted((integer(t.get("min_points"), 1, 100, "分數"), integer(t.get("minutes"), 1, 120, "分鐘數"))
                      for t in rows if t.get("kind") == kind)
        if not mine or any(a[0] == b[0] or a[1] >= b[1] for a, b in zip(mine, mine[1:])):
            raise Bad("每種考卷至少要有一級，而且分數越高，分鐘數要越多")
        c.executemany("INSERT INTO tier VALUES (?,?,?)", [(kind, *t) for t in mine])
    c.execute("UPDATE setting SET home_per_day=?", (integer(d.get("home_per_day"), 0, 20, "每天練習卷張數"),))


# ---- 網站 ----
class Auth:
    def __init__(self):
        self.pins = {"parent": os.environ.get("PARENT_PIN", ""), "child": os.environ.get("CHILD_PIN", "")}
        if len(self.pins["parent"]) < 6 or len(self.pins["child"]) < 4 or self.pins["parent"] == self.pins["child"]:
            sys.exit("請在 .env 設定 PARENT_PIN（至少 6 碼）和 CHILD_PIN（至少 4 碼），兩個不能一樣")
        f = DATA / "secret"
        if not f.exists():
            f.touch(0o600)
            f.write_text(secrets.token_hex(32))
        # 密碼也算進金鑰：改了密碼，舊的登入就全部失效
        self.key = hashlib.sha256((f.read_text() + json.dumps(self.pins)).encode()).digest()
        self.fails, self.until, self.lock = 0, 0, threading.Lock()

    def sign(self, body):
        return hmac.new(self.key, body.encode(), hashlib.sha256).hexdigest()

    def login(self, pin):
        with self.lock:
            if time.time() < self.until:
                raise Bad("密碼錯太多次，請一分鐘後再試", 429)
            for role, p in self.pins.items():
                if hmac.compare_digest(p.encode(), pin.encode()):
                    if role == "parent":      # 孩子登入成功不歸零，不然可以一直猜家長密碼
                        self.fails = 0
                    body = f"{role}.{now() + LOGIN_DAYS * 86400}"
                    return f"{body}.{self.sign(body)}"
            self.fails += 1
            if self.fails >= 5:
                self.fails, self.until = 0, time.time() + 60
            raise Bad("密碼不對", 401)

    def role(self, cookie):
        for part in (cookie or "").split(";"):
            k, _, v = part.strip().partition("=")
            bits = v.split(".")
            if k == "bank" and len(bits) == 3 and hmac.compare_digest(self.sign(f"{bits[0]}.{bits[1]}").encode(), bits[2].encode()):
                if int(bits[1]) > now():
                    return bits[0]
        return None


class Web(BaseHTTPRequestHandler):
    auth = None
    timeout = 20

    def send(self, code, body, ctype="application/json", cookie=None):
        raw = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        image = ctype.startswith("image/")
        self.send_header("Content-Type", ctype if image or ctype == "application/pdf" else ctype + "; charset=utf-8")
        if image:
            self.send_header("Content-Security-Policy", "default-src 'none'; sandbox")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        if cookie is not None:
            tls = "; Secure" if self.headers.get("X-Forwarded-Proto") == "https" else ""
            age = LOGIN_DAYS * 86400 if cookie else 0
            self.send_header("Set-Cookie", f"bank={cookie}; Path=/; HttpOnly; SameSite=Strict; Max-Age={age}{tls}")
        self.end_headers()
        self.wfile.write(raw)

    def handle_any(self):
        try:
            self.route()
        except Bad as e:
            self.send(e.code, {"error": str(e)})
        except Exception:
            self.log_error("%s", __import__("traceback").format_exc())
            self.send(500, {"error": "伺服器出錯了，請再試一次"})

    do_GET = do_POST = do_PUT = do_DELETE = handle_any

    def route(self):
        m, path = self.command, self.path.split("?")[0]
        if m == "GET" and path == "/":
            return self.send(200, (WEB / "index.html").read_bytes(), "text/html")
        if m == "GET" and path.startswith("/assets/"):
            f = WEB / "assets" / Path(path).name   # 只取檔名，不能跳出資料夾
            kind = {".js": "text/javascript", ".css": "text/css"}.get(f.suffix)
            if kind and f.is_file():
                return self.send(200, f.read_bytes(), kind)
            raise Bad("沒有這個檔案", 404)
        if m == "GET" and path == "/healthz":
            return self.send(200, {"ok": True})
        d = {}
        if m in ("POST", "PUT"):
            if not self.headers.get("Content-Type", "").startswith("application/json"):
                raise Bad("格式不對", 415)
            try:
                n = int(self.headers.get("Content-Length") or 0)
                if not 0 <= n <= 10000:
                    raise ValueError
                d = json.loads(self.rfile.read(n) or b"{}")
                if not isinstance(d, dict):
                    raise ValueError
                json.dumps(d, ensure_ascii=False).encode()   # 不成對的代理字元存不進資料庫
            except ValueError:
                raise Bad("格式不對")
        if (m, path) == ("POST", "/api/login"):
            return self.send(200, {"ok": True}, cookie=self.auth.login(str(d.get("pin") or "")))
        if (m, path) == ("POST", "/api/logout"):
            return self.send(200, {"ok": True}, cookie="")
        role = self.auth.role(self.headers.get("Cookie"))
        if not role:
            raise Bad("請先登入", 401)
        if (m, path) == ("GET", "/price-list.pdf"):
            with tx() as c:
                if not pdf_ok(c):
                    raise Bad("約定改過了，請按列印，另存成 PDF", 409)
            return self.send(200, (WEB / "price-list.pdf").read_bytes(), "application/pdf")
        if (m, path) == ("GET", "/api/face"):
            try:
                img = (DATA / "face.png").read_bytes()
            except FileNotFoundError:
                raise Bad("還沒有頭像", 404)
            return self.send(200, img, image_type(img))
        seg = path.strip("/").split("/")
        rid = int(seg[2]) if len(seg) == 3 and seg[2].isascii() and seg[2].isdigit() and len(seg[2]) < 12 else None
        if m == "GET" and seg[:2] == ["api", "photos"] and len(seg) == 3 and rid is not None:
            with tx() as c:
                r = c.execute("SELECT image FROM photo WHERE id=?", (rid,)).fetchone()
            if not r:                       # 離開交易才傳，手機網路慢也不會鎖住資料庫
                raise Bad("沒有這張照片", 404)
            return self.send(200, r["image"], image_type(r["image"]))
        what = (m, "/".join(seg[:2]), rid is not None)
        if len(seg) != (3 if rid is not None else 2):
            raise Bad("沒有這個網址", 404)
        anyone = {("GET", "api/state", False): lambda c: None,
                  ("POST", "api/start", False): start, ("POST", "api/stop", False): stop}
        parent = {("POST", "api/plays", False): lambda c: add_play(c, d),
                  ("PUT", "api/plays", True): lambda c: review(c, rid, d),
                  ("PUT", "api/rules", False): lambda c: rules(c, d)}
        child = {("POST", "api/coins", False): collect}
        if what in parent and role != "parent":
            raise Bad("這個動作只有家長可以做", 403)
        if what in child and role != "child":
            raise Bad("新時間要用孩子的密碼登入才能收取", 403)
        f = anyone.get(what) or parent.get(what) or child.get(what)
        if not f:
            raise Bad("沒有這個網址", 404)
        with tx() as c:
            got = f(c)
            out = dict(state(c), role=role)
            if what in child:
                out["got"] = got
        self.send(200, out)


def main():
    a = argparse.ArgumentParser()
    sub = a.add_subparsers(dest="cmd", required=True)
    sub.add_parser("serve")
    sub.add_parser("list")
    n = sub.add_parser("add")
    n.add_argument("--kind", required=True, choices=["school", "home", "word"],
                   help="school 學校考卷／home 家裡練習卷／word 家裡練習卷（整張應用題，只限數學）")
    n.add_argument("--subject", required=True, choices=["zh", "ma", "en", "sci", "soc", "geo", "civ"])
    n.add_argument("--points", required=True, type=float)
    n.add_argument("--title", required=True)
    n.add_argument("--date", required=True)
    n.add_argument("--turnin", action="store_true", help="孩子主動交出並整理好（限學校考卷）")
    n.add_argument("--corrected", action="store_true", help="已確認訂正完成；滿分不用加")
    n.add_argument("--photo", action="store_true", help="從標準輸入讀一張批改照")
    by_id = {name: sub.add_parser(name) for name in ("corrected", "photo", "edit", "delete")}
    for n in by_id.values():
        n.add_argument("--id", required=True, type=int, help="考卷編號，用 list 查")
        n.add_argument("--title", required=True, help="考卷名稱，要和編號相符")
    by_id["corrected"].add_argument("--photo", action="store_true", help="從標準輸入讀一張訂正照")
    by_id["photo"].add_argument("--stage", required=True, choices=["graded", "fixed"], help="graded 批改照／fixed 訂正照")
    n = by_id["edit"]
    n.add_argument("--new-title")
    n.add_argument("--kind", choices=["school", "home", "word"])
    n.add_argument("--subject", choices=["zh", "ma", "en", "sci", "soc", "geo", "civ"])
    n.add_argument("--points", type=float)
    n.add_argument("--date")
    n.add_argument("--turnin", choices=["yes", "no"])
    n.add_argument("--corrected", choices=["yes", "no"])
    n = sub.add_parser("bonus", help="家長特別加時，不用收取")
    n.add_argument("--again", action="store_true", help="今天加過一樣的，確定要再加一次")
    bonus_delete = sub.add_parser("bonus-delete", help="刪掉登記錯的特別加時")
    bonus_delete.add_argument("--id", required=True, type=int, help="特別加時的編號，用 list 查")
    for n in (n, bonus_delete):
        n.add_argument("--minutes", required=True, type=int)
        n.add_argument("--note", required=True, help="原因，例：爸爸特別加")
    n = sub.add_parser("face", help="從標準輸入讀一張圖當首頁小人的頭像")
    n.add_argument("--remove", action="store_true", help="拿掉頭像")
    o = a.parse_args()
    init()
    if o.cmd == "serve":
        Web.auth = Auth()
        ThreadingHTTPServer(("0.0.0.0", int(os.environ.get("PORT", 8000))), Web).serve_forever()
    out = []          # 交易寫進資料庫後才印，免得印了「編號」卻沒存成
    say = out.append
    try:
        if o.cmd == "face":           # 只動檔案，不開交易
            img = None if o.remove else read_photo()
            save_face(img)
            print("頭像拿掉了" if img is None else f"頭像換好了，收到 {len(img)} bytes")
            return
        img = read_photo() if o.cmd == "photo" or getattr(o, "photo", False) else None
        with tx() as c:
            sid = getattr(o, "id", None)
            if o.cmd == "add":
                same = c.execute("SELECT id, title FROM score WHERE subject=? AND exam_date=?",
                                 (o.subject, o.date)).fetchall()
                sid = save_score(c, vars(o))
                if img:
                    add_photo(c, sid, "graded", img)
                say(f"編號 {sid}")
                for r in same:
                    say(f"注意：同一天同一科已有「{r['title']}」（編號 {r['id']}），請確認不是同一張")
                if not img:
                    say("注意：這筆沒有照片")
            if o.cmd == "corrected":
                named(c, sid, o.title)
                if img:
                    add_photo(c, sid, "fixed", img)
                corrected(c, sid)
            if o.cmd == "photo":
                named(c, sid, o.title)
                if not add_photo(c, sid, o.stage, img):
                    say("這張照片已附過，沒有重複存")
            if o.cmd == "edit":
                edit(c, sid, o.title, vars(o))
            if o.cmd == "delete":
                named(c, sid, o.title)
                c.execute("DELETE FROM score WHERE id=?", (sid,))
                say(f"已刪除編號 {sid}，照片一起刪掉了")
            if o.cmd == "bonus":
                say(f"特別加時編號 {add_bonus(c, o.minutes, o.note, o.again)}")
                close_expired(c)
                if c.execute("SELECT 1 FROM play WHERE ended_at IS NULL").fetchone():
                    say("注意：正在計時，這次不會延長，結束後才能用")
            if o.cmd == "bonus-delete":
                delete_bonus(c, o.id, o.minutes, o.note)
                say(f"已刪除特別加時編號 {o.id}")
            if img:
                say(f"收到照片 {len(img)} bytes")
            asked = o.cmd == "corrected" or o.cmd == "add" and o.corrected or o.cmd == "edit" and o.corrected == "yes"
            if asked and not img and not c.execute("SELECT 1 FROM photo WHERE score_id=? AND stage='fixed'", (sid,)).fetchone():
                say("注意：沒有訂正照")
            s = state(c)
            owe = f"（要先補 {s['debt']} 分鐘）" if s["debt"] else ""
            say(f"目前存款 {s['balance']} 分鐘{owe}，孩子還沒收 {s['coins']} 分鐘，另外有 {s['frozen']} 分鐘等訂正")
            if o.cmd == "list":
                say(json.dumps(state(c), ensure_ascii=False, indent=1))
    except Bad as e:
        sys.exit(f"沒有完成：{e}")
    print("\n".join(out))


if __name__ == "__main__":
    main()
