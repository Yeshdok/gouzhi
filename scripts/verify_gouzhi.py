"""Run release acceptance from the zip in an unrelated, fresh workspace."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from urllib.request import urlopen
from zipfile import ZipFile


def verify(work):
    day = "2026-12-01"
    env = dict(os.environ)
    for key in ("PYTHONPATH", "ZZSHARE_TOKEN", "OPENAI_API_KEY", "DEEPSEEK_API_KEY", "CHENXUAN_MARKET_ROOT", "CHENXUAN_DATA"):
        env.pop(key, None)
    # Exclude site-packages, user startup customizations and the checkout.
    py = [sys.executable, "-I", "-S", "-B"]
    with ZipFile(Path(__file__).resolve().parents[1] / "dist" / "gouzhi.zip") as z:
        assert z.testzip() is None
        z.extractall(work / "解压")
    installer = work / "解压/gouzhi/scripts/install.py"
    for platform in ("codex", "claude", "copilot", "gemini", "openclaw"):
        dest = Path(subprocess.check_output(py+[str(installer), "--platform", platform, "--project", str(work/platform)],
                                            cwd=work, env=env, encoding="utf-8").strip())
        assert (dest / "SKILL.md").is_file()
        cli = py + [str(dest / "scripts/gouzhi.py"), "--state", str(work / "状态 目录")]
        result = json.loads(subprocess.check_output(cli+["demo"], cwd=work, env=env))
        assert result["board_times"] == 49 and len(result["preopen"]) == 10
    def invoke(*args):
        return json.loads(subprocess.check_output(cli+list(args), cwd=work, env=env))
    assert invoke("days")["days"] == [day]
    assert invoke("overview","--model","v1")["n_all"] == 5580
    assert invoke("overview")["n_pass_close"] == 0
    assert invoke("picks","--view","top")["count"] == 20
    assert invoke("picks","--view","preopen")["count"] == 10
    assert invoke("stock","600410")["stock"]["name"] == "华胜天成"
    assert invoke("picks","--view","filtered","--limit","2")["count"] == 2
    assert invoke("picks","--view","tradable","--q","华胜")["items"][0]["code"] == "600410"
    assert invoke("compute","--date",day)["ok"]
    for fmt in ("md", "csv"):
        out = work / ("导出."+fmt)
        invoke("export","--format",fmt,"--out",str(out))
        assert "天源迪科" in out.read_text(encoding="utf-8-sig")
    if invoke("days")["shanghai_today"] > day or invoke("boards", "--time", "09:30")["boards"]:
        for board in ("主板","创业板"):
            response = invoke("boards","--date",day,"--time","09:30","--board",board)
            assert response["boards"][board]["covered"] == 20 and len(response["boards"]) == 1
    assert len(invoke("intraday")["slots"]) == 3
    bad = subprocess.run(cli+["overview","--date","1990-01-01"],cwd=work,env=env,capture_output=True)
    assert bad.returncode and not json.loads(bad.stdout)["ok"]
    with subprocess.Popen(cli+["serve"],cwd=work,env=env,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL) as proc:
        try:
            address = json.loads(proc.stdout.readline())["url"]
            def fetch(path):
                with urlopen(address+path,timeout=8) as r:
                    return r.read()
            assert json.loads(fetch("api/health"))["bind"] == address.removeprefix("http://").strip("/")
            assert all(word in fetch("").decode() for word in ('data-tab="主板"','data-tab="创业板"'))
            assert json.loads(fetch("api/days/"+day+"/v11/picks?view=preopen"))["count"] == 10
            assert len(json.loads(fetch("api/days/"+day+"/intraday"))["slots"]) == 3
        finally:
            proc.terminate()
            proc.wait(timeout=8)
    print("通过：五种安装布局、独立 Python、离线计算、日期隔离、查询、导出、双板网页和 HTTP API")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="gouzhi-release-") as tmp:
        verify(Path(tmp))
