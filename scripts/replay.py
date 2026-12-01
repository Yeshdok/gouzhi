"""Write a dated replay and exports for the GitHub Actions results page."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def main():
    output = ROOT / "report"
    output.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as state:
        cli = [sys.executable, "-B", str(ROOT / ".github/skills/gouzhi/scripts/gouzhi.py"), "--state", state]
        result = json.loads(subprocess.check_output(cli + ["demo"]))
        day = result["trade_date"]
        (output / "replay.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        for fmt in ("md", "csv"):
            subprocess.run(cli + ["export", "--date", day, "--format", fmt,
                                  "--out", str(output / f"{day}-v1.{fmt}")], check=True, stdout=subprocess.DEVNULL)

    lines = [f"# 狗指 · {day} 历史回放", "",
             f"竞价样本 {result['universe']} 只，盘前四关压缩后 {len(result['preopen'])} 只，"
             f"收盘复核入选 {len(result['close'])} 只。", "",
             "| 09:30 板块 | 候选 | 行情覆盖 | 入选 |", "|---|---:|---:|---:|"]
    for board, item in result["opening"].items():
        lines.append(f"| {board} | {item['pool']} | {item['covered']} | {item['passed']} |")
    lines.extend(["", "| 盘中时点（上海时间） | 入选 |", "|---|---:|"])
    for time, count in sorted(result["intraday"].items()):
        lines.append(f"| {time} | {count} |")
    lines.extend(["", "下载 gouzhi-report 可查看回放 JSON、v1 名单和 CSV 明细。"])
    (output / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
