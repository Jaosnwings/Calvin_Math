"""uv run python -m unittest reward/test_app.py（或 cd reward 後 python -m unittest）"""
import os, sys, tempfile, unittest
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
        """登記一張（預設已訂正），回傳存款增加幾分鐘。"""
        b = self.bal()
        self.do(app.save_score, dict(dict(kind=kind, subject=subject, points=points, title=title, date=day, corrected=True), **k))
        return self.bal() - b

    def bal(self):
        return self.do(app.state)["balance"]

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
        self.assertEqual((s["balance"], s["frozen"]), (30, 0))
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
        self.do(app.start)
        self.t += 61
        self.assertEqual(used(), 0)
        self.do(app.stop)
        self.assertEqual(used(), 2)
        self.do(app.review, self.do(app.state)["plays"][0]["id"], {"minutes": 7})
        self.assertEqual(used(), 7)

    def test_play_then_review(self):
        self.add()
        self.do(app.start)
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
        self.do(app.start)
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
        self.do(app.start)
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

    def test_forgot_to_press_start(self):
        self.add()
        self.do(app.add_play, {"minutes": 10})
        self.assertEqual(self.bal(), 15)
        with self.assertRaises(app.Bad):
            self.do(app.add_play, {"minutes": 16})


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
