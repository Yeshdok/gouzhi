import unittest
from unittest.mock import patch
from datetime import datetime
from app.engine import intraday as i


class IntradayTests(unittest.TestCase):
    day = "2026-12-01"
    stock = dict(code="600000", market="SH", name="样本", P_pre=9, limit_up=15)

    def rows(self):
        rows = []
        for n, t in enumerate(i.GRID):
            price = 10 + n / 100
            vol = 1000 + 100*n
            rows.append(dict(stamp=self.day+" "+t,open=price,close=price,high=price,
                             low=price,vol=vol,amount=vol*price))
        return rows

    def test_three_positive_signals_and_cutoff(self):
        for slot in i.SLOTS:
            rows = self.rows()
            def pick():
                return i.evaluate(self.stock,i.complete_bars(rows,self.day,slot),slot)
            expected = pick()
            self.assertIsNotNone(expected)
            for row in rows:
                if row["stamp"][11:] > slot:
                    row["amount"] = float("nan")
                    row["close"] = 0
            self.assertEqual(pick(), expected)

    def test_fallback_only_for_incomplete_slots(self):
        rows = self.rows()
        first = lambda *_: rows[:12]
        second = lambda *_: rows
        found, _ = i.collect(self.stock,self.day,i.SLOTS,[("zzshare",first),("备用",second)])
        self.assertEqual([found[s][0] for s in i.SLOTS],["zzshare","备用","备用"])

    def test_invalid_volume_and_wrong_date(self):
        rows = self.rows()
        rows[0]["amount"] *= 100
        with self.assertRaises(ValueError):
            i.complete_bars(rows,self.day,"10:30")
        with self.assertRaises(ValueError):
            i.complete_bars(rows,"2026-12-02","10:30")

    def test_wait_for_close(self):
        with patch.object(i,"market_now",return_value=datetime(2026,12,1,13,59)):
            self.assertEqual(i.due_slots(self.day),["10:30"])
