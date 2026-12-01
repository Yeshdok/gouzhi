"""Run the original engine, API and UI-contract suite on a disposable checkout."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / ".github/skills/gouzhi/assets"


def main():
    with tempfile.TemporaryDirectory(prefix="gouzhi-tests-") as directory:
        work = Path(directory)
        shutil.copytree(ASSETS / "runtime/app", work / "app")
        shutil.copytree(ASSETS / "seed", work, dirs_exist_ok=True)
        shutil.copytree(ROOT / "tests/fixtures", work, dirs_exist_ok=True)
        shutil.copytree(ROOT / "tests", work / "tests", ignore=shutil.ignore_patterns("fixtures", "__pycache__"))
        env = dict(os.environ, PYTHONTZPATH=str(ASSETS / "zoneinfo"),
                   CHENXUAN_DATA=str(work / "data"), CHENXUAN_MARKET_ROOT=str(work / "market-data"),
                   CHENXUAN_QUOTE_SOURCE="bundled", PYTHONPATH=str(work))
        subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests", "-v"],
                       cwd=work, env=env, check=True)


if __name__ == "__main__":
    main()
