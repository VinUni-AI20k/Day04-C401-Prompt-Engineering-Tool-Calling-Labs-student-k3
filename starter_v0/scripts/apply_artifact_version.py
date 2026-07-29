from __future__ import annotations

import argparse
import shutil
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS = ROOT / "artifacts"
SNAPSHOTS = ARTIFACTS / "version_snapshots"


VERSION_SOURCES = {
    "v0": {
        "system_prompt": SNAPSHOTS / "v0" / "system_prompt.md",
        "tools": SNAPSHOTS / "v0" / "tools.yaml",
    },
    "v1": {
        "system_prompt": SNAPSHOTS / "v1" / "system_prompt.md",
        "tools": SNAPSHOTS / "v0" / "tools.yaml",
    },
    "v2": {
        "system_prompt": SNAPSHOTS / "v1" / "system_prompt.md",
        "tools": SNAPSHOTS / "v2" / "tools.yaml",
    },
    "v3": {
        "system_prompt": SNAPSHOTS / "v3" / "system_prompt.md",
        "tools": SNAPSHOTS / "v3" / "tools.yaml",
    },
}


def apply_version(version: str) -> None:
    sources = VERSION_SOURCES[version]
    prompt_src = sources["system_prompt"]
    tools_src = sources["tools"]

    if not prompt_src.exists():
        raise FileNotFoundError(prompt_src)
    if not tools_src.exists():
        raise FileNotFoundError(tools_src)

    shutil.copyfile(prompt_src, ARTIFACTS / "system_prompt.md")
    shutil.copyfile(tools_src, ARTIFACTS / "tools.yaml")
    print(f"Applied {version}")
    print(f"system_prompt <- {prompt_src.relative_to(ROOT)}")
    print(f"tools         <- {tools_src.relative_to(ROOT)}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Apply one prompt/tools snapshot before running eval.")
    parser.add_argument("version", choices=sorted(VERSION_SOURCES))
    args = parser.parse_args()
    apply_version(args.version)


if __name__ == "__main__":
    main()
