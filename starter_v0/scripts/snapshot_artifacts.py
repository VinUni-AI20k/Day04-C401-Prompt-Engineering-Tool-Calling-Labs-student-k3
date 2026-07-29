"""Lưu snapshot system_prompt.md + tools.yaml trước khi chạy eval.

versioning.py chỉ hash artifact, không lưu nội dung. Không snapshot trước run
thì nội dung của vòng đó mất vĩnh viễn (xem artifacts/prompt_history/README.md).

    python scripts/snapshot_artifacts.py v6
"""
from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from versioning import build_artifact_version  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("version", help="Nhãn version, ví dụ v6")
    parser.add_argument("--system-prompt", type=Path, default=ROOT / "artifacts" / "system_prompt.md")
    parser.add_argument("--tools", type=Path, default=ROOT / "artifacts" / "tools.yaml")
    parser.add_argument("--out", type=Path, default=ROOT / "artifacts" / "prompt_history")
    args = parser.parse_args()

    av = build_artifact_version(args.version, args.system_prompt, args.tools)
    args.out.mkdir(parents=True, exist_ok=True)

    for src, name in (
        (args.system_prompt, f"system_prompt.{args.version}.md"),
        (args.tools, f"tools.{args.version}.yaml"),
    ):
        dst = args.out / name
        if dst.exists() and dst.read_bytes() != src.read_bytes():
            raise SystemExit(f"{dst} da ton tai voi noi dung khac. Doi nhan version, dung ghi de.")
        shutil.copy2(src, dst)
        print(f"saved {dst.relative_to(ROOT)}")

    print(f"\nartifact_version: {av.artifact_version}")
    print("Doi chieu chuoi nay voi dong 'Artifact version:' ma run_eval.py in ra.")


if __name__ == "__main__":
    main()
