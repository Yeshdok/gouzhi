"""UI source contracts that do not need a running server."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP_JS = ROOT / "app" / "web" / "app.js"


def _fn_body(src: str, name: str) -> str:
    m = re.search(r"function " + re.escape(name) + r"\s*\([^)]*\)\s*\{", src)
    if not m:
        raise AssertionError("function %s not found" % name)
    i = m.end() - 1
    depth = 0
    for j, ch in enumerate(src[i:], i):
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return src[i : j + 1]
    raise AssertionError("unclosed function %s" % name)


class TestStatusBarRefresh(unittest.TestCase):
    def test_settab_refreshes_status_bar(self):
        src = APP_JS.read_text(encoding="utf-8")
        body = _fn_body(src, "setTab")
        self.assertIn("renderMain()", body)
        self.assertIn("buildStatus()", body)
        self.assertIn("当前是 v1 次要视图，默认请看盘前压缩", src)


if __name__ == "__main__":
    unittest.main()
