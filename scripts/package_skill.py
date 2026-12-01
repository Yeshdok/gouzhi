"""Build an installable, reproducible zip from the reviewed file list."""
from hashlib import sha256
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / ".github/skills/gouzhi"


def main():
    dist = ROOT / "dist"
    dist.mkdir(exist_ok=True)
    target = dist / "gouzhi.zip"
    files = (ROOT / "scripts/skill-files.txt").read_text(encoding="utf-8").splitlines()
    with ZipFile(target.with_suffix(".tmp"), "w") as archive:
        for name in sorted(files):
            path = (SKILL / name).resolve()
            path.relative_to(SKILL)
            info = ZipInfo("gouzhi/" + name, (2026, 12, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, path.read_bytes(), compress_type=ZIP_DEFLATED, compresslevel=9)
    target.with_suffix(".tmp").replace(target)
    checksum = f"{sha256(target.read_bytes()).hexdigest()}  {target.name}\n"
    (dist / "SHA256SUMS").write_text(checksum, encoding="utf-8")
    print(checksum, end="")


if __name__ == "__main__":
    main()
