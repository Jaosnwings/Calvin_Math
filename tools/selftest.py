"""每個題型抽 N 題跑 verify()，列出失敗的題型與式子。用法：uv run python tools/selftest.py [N]"""
import importlib
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
unit = importlib.import_module("units.linear_eq")
N = int(sys.argv[1]) if len(sys.argv) > 1 else 40
bad = 0
for code, t in unit.TYPES.items():
    rng = random.Random("selftest-" + code)
    fails = []
    for i in range(N):
        try:
            it = t["gen"](rng, i)
            unit.verify(it)
        except Exception as e:  # noqa: BLE001
            fails.append((i, type(e).__name__, str(e)[:160], locals().get("it", {}).get("check")))
    print(f"{code:4s} {'OK' if not fails else 'FAIL ' + str(len(fails))}")
    for f in fails[:3]:
        print("     ", f)
    bad += len(fails)
sys.exit(1 if bad else 0)
