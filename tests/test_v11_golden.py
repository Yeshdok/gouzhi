# -*- coding: utf-8 -*-
"""钉死 v1.1 四关压缩：2026-12-01 候选池、11 只过关 1–3、前 10 只顺序、收盘 0 只。"""
from __future__ import annotations

import json
import threading
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from app.engine.pipeline import compute_day
from app.engine.v11 import compute_v11
from app.engine.util import fmt_amt as _fmt_amt
from app.server.app import run_server

WORK = Path(__file__).resolve().parents[1]
GOLDEN = json.loads((WORK / "data/v1.1/gate_results.json").read_text(encoding="utf-8"))
PASS_925 = [
    "300047", "002642", "600410", "600381", "603324",
    "600280", "002248", "600641", "688489", "002708", "605018",
]
TOP10 = PASS_925[:10]
EXPECTED_FIELDS = {
    "300047": dict(name="天源迪科", board="创业板", P_open=12.32, A_auc=209987402.0, LB="184.1", HS="2.936%", shapes=["连板加速", "平台突破"]),
    "002642": dict(name="荣联科技", board="主板", P_open=10.71, A_auc=165000000.0, LB="26.5", HS="2.326%", shapes=["连板加速", "平台突破"]),
    "600410": dict(name="华胜天成", board="主板", P_open=24.00, A_auc=578623200.0, LB="20.7", HS="2.199%", shapes=["连板加速", "平台突破"]),
    "600381": dict(name="青海春天", board="主板", P_open=4.62, A_auc=52740000.0, LB="396.7", HS="1.945%", shapes=["连板加速", "平台突破"]),
    "603324": dict(name="盛剑科技", board="主板", P_open=40.00, A_auc=90230000.0, LB="17.3", HS="1.546%", shapes=["平台突破"]),
    "600280": dict(name="中央商场", board="主板", P_open=3.78, A_auc=48420000.0, LB="19.5", HS="1.135%", shapes=["平台突破"]),
    "002248": dict(name="华东数控", board="主板", P_open=10.19, A_auc=32620000.0, LB="41.8", HS="1.041%", shapes=["连板加速", "平台突破"]),
    "600641": dict(name="先导基电", board="主板", P_open=33.57, A_auc=281000000.0, LB="22.9", HS="0.900%", shapes=["连板加速"]),
    "688489": dict(name="三未信安", board="科创板", P_open=31.99, A_auc=40250000.0, LB="86.9", HS="0.748%", shapes=["连板加速", "平台突破"]),
    "002708": dict(name="光洋股份", board="主板", P_open=30.12, A_auc=87050000.0, LB="11.0", HS="0.537%", shapes=["连板加速", "平台突破"]),
}


def _lb(x):
    return f"{x:.1f}"


def _hs(x):
    return f"{x:.3f}%"


class V11GoldenTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.v1 = compute_day("2026-12-01", persist=True)
        cls.v11 = compute_v11(cls.v1)
        cls.gby = {r["code"]: r for r in GOLDEN["rows"]}

    def test_pool_and_funnel(self):
        f = self.v11["funnel"]
        self.assertEqual(f["n_pool"], 36)
        self.assertEqual(f["n_money"], 24)
        self.assertEqual(f["n_lb"], 33)
        self.assertEqual(f["n_hs"], 12)
        self.assertEqual(f["n_open"], 36)
        self.assertEqual(f["n_gate1"], 12)
        self.assertEqual(f["n_pass_925"], 11)
        self.assertEqual(f["n_compressed"], 10)
        self.assertEqual(f["n_pass_close"], 0)
        self.assertEqual([r["code"] for r in self.v11["_rows"]], [r["code"] for r in GOLDEN["rows"]])

    def test_pass_925_and_top10(self):
        self.assertEqual(self.v11["pass_925_codes"], PASS_925)
        self.assertEqual(self.v11["compressed_codes"], TOP10)
        self.assertEqual(self.v11["cut_codes"], ["605018"])
        self.assertEqual(self.v11["_pass_925"][10]["name"], "长华集团")
        self.assertAlmostEqual(self.v11["_pass_925"][10]["JJ_HS"], 0.5260965670820467, places=6)
        self.assertEqual(self.v11["pass_close_codes"], [])
        self.assertEqual(self.v11["preopen"][0]["code"], "300047")
        self.assertEqual(len(self.v11["close"]), 0)

    def test_key_fields_match_list_and_golden(self):
        by = {r["code"]: r for r in self.v11["_pass_925"]}
        for i, code in enumerate(TOP10, 1):
            row = by[code]
            exp = EXPECTED_FIELDS[code]
            g = self.gby[code]
            self.assertEqual(row["name"], exp["name"], code)
            self.assertEqual(row["board"], exp["board"], code)
            self.assertAlmostEqual(row["O"], exp["P_open"], places=2, msg=code)
            self.assertAlmostEqual(row["O"], g["O"], places=6, msg=code)
            self.assertAlmostEqual(row["A_auc"], g["A_auc"], delta=0.5, msg=code)
            self.assertEqual(_fmt_amt(row["A_auc"]), _fmt_amt(g["A_auc"]), code)
            self.assertEqual(_lb(row["LB_auc"]), exp["LB"], (code, row["LB_auc"]))
            self.assertAlmostEqual(row["LB_auc"], g["LB_auc"], places=6, msg=code)
            self.assertEqual(_hs(row["JJ_HS"]), exp["HS"], (code, row["JJ_HS"]))
            self.assertAlmostEqual(row["JJ_HS"], g["JJ_HS"], places=6, msg=code)
            self.assertEqual(row["shapes"], exp["shapes"], code)
            self.assertEqual(row["shapes"], g["shapes"], code)
            self.assertTrue(row["PASS_925"])
            self.assertFalse(row["GATE4"])
            self.assertFalse(row["PASS"])
            self.assertEqual(i, next(x["rank"] for x in self.v11["preopen"] if x["code"] == code))

    def test_status_text_has_v11_and_after_open(self):
        text = self.v11["status_text"]
        self.assertIn("v1.1", text)
        self.assertIn("不能当作盘前清单", text)
        self.assertIn("10 只", text)
        self.assertIn("0 只", text)
        self.assertNotIn("综合分 S", text)
        self.assertTrue(self.v11["after_open"])


class V11ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.httpd = run_server("127.0.0.1", 0, preload=True)
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()
        host, port = cls.httpd.server_address
        cls.base = f"http://{host}:{port}"

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()

    def get_json(self, path):
        req = Request(self.base + path, headers={"Accept": "application/json"})
        with urlopen(req, timeout=30) as resp:
            raw = resp.read()
            status = resp.status
        self.assertEqual(status, 200, raw[:400])
        return json.loads(raw.decode("utf-8"))

    def test_v11_overview_and_picks(self):
        ov = self.get_json("/api/days/2026-12-01/v11/overview")
        self.assertTrue(ov["ok"])
        self.assertEqual(ov["version"], "v1.1")
        self.assertFalse(ov["official_S"])
        self.assertEqual(ov["n_pool"], 36)
        self.assertEqual(ov["n_pass_925"], 11)
        self.assertEqual(ov["n_compressed"], 10)
        self.assertEqual(ov["n_pass_close"], 0)
        self.assertEqual(ov["compressed_codes"], TOP10)
        self.assertEqual(ov["pass_925_codes"], PASS_925)
        self.assertEqual(ov["cut_codes"], ["605018"])
        self.assertIn("不能当作盘前清单", ov["status_text"])
        self.assertNotIn("综合分 S", json.dumps(ov, ensure_ascii=False))

        pre = self.get_json("/api/days/2026-12-01/v11/picks?view=preopen")
        self.assertEqual([x["code"] for x in pre["items"]], TOP10)
        first = pre["items"][0]
        self.assertEqual(first["name"], "天源迪科")
        self.assertAlmostEqual(first["P_open"], 12.32, places=2)
        self.assertEqual(first["LB_auc_text"], "184.1")
        self.assertEqual(first["JJ_HS_text"], "2.936%")
        self.assertIn("连板加速", first["shapes"])
        self.assertIn("平台突破", first["shapes"])
        self.assertTrue(first["reason"])
        self.assertIsNone(first.get("S"))

        close = self.get_json("/api/days/2026-12-01/v11/picks?view=close")
        self.assertEqual(close["count"], 0)
        self.assertEqual(close["items"], [])
        self.assertEqual(close["n_pass_close"], 0)
        self.assertIn("0 只", close["empty_reason"])
        self.assertEqual(len(close["failed_close"]), 10)
        self.assertEqual([x["code"] for x in close["failed_close"]], TOP10)

        page, headers, raw = None, None, None
        req = Request(self.base + "/", headers={"Accept": "text/html"})
        with urlopen(req, timeout=10) as resp:
            html = resp.read().decode("utf-8")
            self.assertIn("盘前压缩", html)
            self.assertIn("收盘/关4", html)
            self.assertIn('data-tab="preopen"', html)
            self.assertIn("is-active", html)
            self.assertIn('id="btn-compute"', html)
            self.assertNotIn("综合分 S", html)
            self.assertNotIn("一键买入", html)

    def test_no_order_api(self):
        for path in ("/api/order", "/api/v11/order"):
            req = Request(self.base + path)
            with self.assertRaises(HTTPError) as cm:
                urlopen(req, timeout=10)
            self.assertEqual(cm.exception.code, 404)


if __name__ == "__main__":
    unittest.main()
