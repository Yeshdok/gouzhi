# -*- coding: utf-8 -*-
"""HTTP API 验收：health / overview / top20 / 详情 / 搜索 / 导出 / 复算。"""
from __future__ import annotations

import json
import threading
import unittest
from urllib.parse import quote
from urllib.request import Request, urlopen
from urllib.error import HTTPError

from app.server.app import run_server

TOP20 = [
    "600410", "600641", "300047", "002642", "002281",
    "002086", "603324", "002708", "603186", "000034",
    "688535", "688331", "600381", "603067", "600280",
    "000062", "688489", "603061", "002897", "605018",
]


class ApiTests(unittest.TestCase):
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

    def get(self, path, accept=None):
        req = Request(self.base + path, headers={"Accept": accept or "application/json"})
        with urlopen(req, timeout=30) as resp:
            raw = resp.read()
            headers = dict(resp.headers)
            status = resp.status
        return status, headers, raw

    def get_json(self, path):
        status, headers, raw = self.get(path)
        self.assertEqual(status, 200, raw[:500])
        return json.loads(raw.decode("utf-8")), headers

    def post_json(self, path, body=None):
        data = json.dumps(body or {}).encode("utf-8")
        req = Request(
            self.base + path,
            data=data,
            method="POST",
            headers={"Content-Type": "application/json"},
        )
        with urlopen(req, timeout=60) as resp:
            raw = resp.read()
            status = resp.status
        return status, json.loads(raw.decode("utf-8"))

    def test_health(self):
        data, _ = self.get_json("/api/health")
        self.assertTrue(data["ok"])
        self.assertEqual(data["bind"], f"127.0.0.1:{self.httpd.server_port}")
        self.assertFalse(data["has_order_api"])
        self.assertIn("不会下单", data["disclaimer"])

    def test_days_lists_2026_12_01(self):
        data, _ = self.get_json("/api/days")
        dates = [d["date"] for d in data["days"]]
        self.assertIn("2026-12-01", dates)
        row = next(d for d in data["days"] if d["date"] == "2026-12-01")
        self.assertFalse(row["official_S"])
        self.assertEqual(row["n_tradable"], 3511)

    def test_overview(self):
        data, _ = self.get_json("/api/days/2026-12-01/overview")
        self.assertTrue(data["ok"])
        self.assertFalse(data["official_S"])
        self.assertEqual(data["n_tradable"], 3511)
        self.assertEqual(data["n_all"], 5580)
        self.assertTrue(data["after_open"])
        self.assertEqual(data["timing_flag"], "after_open")
        self.assertEqual(data["timing_note"], "不能当作盘前清单")
        self.assertIn("不能当作盘前清单", data["status_text"])
        self.assertIn("F2", data["missing_factors"])
        self.assertIn("停用", data["factors"]["F2"]["reason"])
        # 指数与涨跌家数不得编造
        idx = {d["key"]: d for d in data["indices"]}
        self.assertEqual(idx["sh000001"]["open_text"], "3644.20")
        self.assertEqual(idx["sz399001"]["open_text"], "11034.14")
        self.assertEqual(idx["sz399006"]["open_text"], "2494.69")
        self.assertEqual(idx["sh000688"]["open_text"], "1390.12")
        self.assertEqual(data["breadth"]["adv"], 983)
        self.assertEqual(data["breadth"]["dec"], 4056)
        self.assertEqual(data["breadth"]["flat"], 507)
        self.assertIn("缺上市日", data["filter_summary"] + "".join(data["execution_log"]))

    def test_picks_top20(self):
        data, _ = self.get_json("/api/days/2026-12-01/picks?view=top")
        codes = [x["code"] for x in data["items"]]
        self.assertEqual(codes, TOP20)
        self.assertFalse(data["official_S"])
        first = data["items"][0]
        self.assertEqual(first["name"], "华胜天成")
        self.assertAlmostEqual(first["A_auc"], 578623200.0, places=0)
        self.assertAlmostEqual(first["P_open"], 24.0, places=6)
        self.assertIsNone(first["S"])
        self.assertIsNone(first["S_f2"])
        self.assertIsNone(first["S_f3"])
        self.assertIsNone(first["S_f4"])
        self.assertIsNone(first["S_f5"])
        self.assertNotEqual(first["S_f1"], 0)
        self.assertIsNone(first["factors"]["F2"]["score"])
        self.assertFalse(first["factors"]["F2"]["enabled"])

    def test_search_code_and_name(self):
        for q in ("600410", "华胜天成"):
            data, _ = self.get_json("/api/days/2026-12-01/picks?view=tradable&q=" + quote(q))
            codes = [x["code"] for x in data["items"]]
            self.assertIn("600410", codes, q)
            hit = next(x for x in data["items"] if x["code"] == "600410")
            self.assertEqual(hit["name"], "华胜天成")

    def test_stock_detail(self):
        data, _ = self.get_json("/api/days/2026-12-01/stocks/600410")
        s = data["stock"]
        self.assertEqual(s["name"], "华胜天成")
        self.assertFalse(s["official_S"])
        self.assertIsNone(s["S"])
        self.assertIsNotNone(s["S_f1"])
        self.assertIsNone(s["factors"]["F5"]["score"])
        self.assertIn("停用", s["factors"]["F5"]["reason"])

    def test_export_md_and_csv_top20(self):
        _, _, md = self.get("/api/days/2026-12-01/export?format=md")
        text = md.decode("utf-8")
        self.assertIn("不输出官方综合分 S", text)
        for i, code in enumerate(TOP20, 1):
            self.assertIn(f"| {i} | {code} |", text)
        self.assertIn("华胜天成", text)
        self.assertIn("5.79亿", text)
        self.assertIn("3644.20", text)
        self.assertIn("不能当作盘前", text)

        _, _, csv_raw = self.get("/api/days/2026-12-01/export?format=csv")
        lines = csv_raw.decode("utf-8").splitlines()
        # header + 5580
        self.assertGreaterEqual(len(lines), 5581)
        # first 20 data rows
        rows = lines[1:21]
        codes = [ln.split(",")[1] for ln in rows]
        self.assertEqual(codes, TOP20)
        self.assertIn("600410", rows[0])
        self.assertIn("华胜天成", rows[0])
        self.assertIn("578623200", rows[0])

    def test_compute_reentrant_matches_golden(self):
        status, body = self.post_json("/api/days/2026-12-01/compute", {})
        self.assertEqual(status, 200)
        self.assertTrue(body["ok"])
        self.assertFalse(body["official_S"])
        self.assertEqual(body["n_tradable"], 3511)
        self.assertFalse(body["wrote_golden_sample"])
        # 再打一次仍成功
        status2, body2 = self.post_json("/api/days/2026-12-01/compute", {})
        self.assertEqual(status2, 200)
        self.assertEqual(body2["n_tradable"], 3511)

    def test_no_order_api(self):
        for path in ("/api/order", "/api/orders", "/api/trade", "/api/buy"):
            req = Request(self.base + path)
            with self.assertRaises(HTTPError) as cm:
                urlopen(req, timeout=10)
            self.assertEqual(cm.exception.code, 404)

    def test_cors_preflight(self):
        req = Request(
            self.base + "/api/health",
            method="OPTIONS",
            headers={"Origin": "http://127.0.0.1:5500"},
        )
        with urlopen(req, timeout=10) as resp:
            self.assertIn(resp.status, (200, 204))
            self.assertTrue(resp.headers.get("Access-Control-Allow-Origin"))

    def test_filtered_low_amount_391(self):
        data, _ = self.get_json("/api/days/2026-12-01/picks?view=filtered")
        lows = [
            x for x in data["items"]
            if x.get("low_amount") or ("最低10%" in (x.get("filter_reason") or "").replace(" ", ""))
        ]
        self.assertEqual(len(lows), 391)
        hit = next((x for x in lows if x["code"] == "600075"), None)
        self.assertIsNotNone(hit)
        self.assertEqual(hit["name"], "新疆天业")
        self.assertIn("竞价成交额", hit["filter_reason"])
        self.assertIn("最低10%", hit["filter_reason"].replace(" ", ""))

    def test_filtered_view_has_limit_up(self):
        data, _ = self.get_json("/api/days/2026-12-01/picks?view=filtered&q=" + quote("丽尚国潮"))
        self.assertGreaterEqual(data["count"], 1)
        hit = data["items"][0]
        self.assertFalse(hit["tradable"])
        self.assertTrue(hit["open_limit_up"] or "涨停" in (hit.get("filter_reason") or ""))


    def test_serves_today_page(self):
        status, headers, raw = self.get("/", accept="text/html")
        self.assertEqual(status, 200)
        ctype = headers.get("Content-Type") or headers.get("content-type") or ""
        self.assertIn("text/html", ctype)
        text = raw.decode("utf-8")
        self.assertIn("晨选台", text)
        self.assertIn("集合竞价研究工作台", text)
        self.assertIn('id="btn-export"', text)
        self.assertIn('id="btn-compute"', text)
        self.assertIn("本地复算", text)
        self.assertNotIn("综合分 S", text)
        self.assertNotIn("一键买入", text)
        # 静态资源可同源获取
        st, hd, css = self.get("/styles.css", accept="text/css")
        self.assertEqual(st, 200)
        self.assertIn("text/css", (hd.get("Content-Type") or hd.get("content-type") or ""))
        st2, _, js = self.get("/app.js", accept="text/javascript")
        self.assertEqual(st2, 200)
        self.assertNotIn("综合分 S", js.decode("utf-8"))

    def test_unknown_api_is_still_json_404(self):
        req = Request(self.base + "/api/does-not-exist")
        with self.assertRaises(HTTPError) as cm:
            urlopen(req, timeout=10)
        self.assertEqual(cm.exception.code, 404)
        body = json.loads(cm.exception.read().decode("utf-8"))
        self.assertFalse(body["ok"])


if __name__ == "__main__":
    unittest.main()
