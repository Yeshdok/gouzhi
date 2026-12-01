from datetime import datetime
import unittest
from unittest.mock import patch

from app.engine import board_live, intraday


class BoardScreenTest(unittest.TestCase):
    def stock(self, board, code="000001"):
        return dict(board=board, code=code, name="测试", is_st=False, subnew=False,
                    S_f1=80, A_auc=1000, market="SZ", P_pre=9.8, limit_up=12)

    def bars(self, boost=False):
        result = []
        for i in range(6):
            px = 10 + i / 100
            vol = 2000 if boost and i >= 4 else 1000
            result.append(dict(open=px, close=px, low=px, high=px, vol=vol, amount=px*vol))
        return result

    def test_distinct_rules(self):
        main, growth = self.stock("主板"), self.stock("创业板")
        self.assertIsNotNone(board_live.signal(main, self.bars(), "10:00"))
        self.assertIsNone(board_live.signal(growth, self.bars(), "10:00"))
        self.assertIsNotNone(board_live.signal(growth, self.bars(True), "10:00"))
        main["limit_up"] = self.bars()[-1]["close"]
        self.assertIsNone(board_live.signal(main, self.bars(), "10:00"))

    def test_independent_universes(self):
        rows = [self.stock("主板",f"{i:06d}") for i in range(25)]
        rows += [self.stock("创业板","300001"), self.stock("科创板","688001")]
        pools = board_live.universe(dict(_tradable=rows, official_S=False))
        self.assertEqual(len(pools["主板"]),20)
        self.assertEqual([x["code"] for x in pools["创业板"]],["300001"])

    def test_completed_candles(self):
        for instant, last in [("09:29",None),("09:30","09:30"),("09:34","09:30"),("09:35","09:35"),("09:59","09:55"),("10:04","10:00"),("12:45","11:30"),("14:32","14:30")]:
            now = datetime.fromisoformat("2026-12-01 "+instant)
            with patch.object(intraday,"market_now",return_value=now):
                times = board_live.due("2026-12-01")
                self.assertEqual(times[-1] if times else None,last)

    def test_opening_uses_auction_without_minute_source(self):
        stock = dict(self.stock("创业板", "300001"), P_open=10)
        bad = dict(stock, code="300002", P_open=None)
        flat = dict(stock, code="300003", P_open=stock["P_pre"])
        pools = {"创业板": [stock,bad,flat], "主板": []}
        with patch.object(board_live, "read", return_value={}), patch.object(board_live, "write") as write, patch.object(intraday, "collect") as pull:
            board_live.refresh("2026-12-01", pools, ["09:30"])
            pull.assert_not_called()
        report = write.call_args.args[1]["09:30"]["创业板"]
        self.assertEqual(report["covered"], 2)
        self.assertEqual(report["missing"], ["300002"])
        self.assertEqual([r["code"] for r in report["items"]], ["300001"])
        self.assertNotIn("vwap", report["items"][0])

    def test_opening_confirmation_on_each_completed_bar(self):
        for n in range(1, 6):
            bars = self.bars()[:n]
            for b in bars:
                b["open"] -= .01
                b["low"] = b["open"]
            bars[-1]["vol"] *= 2
            bars[-1]["amount"] *= 2
            for board in board_live.BOARDS:
                self.assertIsNotNone(board_live.signal(self.stock(board), bars, intraday.GRID[n-1]))
            bars[-1]["vol"] = 0
            self.assertIsNone(board_live.signal(self.stock("创业板"), bars, intraday.GRID[n-1]))

    def test_fallback_and_future_rows(self):
        day="2026-12-01"
        rows=[dict(b, stamp=day+" "+t) for b,t in zip(self.bars(True),intraday.GRID)]
        rows.append(dict(stamp=day+" 10:05",close=0))
        loaders=[("zzshare",lambda *_: rows[:3]),("备用",lambda *_: rows)]
        out,_=intraday.collect(self.stock("创业板"),day,["10:00"],loaders,board_live.signal)
        self.assertEqual(out["10:00"][1]["source"],"备用")
