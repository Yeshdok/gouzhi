# -*- coding: utf-8 -*-
"""钉死 2026-12-01 黄金样本：可买池、前 20、关键数字、不输出官方 S。"""
from __future__ import annotations

import csv
import hashlib
import unittest
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from app.engine.io import SideInputs
from app.engine.pipeline import compute_day
from app.engine.score import score_records
from app.engine.util import after_open_status

GOLDEN_DIR = Path(__file__).resolve().parents[1] / "data" / "golden-v1"
GOLDEN_CSV = GOLDEN_DIR / "2026-12-01-选股明细.csv"
MARKET_CLEAN = Path(__file__).resolve().parents[1] / "market-data" / "2026-12-01" / "clean"
TOP20 = [
    "600410", "600641", "300047", "002642", "002281",
    "002086", "603324", "002708", "603186", "000034",
    "688535", "688331", "600381", "603067", "600280",
    "000062", "688489", "603061", "002897", "605018",
]
SH = ZoneInfo("Asia/Shanghai")


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _close(a, b, abs_tol=1e-6, rel_tol=1e-9) -> bool:
    if a in (None, "") and b in (None, ""):
        return True
    fa, fb = float(a), float(b)
    return abs(fa - fb) <= max(abs_tol, abs(fb) * rel_tol)


class GoldenSampleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.golden_hashes = {
            p: _sha(p) for p in GOLDEN_DIR.iterdir() if p.is_file()
        }
        cls.market_hashes = {
            p: _sha(p) for p in MARKET_CLEAN.iterdir() if p.is_file()
        }
        cls.result = compute_day("2026-12-01", persist=True)
        with GOLDEN_CSV.open(encoding="utf-8") as _f:
            cls.gold = list(csv.DictReader(_f))
        cls.gold_tr = [r for r in cls.gold if r["tradable"] == "True"]

    def test_does_not_rewrite_golden_or_market_data(self):
        for p, h in self.golden_hashes.items():
            self.assertEqual(_sha(p), h, f"写坏了黄金样本 {p}")
        for p, h in self.market_hashes.items():
            self.assertEqual(_sha(p), h, f"写坏了行情文件 {p}")
        # 复算结果只落在本单 data 目录
        out = Path(__file__).resolve().parents[1] / "data" / "2026-12-01"
        self.assertTrue((out / "result.json").exists())
        self.assertTrue((out / "2026-12-01-选股明细.csv").exists())

    def test_universe_and_official_S(self):
        r = self.result
        self.assertEqual(r["n_all"], 5580)
        self.assertEqual(r["n_tradable"], 3511)
        self.assertFalse(r["official_S"])
        self.assertEqual(r["missing_factors"], ["F2", "F3", "F4", "F5"])
        self.assertTrue(r["factors"]["F1"]["enabled"])
        for fid in ("F2", "F3", "F4", "F5"):
            self.assertFalse(r["factors"][fid]["enabled"])
            self.assertIsNotNone(r["factors"][fid]["reason"])
        self.assertIn("不输出官方综合分 S", r["official_S_reason"])
        self.assertEqual(r["filters"]["subnew"], "not_applied_missing_list_date")
        self.assertFalse(r["subnew"]["applied"])
        # 过滤计数与已交名单一致
        f = r["filters"]
        self.assertEqual(f["bj"], 357)
        self.assertEqual(f["ST"], 196)
        self.assertEqual(f["halt"], 34)
        self.assertEqual(f["no_open"], 34)
        self.assertEqual(f["limit_up"], 15)
        self.assertEqual(f["limit_down"], 4)
        self.assertEqual(f["continuous_volume"], 1138)
        self.assertEqual(f["low_amount"], 391)

    def test_top20_codes_and_first_name(self):
        got = [x["code"] for x in self.result["_tradable"][:20]]
        self.assertEqual(got, TOP20)
        first = self.result["_tradable"][0]
        self.assertEqual(first["code"], "600410")
        self.assertEqual(first["name"], "华胜天成")
        self.assertEqual(first["board"], "主板")
        self.assertTrue(_close(first["A_auc"], 578623200.0, abs_tol=0.5))
        self.assertIsNone(first.get("S"))
        self.assertIsNone(first.get("S_f2"))
        self.assertIsNone(first.get("S_f3"))
        self.assertIsNone(first.get("S_f4"))
        self.assertIsNone(first.get("S_f5"))
        self.assertFalse(first.get("S_f2") == 0 or first.get("S_f3") == 0)

    def test_top20_fields_match_golden_csv_and_list(self):
        for a, b in zip(self.result["_tradable"][:20], self.gold_tr[:20]):
            self.assertEqual(a["code"], b["code"])
            self.assertEqual(a["name"], b["name"])
            self.assertEqual(a["board"], b["board"])
            self.assertTrue(_close(a["P_pre"], b["P_pre"], abs_tol=1e-9), (a["code"], a["P_pre"], b["P_pre"]))
            self.assertTrue(_close(a["P_open"], b["P_open"], abs_tol=1e-9), (a["code"], a["P_open"], b["P_open"]))
            # CSV 对 r_auc / r_norm 保留 6 位小数
            self.assertTrue(_close(a["r_auc"], b["r_auc"], abs_tol=6e-7), (a["code"], a["r_auc"], b["r_auc"]))
            self.assertTrue(_close(a["r_norm"], b["r_norm"], abs_tol=6e-7), (a["code"], a["r_norm"], b["r_norm"]))
            self.assertTrue(_close(a["S_f1"], b["S_f1"], abs_tol=6e-5), (a["code"], a["S_f1"], b["S_f1"]))
            self.assertTrue(_close(a["A_auc"], b["A_auc"], abs_tol=0.5), (a["code"], a["A_auc"], b["A_auc"]))

    def test_all_tradable_order_matches_golden(self):
        self.assertEqual(len(self.result["_tradable"]), len(self.gold_tr))
        for i, (a, b) in enumerate(zip(self.result["_tradable"], self.gold_tr), 1):
            self.assertEqual(a["code"], b["code"], f"第 {i} 名代码不一致")
            self.assertTrue(_close(a["S_f1"], b["S_f1"], abs_tol=6e-5))
            self.assertTrue(_close(a["A_auc"], b["A_auc"], abs_tol=0.5))

    def test_indices_and_breadth_not_invented(self):
        idx = {d["key"]: d for d in self.result["indices"]}
        self.assertEqual(idx["sh000001"]["open_text"], "3644.20")
        self.assertEqual(idx["sh000001"]["pct_text"], "-0.82%")
        self.assertEqual(idx["sz399001"]["open_text"], "11034.14")
        self.assertEqual(idx["sz399001"]["pct_text"], "-1.07%")
        self.assertEqual(idx["sz399006"]["open_text"], "2494.69")
        self.assertEqual(idx["sz399006"]["pct_text"], "-1.87%")
        self.assertEqual(idx["sh000688"]["open_text"], "1390.12")
        self.assertEqual(idx["sh000688"]["pct_text"], "-2.24%")
        b = self.result["breadth"]
        self.assertEqual(b["adv"], 983)
        self.assertEqual(b["dec"], 4056)
        self.assertEqual(b["flat"], 507)

    def test_after_open_flag(self):
        before = after_open_status("2026-12-01", now=datetime(2026, 12, 1, 9, 29, 59, tzinfo=SH))
        self.assertFalse(before["after_open"])
        self.assertEqual(before["timing_flag"], "before_open")
        at = after_open_status("2026-12-01", now=datetime(2026, 12, 1, 9, 30, 0, tzinfo=SH))
        self.assertTrue(at["after_open"])
        self.assertEqual(at["timing_note"], "不能当作盘前清单")
        # 当前（2026-12-01 下午）对该交易日必为盘后
        now_flag = after_open_status("2026-12-01")
        self.assertTrue(now_flag["after_open"])
        self.assertIn("不能当作盘前清单", self.result["status_text"])

    def test_filtered_reasons_present(self):
        recs = self.result["_records"]
        # 开盘涨停不在可买池，能在已过滤里找到
        ups = [r for r in recs if r["open_limit_up"]]
        self.assertEqual(len(ups), 15)
        self.assertTrue(all(not r["tradable"] for r in ups))
        cont = [r for r in recs if "可能含连续竞价" in (r.get("filter_reason") or "")]
        self.assertEqual(len(cont), 1138)
        self.assertTrue(all(not r["tradable"] for r in cont))
        st = [r for r in recs if r["is_st"]]
        self.assertTrue(all(not r["tradable"] for r in st))


class OfficialSPathTests(unittest.TestCase):
    """构造最小样本验证完整 v1：四因子以上时输出官方 S；缺两项则不输出。"""

    def _base_row(self, code, pre, open_, amount, volume, board="主板"):
        return {
            "code": code,
            "name": f"测{code}",
            "market": "SH" if code.startswith("6") else "SZ",
            "board": board,
            "is_st": False,
            "preclose": pre,
            "auction_price": open_,
            "auction_amount_yuan": amount,
            "auction_volume_shares": volume,
            "volume_quality": "auction_window",
            "status": "ok",
        }

    def _side_for(self, rows, with_f2=True, with_f3=True, with_f4=True, f3_skip=()):
        side = SideInputs()
        for r in rows:
            c = r["code"]
            if with_f2:
                side.daily_amount_ma20[c] = 1_000_000.0
            if with_f3 and c not in f3_skip:
                side.auction_volume_ma20[c] = 100_000.0
            if with_f4:
                side.unmatched[c] = (50_000.0, 10_000.0)
        return side

    def test_four_factors_emit_official_S(self):
        rows = []
        for i in range(30):
            code = f"{600000 + i:06d}"
            # 不同开盘涨幅与成交额
            pre, px = 10.0, 10.0 + (i % 8) * 0.1
            rows.append(self._base_row(code, pre, px, 2_000_000 + i * 10_000, 200_000 + i * 1000))
        side = self._side_for(rows)
        # 让 A_rel / VR / I 有区分
        for i, r in enumerate(rows):
            c = r["code"]
            side.daily_amount_ma20[c] = 1_000_000.0 + i * 1000
            side.auction_volume_ma20[c] = 80_000.0 + i * 100
            side.unmatched[c] = (10_000.0 + i * 100, 8_000.0)
        result = score_records(rows, "2026-12-02", side=side, summary={})
        self.assertTrue(result["official_S"], result["official_S_reason"])
        self.assertIn("F1", result["factors"] and [k for k, v in result["factors"].items() if v["enabled"]])
        first = result["_tradable"][0]
        self.assertIsNotNone(first["S"])
        # 排序：S 降序
        scores = [r["S"] for r in result["_tradable"]]
        self.assertEqual(scores, sorted(scores, reverse=True))

    def test_missing_two_factors_no_official_S(self):
        rows = [self._base_row(f"{600000 + i:06d}", 10, 10.2, 3_000_000, 200_000) for i in range(30)]
        side = self._side_for(rows, with_f2=False, with_f3=False, with_f4=False)
        result = score_records(rows, "2026-12-02", side=side, summary={})
        self.assertFalse(result["official_S"])
        self.assertTrue(all(r.get("S") is None for r in result["_tradable"]))
        self.assertTrue(all(r.get("S_f2") is None for r in result["_tradable"]))

    def test_f3_missing_rate_over_20_disables_f3(self):
        rows = [self._base_row(f"{600000 + i:06d}", 10, 10.1 + i * 0.01, 3_000_000 + i, 200_000) for i in range(30)]
        # 跳过成交额较高的 10 只，避免被最低 10% 成交额过滤后缺失率回落到 20% 以下
        skip = {r["code"] for r in rows[-10:]}
        side = self._side_for(rows, f3_skip=skip)
        result = score_records(rows, "2026-12-02", side=side, summary={})
        self.assertFalse(result["factors"]["F3"]["enabled"])
        self.assertIn("20%", result["factors"]["F3"]["reason"])
        # 仍有 F1/F2/F4（F5 可能因 Q1 可用而启用）
        enabled = [k for k, v in result["factors"].items() if v["enabled"]]
        self.assertNotIn("F3", enabled)
        self.assertIn("F1", enabled)
        self.assertIn("F2", enabled)
        self.assertIn("F4", enabled)


if __name__ == "__main__":
    unittest.main()
