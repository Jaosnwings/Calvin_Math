"""uv run python -m unittest reward/test_app.py（或 cd reward 後 python -m unittest）"""
import contextlib, io, json, os, sys, tempfile, threading, types, unittest, urllib.error, urllib.request
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).parent))
import app


RULES = {"home_per_day": 2, "weights": {"zh": 5, "ma": 5, "en": 4, "sci": 1, "soc": 1, "geo": 1, "civ": 1},
         "rewards": {"turnin": 1, "fix": 2}, "tiers": [dict(kind="school", min_points=70, minutes=5),
         dict(kind="school", min_points=80, minutes=6), dict(kind="school", min_points=90, minutes=8),
         *[dict(kind=k, min_points=p, minutes=m) for k, p, m in (("home", 80, 20), ("home", 90, 30), ("home", 100, 60),
                                                                 ("word", 80, 30), ("word", 90, 45), ("word", 100, 90))]]}


class Bank(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        app.DATA = Path(self.d.name)
        app.init()
        self.t = 1_798_700_000
        p = patch.object(app, "now", lambda: self.t); p.start(); self.addCleanup(p.stop); self.addCleanup(self.d.cleanup)

    def do(self, f, *a):
        with app.tx() as c:
            return f(c, *a)

    def add(self, kind="school", subject="ma", points=70, title="第 13 回", day="2026-12-28", **k):
        """登記一張（預設已訂正），回傳帳面存款增加幾分鐘。"""
        b = self.bal()
        self.do(app.save_score, dict(dict(kind=kind, subject=subject, points=points, title=title, date=day, corrected=True), **k))
        return self.bal() - b

    def bal(self):
        """帳面存款：含孩子還沒收取的。畫面上可用的分鐘數是 state 的 balance。"""
        return self.do(app.balance)

    def shown(self):
        """(可用, 欠款, 等待收取)；順便檢查三個數字和帳面對得起來。"""
        s = self.do(app.state)
        self.assertEqual(s["balance"] - s["debt"] + s["coins"], self.bal())
        self.assertEqual(sum(x["uncollected"] for x in s["scores"]), s["coins"])
        return s["balance"], s["debt"], s["coins"]

    def start(self):
        """先收取新時間，再按開始。"""
        self.do(app.collect)
        self.do(app.start)

    def sid(self, title):
        return next(x["id"] for x in self.do(app.state)["scores"] if x["title"] == title)

    def test_tiers(self):
        for i, (kind, sub, pts, want) in enumerate([
                ("school", "ma", 70, 25), ("school", "ma", 79.5, 25), ("school", "zh", 80, 30), ("school", "ma", 90, 40),
                ("school", "en", 70, 20), ("school", "en", 100, 32), ("home", "ma", 79.5, 0), ("home", "ma", 80, 20), ("home", "ma", 89.5, 20), ("home", "ma", 90, 30), ("home", "ma", 99.5, 30), ("home", "en", 100, 60), ("home", "en", 90, 30),
                ("word", "ma", 79.5, 0), ("word", "ma", 80, 30), ("word", "ma", 89.5, 30), ("word", "ma", 90, 45), ("word", "ma", 99.5, 45), ("word", "ma", 100, 90), ("school", "sci", 75, 5), ("school", "geo", 95, 8), ("school", "civ", 50, 2),
                ("school", "ma", 69.5, 10), ("school", "en", 0, 8)]):
            self.assertEqual(self.add(kind, sub, pts, str(i)), want, (kind, sub, pts))

    def test_locked_until_corrected(self):
        self.assertEqual(self.add(points=85, corrected=False), 0)
        s = self.do(app.state)
        self.assertEqual((s["frozen"], s["scores"][0]["frozen"]), (30, 30))
        with self.assertRaises(app.Bad):
            self.do(app.start)
        self.do(app.corrected, s["scores"][0]["id"])
        s = self.do(app.state)
        self.assertEqual((s["balance"], s["coins"], s["frozen"]), (0, 30, 0))
        with self.assertRaises(app.Bad):
            self.do(app.corrected, s["scores"][0]["id"])
        self.assertEqual(self.add(points=100, title="滿分", corrected=False), 40)

    def test_failed_paper(self):
        self.assertEqual(self.add(points=55, turnin=True, corrected=False), 5)
        s = self.do(app.state)
        self.assertEqual(s["frozen"], 10)
        self.do(app.corrected, s["scores"][0]["id"])
        self.assertEqual(self.bal(), 15)
        with self.assertRaises(app.Bad):
            self.add("home", title="x", turnin=True)

    def test_edit_score_moves_reward(self):
        self.add(points=55)
        sid = self.do(app.state)["scores"][0]["id"]
        self.do(app.save_score, dict(kind="school", subject="ma", points=75, title="第 13 回", date="2026-12-28", corrected=True), sid)
        self.assertEqual(self.bal(), 25)      # 改成達標後，訂正獎勵收回，不會疊加

    def edit(self, **k):
        r = self.do(app.state)["scores"][0]
        self.do(app.save_score, dict(dict(kind=r["kind"], subject=r["subject"], points=r["points"], title=r["title"],
                date=r["exam_date"], corrected=True, turnin="turnin" in r["rewards"]), **k), r["id"])
        return self.bal()

    def test_move_subject_reweights_turnin(self):
        self.assertEqual(self.add(subject="sci", turnin=True), 6)
        self.assertEqual(self.edit(subject="ma"), 30)

    def test_move_subject_reweights_fix(self):
        self.assertEqual(self.add(points=50), 10)
        self.assertEqual(self.edit(subject="sci"), 2)

    def test_rename_keeps_rewards(self):
        self.assertEqual(self.add(points=50, turnin=True), 15)
        self.do(app.rules, {**RULES, "rewards": {"turnin": 3, "fix": 4}})
        self.assertEqual(self.edit(title="改名"), 15)

    def test_same_paper_once(self):
        self.add()
        with self.assertRaises(app.Bad):
            self.add(points=99)
        self.assertEqual(self.bal(), 25)
        for k in (dict(title="第13回"), dict(title="第\u3000１３ 回"), dict(day="2026-12-27"), dict(kind="home", points=90), dict(kind="word", points=90)):
            with self.assertRaisesRegex(app.Bad, "2026-12-28", msg=str(k)):
                self.add(**k)
        self.assertEqual(self.bal(), 25)
        self.assertEqual(self.add(subject="zh"), 25)          # 不同科可以同名
        sid = [x for x in self.do(app.state)["scores"] if x["subject"] == "ma"][0]["id"]
        self.do(app.save_score, dict(kind="school", subject="ma", points=70, title="第13回", date="2026-12-27", corrected=True), sid)
        self.assertEqual(self.bal(), 50)                      # 改自己不會被自己擋

    def test_pass_line_change_no_double(self):
        self.add(points=72, corrected=False)
        higher = [dict(t, min_points=75) if (t["kind"], t["min_points"]) == ("school", 70) else t for t in RULES["tiers"]]
        self.do(app.rules, {**RULES, "tiers": higher})
        s = self.do(app.state)
        self.assertEqual(s["frozen"], 25)
        self.do(app.corrected, s["scores"][0]["id"])
        self.assertEqual(self.bal(), 25)

    def test_move_home_date_recounts(self):
        self.do(app.rules, RULES)                             # 約定設成一天 2 張
        for t in "abc":
            self.add("home", points=90, title=t)
        sid = [x for x in self.do(app.state)["scores"] if x["title"] == "c"][0]["id"]
        edit = dict(kind="home", subject="ma", points=90, title="c", corrected=True)
        self.do(app.save_score, dict(edit, date="2026-12-28"), sid)
        self.assertEqual(self.bal(), 60)
        self.do(app.save_score, dict(edit, date="2026-12-27"), sid)
        self.assertEqual(self.bal(), 90)

    def test_used_total_skips_running(self):
        self.add()
        used = lambda: self.do(app.state)["used_total"]
        self.start()
        self.t += 61
        self.assertEqual(used(), 0)
        self.do(app.stop)
        self.assertEqual(used(), 2)
        self.do(app.review, self.do(app.state)["plays"][0]["id"], {"minutes": 7})
        self.assertEqual(used(), 7)

    def test_play_then_review(self):
        self.add()
        self.start()
        with self.assertRaises(app.Bad):
            self.do(app.start)
        self.t += 601
        self.do(app.stop)
        s = self.do(app.state)
        self.assertEqual((s["plays"][0]["used"], s["plays"][0]["state"], s["balance"]), (11, "wait", 14))
        pid = s["plays"][0]["id"]
        self.do(app.review, pid, {"minutes": 20})     # 家長改成 20 分鐘
        self.assertEqual(self.bal(), 5)
        with self.assertRaises(app.Bad):
            self.do(app.review, pid, {"minutes": 26})  # 不會扣成負的
        self.do(app.review, pid, {"minutes": 0})
        self.assertEqual(self.bal(), 25)

    def test_raise_other_play_while_running(self):
        self.add()                                    # 存 25
        self.start()
        self.t += 600
        self.do(app.stop)                             # 第一筆待審核 10 分
        first = self.do(app.state)["plays"][0]["id"]
        self.do(app.start)                            # 第二筆最多 15 分
        with self.assertRaises(app.Bad):
            self.do(app.review, first, {"minutes": 11})
        with self.assertRaises(app.Bad):
            self.do(app.add_play, {"minutes": 1})
        self.do(app.review, first, {"minutes": 10})
        self.t += 9999                                # 第二筆玩到自動結束
        s = self.do(app.state)
        self.assertEqual((s["balance"], s["debt"]), (0, 0))

    def test_auto_stop(self):
        self.add()
        self.start()
        self.t += 9999
        s = self.do(app.state)
        self.assertEqual((s["plays"][0]["state"], s["plays"][0]["used"], s["balance"]), ("wait", 25, 0))
        with self.assertRaises(app.Bad):
            self.do(app.start)

    def test_rule_change_keeps_old(self):
        self.add()
        self.do(app.rules, {**RULES, "weights": {**RULES["weights"], "ma": 6}})
        self.assertEqual(self.bal(), 25)
        self.assertEqual(self.add(title="x"), 30)
        bad = [dict(kind="school", min_points=70, minutes=5), dict(kind="school", min_points=90, minutes=4)]
        with self.assertRaises(app.Bad):
            self.do(app.rules, {**RULES, "tiers": bad + RULES["tiers"][3:]})
        self.assertEqual(self.add(title="y", points=95), 48)   # 改失敗時原本的分級還在


    def test_home_no_cap_by_default(self):
        self.assertEqual([self.add("home", points=90, title=t) for t in "abc"], [30, 30, 30])

    def test_home_daily_cap(self):
        self.do(app.rules, RULES)                             # 約定設成一天 2 張
        self.assertEqual([self.add("home", points=90, title=t) for t in "abc"], [30, 30, 0])
        self.assertEqual(self.add("home", points=90, title="d", day="2026-12-27"), 30)

    def test_word_math_only(self):
        with self.assertRaisesRegex(app.Bad, "只能登記數學"):
            self.add("word", subject="en", points=90)
        with self.assertRaises(app.Bad):
            self.add("word", turnin=True)
        self.assertEqual(self.add("word", points=80, corrected=False), 0)
        s = self.do(app.state)
        self.assertEqual(s["frozen"], 30)
        self.do(app.corrected, s["scores"][0]["id"])
        self.assertEqual(self.bal(), 30)

    def test_home_word_switch(self):
        self.assertEqual(self.add("home", points=90), 30)
        self.assertEqual(self.edit(kind="word"), 45)
        self.assertEqual(self.edit(kind="home"), 30)
        self.do(app.rules, {**RULES, "tiers": [dict(t, minutes=t["minutes"] + 1) for t in RULES["tiers"]]})
        self.assertEqual(self.edit(title="改名"), 30)          # 只改名稱沿用快照

    def test_daily_cap_counts_both_home_kinds(self):
        self.do(app.rules, RULES)                             # 約定設成一天 2 張
        self.assertEqual([self.add(k, points=90, title=t) for k, t in (("home", "a"), ("word", "b"), ("word", "c"), ("home", "d"))],
                         [30, 45, 0, 0])

    def test_minutes_cap(self):
        top = lambda m: [dict(t, minutes=m) if (t["kind"], t["min_points"]) == ("word", 100) else t for t in RULES["tiers"]]
        self.do(app.rules, {**RULES, "tiers": top(95)})
        with self.assertRaises(app.Bad):
            self.do(app.rules, {**RULES, "tiers": top(121)})

    def test_pdf_ok(self):
        ok = lambda: self.do(app.state)["pdf_ok"]
        same = {**RULES, "home_per_day": 0}
        self.assertTrue(ok())
        self.do(app.rules, same)                              # 不改、直接儲存
        self.assertTrue(ok())
        for change in (dict(home_per_day=2), dict(weights={**RULES["weights"], "ma": 6}), dict(rewards={"turnin": 3, "fix": 2}),
                       dict(tiers=RULES["tiers"][:-1])):
            self.do(app.rules, {**same, **change})
            self.assertFalse(ok(), change)
            self.do(app.rules, same)
            self.assertTrue(ok(), change)

    def old_db(self, *home):
        """退回舊版的樣子：沒有 word、練習卷分級是舊值、user_version 0。"""
        with app.tx() as c:
            c.execute("DELETE FROM tier WHERE kind IN ('home','word')")
            c.execute("DELETE FROM exam_kind WHERE code='word'")
            c.executemany("INSERT INTO tier VALUES ('home',?,?)", home)
            c.execute("PRAGMA user_version=0")
        app.init()

    def tiers(self, kind):
        return [(t["min_points"], t["minutes"]) for t in self.do(app.tiers, kind)][::-1]

    def test_upgrade_old_db(self):
        self.add()
        self.old_db((80, 10))
        for _ in range(2):                                    # 重跑不變
            self.assertEqual(self.tiers("home"), [(80, 20), (90, 30), (100, 60)])
            self.assertEqual(self.tiers("word"), [(80, 30), (90, 45), (100, 90)])
            self.assertEqual(self.bal(), 25)
            self.assertTrue(self.do(app.state)["pdf_ok"])
            app.init()
        self.old_db((80, 15))                                 # 家長改過的值保留
        self.assertEqual(self.tiers("home"), [(80, 15)])
        with app.tx() as c:                                   # 換過之後再設回舊值，不會又被改掉
            c.execute("UPDATE tier SET minutes=10 WHERE kind='home'")
        app.init()
        self.assertEqual(self.tiers("home"), [(80, 10)])

    def coins(self):
        return self.do(app.state)["coins"]

    def test_coins_once(self):
        self.add("home", points=80, corrected=False)
        self.assertEqual(self.coins(), 0)                       # 待訂正還不算
        sid = self.do(app.state)["scores"][0]["id"]
        self.do(app.corrected, sid)
        self.assertEqual((self.shown(), self.bal()), ((0, 0, 20), 20))
        self.assertEqual(self.do(app.collect), 20)
        self.assertEqual((self.shown(), self.bal()), ((20, 0, 0), 20))   # 收取不動帳面，只是變成可用
        self.assertEqual(self.do(app.collect), 0)
        self.assertEqual(self.edit(points=90), 30)              # 改高只補差額
        self.assertEqual(self.do(app.collect), 10)
        self.edit(points=80)
        self.assertEqual(self.coins(), 0)                       # 改低不重放
        self.edit(corrected=False)
        self.edit(points=90)
        self.assertEqual(self.coins(), 0)                       # 取消訂正再訂正不重放

    def test_coins_sum_matches_ledger(self):
        self.add(points=100, title="滿分")                      # 40
        self.add(points=55, turnin=True, title="交卷", corrected=False)      # 主動交 5
        self.add("home", points=50, title="沒分鐘")             # 0
        sid = [x for x in self.do(app.state)["scores"] if x["title"] == "交卷"][0]["id"]
        self.assertEqual(self.coins(), 45)
        self.do(app.corrected, sid)                             # 訂正獎勵 10
        with app.tx() as c:
            income = app.balance(c)                             # 還沒扣款，存款就是存入合計
        self.assertEqual((self.coins(), income), (55, 55))
        self.do(app.add_play, {"minutes": 30})
        self.do(app.rules, {**RULES, "weights": {**RULES["weights"], "ma": 6}})
        self.assertEqual(self.coins(), 55)                      # 扣款、改約定不算
        self.assertEqual(self.do(app.collect), 55)
        self.assertEqual(self.coins(), 0)

    def test_coins_delete_and_reused_id(self):
        drop = lambda c: c.execute("DELETE FROM score")
        self.add()
        self.do(drop)
        self.assertEqual(self.coins(), 0)                       # 沒收就刪掉
        self.add()
        self.assertEqual(self.do(app.collect), 25)
        first = self.do(app.state)["scores"][0]["id"]
        self.do(drop)
        self.add(title="另一張")
        self.assertEqual((self.do(app.state)["scores"][0]["id"], self.coins()), (first, 25))

    def test_coins_with_debt(self):
        self.add()
        self.do(app.add_play, {"minutes": 25})
        self.do(app.collect)
        self.edit(points=0)                                     # 改登記錯的，變成多用了
        self.add(subject="sci", title="下一張")
        s = self.do(app.state)
        self.assertEqual(self.shown(), (0, 15, 5))              # 欠款 ≥ 等待收取
        with self.assertRaisesRegex(app.Bad, "存款是 0"):       # 收了也玩不到，不叫他先收取
            self.do(app.start)
        self.assertEqual(self.do(app.collect), 5)
        self.assertEqual(self.shown(), (0, 10, 0))

    def test_coins_old_db(self):
        self.add()
        with app.tx() as c:
            c.execute("DROP TABLE coin")
        app.init()
        app.init()
        self.assertEqual((self.bal(), self.coins()), (25, 25))

    def test_start_uses_collected_only(self):
        self.add(points=90, title="先收的")                     # 40
        self.do(app.collect)
        self.add(subject="sci", points=90, title="後來的")      # 8
        self.assertEqual(self.shown(), (40, 0, 8))
        self.do(app.start)
        self.assertEqual(self.do(app.state)["plays"][0]["max_minutes"], 40)

    def test_must_collect_before_start(self):
        self.add()
        self.assertEqual(self.shown(), (0, 0, 25))
        with self.assertRaisesRegex(app.Bad, "先收取新時間"):
            self.do(app.start)
        self.assertEqual(self.do(app.state)["plays"], [])
        self.do(app.collect)
        self.do(app.start)
        self.assertEqual(self.do(app.state)["plays"][0]["max_minutes"], 25)

    def test_new_time_while_running(self):
        self.add()
        self.start()
        self.t += 300
        self.add(subject="sci", title="計時中")                 # 5
        s = self.do(app.state)
        self.assertEqual((s["coins"], s["debt"], s["plays"][0]["max_minutes"]), (5, 0, 25))
        self.do(app.stop)
        self.assertEqual(self.shown(), (20, 0, 5))

    def test_parent_can_deduct_uncollected(self):
        self.add(points=70, title="收過")                       # 25
        self.do(app.collect)
        self.do(app.add_play, {"minutes": 20})                  # 可用 5
        self.add("home", points=80, title="沒收")               # 等待收取 20 → 帳面 25
        self.assertEqual(self.shown(), (5, 0, 20))
        with self.assertRaisesRegex(app.Bad, "最多只能扣 25 分鐘"):
            self.do(app.add_play, {"minutes": 26})
        self.do(app.add_play, {"minutes": 12})
        self.assertEqual(self.shown(), (0, 7, 20))
        self.do(app.collect)
        self.assertEqual(self.shown(), (13, 0, 0))

    def test_uncollected_edit_and_delete(self):
        self.add()
        self.do(app.collect)
        self.add("home", points=80, title="b")
        self.do(lambda c: c.execute("DELETE FROM score WHERE title='b'"))
        self.assertEqual(self.shown(), (25, 0, 0))              # 沒收的刪掉，可用不動
        self.add("home", points=90, title="c")
        self.do(app.save_score, dict(kind="home", subject="ma", points=80, title="c", date="2026-12-28", corrected=True), self.sid("c"))
        self.assertEqual(self.shown(), (25, 0, 20))             # 沒收的改低，等待收取減少
        self.do(app.collect)
        edit = lambda points: self.do(app.save_score, dict(kind="home", subject="ma", points=points, title="c",
                                      date="2026-12-28", corrected=True), self.sid("c"))
        edit(0)
        self.assertEqual(self.shown(), (25, 0, 0))              # 收過的改低，可用減少
        edit(80)
        self.assertEqual(self.shown(), (45, 0, 0))              # 改回來直接加回，不必再收

    def test_forgot_to_press_start(self):
        self.add()
        self.do(app.add_play, {"minutes": 10})
        self.assertEqual(self.bal(), 15)
        with self.assertRaises(app.Bad):
            self.do(app.add_play, {"minutes": 16})


    def test_bonus(self):
        self.assertEqual(self.do(app.add_bonus, 5, " 爸爸特別加 "), 1)
        self.assertEqual((self.shown(), self.bal()), ((5, 0, 0), 5))   # 直接可用，不用收取
        b = self.do(app.state)["bonuses"][0]
        self.assertEqual((b["note"], b["minutes"], b["day"]), ("爸爸特別加", 5, app.day_of(self.t)))
        with self.assertRaisesRegex(app.Bad, "編號 1"):
            self.do(app.add_bonus, 5, "爸爸　特別加")                  # 重跑不會加兩次
        self.assertEqual(self.do(app.add_bonus, 5, "爸爸特別加", True), 2)
        for minutes, note in ((0, "x"), (-1, "x"), (601, "x"), (5, "  "), (5, "字" * 61)):
            with self.assertRaises(app.Bad, msg=(minutes, note)):
                self.do(app.add_bonus, minutes, note)
        for bid, minutes, note in ((9, 5, "爸爸特別加"), (2, 6, "爸爸特別加"), (2, 5, "媽媽特別加")):
            with self.assertRaises(app.Bad):
                self.do(app.delete_bonus, bid, minutes, note)
        self.do(app.delete_bonus, 2, 5, "爸爸特別加")
        self.assertEqual(self.bal(), 5)
        self.assertEqual(self.do(app.add_bonus, 7, "另一次"), 3)       # 刪掉的編號不重用
        self.do(app.start)
        self.assertEqual(self.do(app.state)["plays"][0]["max_minutes"], 12)

    def test_bonus_pays_debt_first(self):
        self.add()
        self.do(app.collect)
        self.do(app.add_play, {"minutes": 25})
        self.edit(points=0)                                     # 剩 10 分訂正獎勵，多用了 15
        self.assertEqual(self.shown(), (0, 15, 0))
        self.do(app.add_bonus, 30, "爸爸特別加")
        self.assertEqual(self.shown(), (15, 0, 0))


def jpg(n=0, size=100):
    """假照片：只有檔頭、檔尾是真的。"""
    return b"\xff\xd8\xff" + bytes([n]) * size + b"\xff\xd9"


def png():
    """假頭像：只有檔頭、檔尾是真的。"""
    return b"\x89PNG\r\n\x1a\n....IEND\xaeB`\x82"


class Cli(unittest.TestCase):
    """照片與改資料的主機指令。"""
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        app.DATA = Path(self.d.name)
        app.init()
        self.addCleanup(self.d.cleanup)

    def run_cli(self, *args, stdin=b""):
        out = io.StringIO()
        with patch.object(sys, "argv", ["app.py", *args]), contextlib.redirect_stdout(out), \
                patch.object(sys, "stdin", types.SimpleNamespace(buffer=io.BytesIO(stdin))):
            app.main()
        return out.getvalue()

    def refuse(self, why, *args, stdin=b""):
        before = self.snapshot()
        with self.assertRaises(SystemExit) as e:
            self.run_cli(*args, stdin=stdin)
        self.assertIn(why, str(e.exception.code))
        self.assertEqual(self.snapshot(), before)          # 拒絕就什麼都不寫

    def snapshot(self):
        with app.tx() as c:
            return [[tuple(r) for r in c.execute(f"SELECT * FROM {t} ORDER BY 1, 2")] for t in ("score", "score_reward", "photo")]

    def state(self):
        with app.tx() as c:
            return app.state(c)

    def add(self, title="第 13 回", points="80", kind="home", stdin=b"", *more):
        return self.run_cli("add", "--kind", kind, "--subject", "ma", "--points", points, "--title", title,
                            "--date", "2026-12-28", *(["--photo"] if stdin else []), *more, stdin=stdin)

    def test_photo_size(self):
        """網頁靠寬高先留位置；假照片讀不出來就不帶。"""
        real = (b"\xff\xd8\xff\xe0\x00\x04ab\xff\xc0\x00\x0b\x08" + (1086).to_bytes(2, "big")
                + (1600).to_bytes(2, "big") + b"\x01\x01\x11\x00\xff\xd9")
        png = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR" + (30).to_bytes(4, "big") + (40).to_bytes(4, "big")
        self.assertEqual((app.image_size(real), app.image_size(png), app.image_size(jpg(1))), ((1600, 1086), (30, 40), None))
        self.add(stdin=real)
        self.assertEqual(self.state()["scores"][0]["photos"], [{"id": 1, "stage": "graded", "w": 1600, "h": 1086}])

    def test_add_then_corrected(self):
        out = self.add(stdin=jpg(1))
        self.assertIn("編號 1", out)
        self.assertIn("收到照片 105 bytes", out)
        s = self.state()
        self.assertEqual((s["balance"], s["frozen"], s["scores"][0]["photos"]), (0, 20, [{"id": 1, "stage": "graded"}]))
        fix = ("corrected", "--id", "1", "--title", "第13回", "--photo")
        self.refuse("不帶 --photo", *fix, stdin=jpg(1))          # 傳成批改照不能入帳
        self.run_cli(*fix, stdin=jpg(2))
        s = self.state()
        self.assertEqual((s["coins"], [p["stage"] for p in s["scores"][0]["photos"]]), (20, ["graded", "fixed"]))
        self.refuse("已經確認過訂正", *fix, stdin=jpg(2))
        self.refuse("編號 1", "add", "--kind", "home", "--subject", "ma", "--points", "80", "--title", "第 13 回",
                    "--date", "2026-12-28", "--photo", stdin=jpg(1))
        self.refuse("編號 1「第 13 回」", "add", "--kind", "home", "--subject", "ma", "--points", "80", "--title", "另一個名稱",
                    "--date", "2026-12-28", "--photo", stdin=jpg(1))

    def test_corrected_with_existing_fixed_photo(self):
        self.add(stdin=jpg(1))
        self.run_cli("photo", "--id", "1", "--title", "第 13 回", "--stage", "fixed", stdin=jpg(2))
        out = self.run_cli("corrected", "--id", "1", "--title", "第 13 回", "--photo", stdin=jpg(2))
        self.assertNotIn("沒有訂正照", out)
        self.assertEqual((self.state()["coins"], len(self.state()["scores"][0]["photos"])), (20, 2))

    def test_warnings(self):
        out = self.add()
        self.assertIn("這筆沒有照片", out)
        self.assertNotIn("沒有訂正照", out)
        self.assertIn("沒有訂正照", self.run_cli("corrected", "--id", "1", "--title", "第 13 回"))
        self.assertIn("沒有訂正照", self.add("b", "80", "home", b"", "--corrected"))
        self.assertIn("沒有訂正照", self.run_cli("edit", "--id", "1", "--title", "第 13 回", "--corrected", "yes"))

    def test_photo_command(self):
        self.add(stdin=jpg(1))
        photo = ("photo", "--id", "1", "--title", "第 13 回", "--stage")
        self.assertIn("已附過", self.run_cli(*photo, "graded", stdin=jpg(1)))
        self.refuse("批改照", *photo, "fixed", stdin=jpg(1))
        self.refuse("名稱不符", "photo", "--id", "1", "--title", "別張", "--stage", "graded", stdin=jpg(2))
        for n in range(2, 9):
            self.run_cli(*photo, "graded", stdin=jpg(n))
        self.refuse("最多 8 張", *photo, "graded", stdin=jpg(9))
        self.assertIn("已附過", self.run_cli(*photo, "graded", stdin=jpg(8)))   # 先比對相同照片，再查張數
        for n in range(10, 18):
            self.run_cli(*photo, "fixed", stdin=jpg(n))                      # 訂正照另外算 8 張
        self.assertEqual(len(self.state()["scores"][0]["photos"]), 16)

    def test_bad_photos(self):
        add = ("add", "--kind", "home", "--subject", "ma", "--points", "80", "--title", "a", "--date", "2026-12-28", "--photo")
        self.refuse("-i", *add)
        self.refuse("超過 2 MB", *add, stdin=jpg(size=app.PHOTO_MAX))
        for bad in (b"<html></html>", b"<svg xmlns='http://www.w3.org/2000/svg'/>", b"%PDF-1.7", jpg()[:-2],
                    b"\x89PNG\r\n\x1a\n" + b"x" * 20, b"RIFF\x20\0\0\0WEBPshort"):
            self.refuse("只收完整的", *add, stdin=bad)
        self.assertEqual(app.image_type(b"\x89PNG\r\n\x1a\n....IEND\xaeB`\x82"), "image/png")
        self.assertEqual(app.image_type(b"RIFF\x08\0\0\0WEBPabcd"), "image/webp")

    def test_edit(self):
        self.add(points="100", kind="school", stdin=jpg(1))
        edit = ("edit", "--id", "1", "--title", "第 13 回")
        self.run_cli(*edit, "--points", "82")
        s = self.state()
        self.assertEqual((s["balance"], s["frozen"]), (0, 30))        # 滿分改成 82，要重新確認訂正
        self.run_cli(*edit, "--corrected", "yes")
        self.run_cli(*edit, "--new-title", "改名")
        s = self.state()
        self.assertEqual((s["coins"], s["scores"][0]["title"], s["scores"][0]["points"]), (30, "改名", 82))
        self.run_cli("edit", "--id", "1", "--title", "改名", "--turnin", "yes")
        self.refuse("--turnin no", "edit", "--id", "1", "--title", "改名", "--kind", "home")
        self.run_cli("edit", "--id", "1", "--title", "改名", "--kind", "home", "--turnin", "no")
        self.assertEqual(self.state()["coins"], 20)
        self.refuse("名稱不符", "edit", "--id", "1", "--title", "第 13 回", "--points", "90")

    def test_cli_report(self):
        self.assertIn("目前存款 0 分鐘，孩子還沒收 0 分鐘，另外有 20 分鐘等訂正", self.add())
        out = self.run_cli("corrected", "--id", "1", "--title", "第 13 回")
        self.assertIn("目前存款 0 分鐘，孩子還沒收 20 分鐘", out)
        with app.tx() as c:
            app.collect(c)
            app.add_play(c, {"minutes": 20})
        out = self.add("b", "80", "home", b"", "--corrected")
        self.assertIn("目前存款 0 分鐘，孩子還沒收 20 分鐘", out)
        with app.tx() as c:
            app.add_play(c, {"minutes": 7})
        self.assertIn("目前存款 0 分鐘（要先補 7 分鐘），孩子還沒收 20 分鐘", self.run_cli("list"))

    def test_delete_removes_photos(self):
        self.add(points="100", stdin=jpg(1))
        self.refuse("名稱不符", "delete", "--id", "1", "--title", "別張")
        self.run_cli("delete", "--id", "1", "--title", "第 13 回")
        self.assertEqual(self.snapshot(), [[], [], []])
        self.assertEqual(self.state()["balance"], 0)

    def test_bonus_cli(self):
        args = ("--minutes", "5", "--note", "爸爸特別加")
        out = self.run_cli("bonus", *args)
        self.assertIn("特別加時編號 1", out)
        self.assertIn("目前存款 5 分鐘", out)
        self.assertNotIn("正在計時", out)
        self.refuse("--again", "bonus", *args)
        with app.tx() as c:
            app.start(c)
        self.assertIn("正在計時", self.run_cli("bonus", *args, "--again"))
        self.refuse("不符", "bonus-delete", "--id", "1", "--minutes", "6", "--note", "爸爸特別加")
        self.assertIn("已刪除特別加時編號 2", self.run_cli("bonus-delete", "--id", "2", *args))
        self.assertEqual([b["id"] for b in self.state()["bonuses"]], [1])

    def test_face(self):
        face = app.DATA / "face.png"
        self.assertIsNone(self.state()["face"])
        self.run_cli("face", "--remove")                        # 沒有檔案也不出錯
        self.assertIn(f"{len(png())} bytes", self.run_cli("face", stdin=png()))
        self.assertEqual((face.read_bytes(), face.stat().st_mode & 0o777), (png(), 0o600))
        self.assertEqual(self.state()["face"], str(face.stat().st_mtime_ns))
        for bad in (b"", b"GIF89a", png()[:-4]):
            with self.assertRaises(SystemExit):
                self.run_cli("face", stdin=bad)
        self.assertEqual(face.read_bytes(), png())              # 壞檔拒絕，舊檔還在
        self.assertEqual(list(app.DATA.glob("*.tmp")), [])
        self.run_cli("face", "--remove")
        self.assertIsNone(self.state()["face"])

    def test_old_db_gets_bonus_table(self):
        self.add(points="100")
        with app.tx() as c:
            c.execute("DROP TABLE bonus")
        app.init()
        app.init()
        s = self.state()
        self.assertEqual((s["coins"], s["bonuses"]), (60, []))

    def test_old_db_gets_photo_table(self):
        self.add(points="100")
        with app.tx() as c:
            c.execute("DROP TABLE photo")
        app.init()
        app.init()
        s = self.state()
        self.assertEqual((s["coins"], s["scores"][0]["photos"]), (60, []))


class Http(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        app.DATA = Path(self.d.name)
        app.init()
        self.addCleanup(self.d.cleanup)
        with patch.dict(os.environ, PARENT_PIN="parent-test", CHILD_PIN="kid1"):
            auth = app.Auth()
        web = type("Quiet", (app.Web,), {"auth": auth, "log_message": lambda *a: None})
        srv = app.ThreadingHTTPServer(("127.0.0.1", 0), web)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close); self.addCleanup(srv.shutdown)
        self.base = f"http://127.0.0.1:{srv.server_port}"
        self.cookie = {r: "bank=" + auth.login(p) for r, p in (("parent", "parent-test"), ("child", "kid1"))}
        with app.tx() as c:
            sid = app.save_score(c, dict(kind="home", subject="ma", points=80, title="a", date="2026-12-28"))
            app.add_photo(c, sid, "graded", jpg(1))

    def req(self, method, path, role=None):
        headers = {"Content-Type": "application/json", **({"Cookie": self.cookie[role]} if role else {})}
        r = urllib.request.Request(self.base + path, method=method, headers=headers, data=b"{}" if method in ("POST", "PUT") else None)
        try:
            with urllib.request.urlopen(r) as res:
                return res.status, res.headers, res.read()
        except urllib.error.HTTPError as e:
            return e.code, e.headers, e.read()

    def test_photo(self):
        self.assertEqual(self.req("GET", "/api/photos/1")[0], 401)
        for role in ("parent", "child"):
            code, h, body = self.req("GET", "/api/photos/1", role)
            self.assertEqual((code, h["Content-Type"], body), (200, "image/jpeg", jpg(1)))
            self.assertEqual((h["Content-Security-Policy"], h["X-Content-Type-Options"], h["Cache-Control"]),
                             ("default-src 'none'; sandbox", "nosniff", "no-store"))
            self.assertEqual(self.req("GET", "/api/photos/2", role)[0], 404)
        self.assertEqual(json.loads(self.req("GET", "/api/state", "child")[2])["scores"][0]["photos"], [{"id": 1, "stage": "graded"}])

    def test_face(self):
        self.assertEqual(self.req("GET", "/api/face")[0], 401)
        self.assertEqual(self.req("GET", "/api/face", "child")[0], 404)
        app.save_face(png())
        self.assertEqual(self.req("GET", "/api/face")[0], 401)
        for role in ("parent", "child"):
            code, h, body = self.req("GET", "/api/face?v=1", role)
            self.assertEqual((code, h["Content-Type"], body), (200, "image/png", png()))
        self.assertEqual(self.req("POST", "/api/bonus", "parent")[0], 404)      # 網站沒有加時間的入口

    def test_coins(self):
        with app.tx() as c:
            app.corrected(c, 1)
        state = lambda: json.loads(self.req("GET", "/api/state", "child")[2])
        self.assertEqual(self.req("POST", "/api/coins")[0], 401)
        self.assertEqual(self.req("POST", "/api/coins", "parent")[0], 403)
        self.assertEqual((state()["coins"], state()["balance"]), (20, 0))
        code, _, body = self.req("POST", "/api/start", "child")
        self.assertEqual((code, json.loads(body)["error"], state()["plays"]), (409, "先收取新時間，才能開始", []))
        for want in (20, 0):                                   # 第二次按拿不到
            code, _, body = self.req("POST", "/api/coins", "child")
            d = json.loads(body)
            self.assertEqual((code, d["got"], d["coins"], d["balance"]), (200, want, 0, 20))
        self.assertEqual(self.req("POST", "/api/start", "child")[0], 200)
        self.assertNotIn("got", state())

    def test_no_score_routes(self):
        with app.tx() as c:
            before = app.state(c)["scores"]
        for method, path in (("POST", "/api/scores"), ("PUT", "/api/scores/1"), ("DELETE", "/api/scores/1"), ("PUT", "/api/corrected/1")):
            self.assertEqual(self.req(method, path)[0], 401, path)
            for role in ("parent", "child"):
                self.assertEqual(self.req(method, path, role)[0], 404, (method, path, role))
        with app.tx() as c:
            self.assertEqual(app.state(c)["scores"], before)


class Login(unittest.TestCase):
    def test_roles(self):
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ, PARENT_PIN="parent-test", CHILD_PIN="kid1"):
            app.DATA = Path(d)
            a = app.Auth()
            self.assertEqual(a.role("bank=" + a.login("kid1")), "child")
            self.assertEqual(a.role("bank=" + a.login("parent-test")), "parent")
            c = a.login("kid1").split(".")
            self.assertIsNone(a.role(f"bank=parent.{c[1]}.{c[2]}"))
            for _ in range(4):
                self.assertRaises(app.Bad, a.login, "no")
            a.login("kid1")                              # 孩子登入不歸零
            self.assertRaises(app.Bad, a.login, "no")    # 第 5 次
            with self.assertRaises(app.Bad) as e:
                a.login("parent-test")
            self.assertEqual(e.exception.code, 429)


if __name__ == "__main__":
    unittest.main()
