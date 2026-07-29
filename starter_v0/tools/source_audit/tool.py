from __future__ import annotations

from typing import Any
from urllib.parse import urlsplit, urlunsplit


def _normalized_url(value: Any) -> str:
    """Return a stable URL key suitable for duplicate detection."""
    if not isinstance(value, str) or not value.strip():
        return ""
    try:
        parsed = urlsplit(value.strip())
    except ValueError:
        return ""
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        return ""
    path = parsed.path.rstrip("/") or "/"
    return urlunsplit((parsed.scheme.lower(), parsed.netloc.lower(), path, parsed.query, ""))


def audit_sources(
    items: list[dict[str, Any]] | None = None,
    require_url: bool = True,
    require_source: bool = True,
) -> dict[str, Any]:
    """Check research items for missing fields, invalid URLs, and duplicates."""
    items = items or []
    valid_items: list[dict[str, Any]] = []
    issues: list[dict[str, Any]] = []
    seen_urls: dict[str, int] = {}

    for index, item in enumerate(items, start=1):
        if not isinstance(item, dict):
            issues.append({
                "index": index,
                "code": "invalid_item",
                "message": "Mục nguồn phải là một đối tượng có các trường như title, url và source.",
            })
            continue

        item_issues: list[dict[str, Any]] = []
        title = item.get("title")
        source = item.get("source")
        raw_url = item.get("url")
        normalized_url = _normalized_url(raw_url)

        if not isinstance(title, str) or not title.strip():
            item_issues.append({"code": "missing_title", "message": "Thiếu tiêu đề nguồn."})
        if require_source and (not isinstance(source, str) or not source.strip()):
            item_issues.append({"code": "missing_source", "message": "Thiếu tên nguồn hoặc nhà xuất bản."})
        if require_url and not raw_url:
            item_issues.append({"code": "missing_url", "message": "Thiếu URL nguồn."})
        elif raw_url and not normalized_url:
            item_issues.append({"code": "invalid_url", "message": "URL phải dùng giao thức http hoặc https hợp lệ."})
        elif normalized_url in seen_urls:
            item_issues.append({
                "code": "duplicate_url",
                "message": f"Trùng URL với mục số {seen_urls[normalized_url]}.",
                "duplicate_of": seen_urls[normalized_url],
            })

        if item_issues:
            issues.extend({"index": index, **issue} for issue in item_issues)
        else:
            valid_items.append(item)

        if normalized_url and normalized_url not in seen_urls:
            seen_urls[normalized_url] = index

    return {
        "tool": "source_audit",
        "total_items": len(items),
        "valid_items": valid_items,
        "valid_count": len(valid_items),
        "issues": issues,
        "issue_count": len(issues),
        "ready_for_digest": bool(items) and not issues,
    }
