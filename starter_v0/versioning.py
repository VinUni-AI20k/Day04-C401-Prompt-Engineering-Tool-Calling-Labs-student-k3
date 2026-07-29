from __future__ import annotations

import csv
import hashlib
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


VERSION_LOG_FIELDS = [
    "version",
    "author",
    "changed_artifact",
    "artifact_version",
    "prompt_hash",
    "tools_hash",
    "reason",
    "hypothesis",
    "metric_name",
    "metric_before",
    "metric_after",
    "run_file",
]


@dataclass(frozen=True)
class ArtifactVersion:
    version: str
    artifact_version: str
    prompt_hash: str
    tools_hash: str


def file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def short_hash(value: str, length: int = 12) -> str:
    return value[:length]


def build_artifact_version(version: str, system_prompt_path: Path, tools_path: Path) -> ArtifactVersion:
    prompt_hash = file_hash(system_prompt_path)
    tools_hash = file_hash(tools_path)
    artifact_version = f"{version}+p{short_hash(prompt_hash)}+t{short_hash(tools_hash)}"
    return ArtifactVersion(
        version=version,
        artifact_version=artifact_version,
        prompt_hash=prompt_hash,
        tools_hash=tools_hash,
    )


def artifact_version_dict(version: ArtifactVersion) -> dict[str, str]:
    return asdict(version)


def _read_version_rows(path: Path) -> list[dict[str, str]]:
    if not path.exists() or path.stat().st_size == 0:
        return []
    with path.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        if reader.fieldnames != VERSION_LOG_FIELDS:
            raise ValueError(
                f"Invalid version log header in {path}. "
                f"Expected: {','.join(VERSION_LOG_FIELDS)}"
            )
        return list(reader)


def _changed_artifact(rows: list[dict[str, str]], version: ArtifactVersion) -> str:
    if not rows:
        return "baseline"
    previous = rows[-1]
    changed: list[str] = []
    if previous.get("prompt_hash") != short_hash(version.prompt_hash):
        changed.append("system_prompt.md")
    if previous.get("tools_hash") != short_hash(version.tools_hash):
        changed.append("tools.yaml")
    return "|".join(changed) if changed else "none"


def append_version_log(
    path: Path,
    *,
    version: ArtifactVersion,
    summary: dict[str, Any],
    run_file: str,
    author: str = "team",
    changed_artifact: str = "auto",
    reason: str = "",
    hypothesis: str = "",
) -> dict[str, str]:
    """Append one completed eval run to the version log.

    Accuracy is recorded only when every case was measured and there were no
    provider errors, so API failures cannot become misleading metric evidence.
    """
    rows = _read_version_rows(path)
    if any(row.get("run_file") == run_file for row in rows):
        return next(row for row in rows if row.get("run_file") == run_file)

    metric_before = next(
        (
            row["metric_after"]
            for row in reversed(rows)
            if row.get("metric_name") == "case_accuracy" and row.get("metric_after")
        ),
        "",
    )
    is_valid_metric = (
        summary.get("provider_error_cases") == 0
        and summary.get("measured_cases") == summary.get("total_cases")
    )
    metric_after = str(summary.get("case_accuracy", "")) if is_valid_metric else ""
    row = {
        "version": version.version,
        "author": author or "team",
        "changed_artifact": (
            _changed_artifact(rows, version)
            if changed_artifact == "auto"
            else changed_artifact
        ),
        "artifact_version": version.artifact_version,
        "prompt_hash": short_hash(version.prompt_hash),
        "tools_hash": short_hash(version.tools_hash),
        "reason": reason,
        "hypothesis": hypothesis,
        "metric_name": "case_accuracy",
        "metric_before": metric_before,
        "metric_after": metric_after,
        "run_file": run_file,
    }

    path.parent.mkdir(parents=True, exist_ok=True)
    write_header = not path.exists() or path.stat().st_size == 0
    with path.open("a", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=VERSION_LOG_FIELDS)
        if write_header:
            writer.writeheader()
        writer.writerow(row)
    return row
