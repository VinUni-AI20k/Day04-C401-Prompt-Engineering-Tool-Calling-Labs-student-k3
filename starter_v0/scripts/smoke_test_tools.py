"""Smoke-test every tool registered in tools/__init__.py.

Run from starter_v0/:
    python scripts/smoke_test_tools.py

- Tools that need API keys (lookup, fetch, timeline, social_search, send,
  policy, papers, paper_text) will FAIL gracefully if keys are missing.
- Tools that run locally (clarify, format, translate) should always PASS.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

# Allow running from starter_v0/
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from env_loader import load_lab_env  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
load_lab_env(ROOT)

from tools import TOOL_FUNCTIONS  # noqa: E402

# ---------- test payloads per tool ----------

TEST_CASES: dict[str, dict] = {
    # ---- Core (needs API keys) ----
    "lookup": {"query": "AI news today", "topic": "news", "max_results": 2},
    "fetch": {"url": "https://example.com"},
    "timeline": {"screenname": "sama", "limit": 2},
    "social_search": {"query": "GPT-5", "search_type": "Latest", "limit": 2},
    # ---- Core (offline) ----
    "clarify": {"question": "Which account do you mean?", "response_type": "text"},
    "format": {
        "items": [
            {"title": "Test Item", "url": "https://example.com", "source": "example.com", "summary": "A test item for smoke testing."}
        ],
        "template": "brief",
        "headline": "Smoke Test",
    },
    # ---- Team new tool (offline) ----
    "translate": {"text": "Xin chào thế giới", "target_lang": "en", "source_lang": "auto"},
    # ---- Optional / Bonus (needs API keys) ----
    "send": {"text": "smoke test — do not send", "confirmed": False},
    "policy": {"query": "AI research", "top_k": 2},
    "papers": {"query": "transformer architecture", "max_results": 2},
    "paper_text": {"arxiv_url": "2401.00001", "max_pages": 1, "max_chars": 500},
}


def run_smoke_tests() -> None:
    print("=" * 60)
    print("  SMOKE TEST — Research Agent Tools")
    print("=" * 60)

    passed = 0
    failed = 0
    skipped = 0
    results: list[dict] = []

    for tool_name, args in TEST_CASES.items():
        func = TOOL_FUNCTIONS.get(tool_name)
        if func is None:
            print(f"  [SKIP] {tool_name:20s}  (not registered in TOOL_FUNCTIONS)")
            skipped += 1
            results.append({"tool": tool_name, "status": "SKIP", "reason": "not registered"})
            continue

        try:
            result = func(**args)
            has_error = isinstance(result, dict) and "error" in result
            if has_error:
                error_msg = result.get("message", result.get("error", ""))
                # Missing env key is expected for API-dependent tools
                if "Missing" in str(error_msg) and "env" in str(error_msg).lower():
                    print(f"  [SKIP] {tool_name:20s}  (missing API key: {error_msg})")
                    skipped += 1
                    results.append({"tool": tool_name, "status": "SKIP", "reason": error_msg})
                else:
                    print(f"  [FAIL] {tool_name:20s}  {error_msg}")
                    failed += 1
                    results.append({"tool": tool_name, "status": "FAIL", "error": error_msg})
            else:
                preview = json.dumps(result, ensure_ascii=True, default=str)
                if len(preview) > 120:
                    preview = preview[:117] + "..."
                print(f"  [PASS] {tool_name:20s}  {preview}")
                passed += 1
                results.append({"tool": tool_name, "status": "PASS", "preview": preview})
        except Exception as exc:
            error_msg = f"{type(exc).__name__}: {exc}"
            print(f"  [FAIL] {tool_name:20s}  {error_msg}")
            failed += 1
            results.append({"tool": tool_name, "status": "FAIL", "error": error_msg})

    print()
    print("-" * 60)
    print(f"  TOTAL: {len(TEST_CASES)} | PASS: {passed} | FAIL: {failed} | SKIP: {skipped}")
    print("-" * 60)

    # Save results as JSON evidence
    evidence_path = ROOT / "analysis" / "smoke_test_results.json"
    evidence_path.parent.mkdir(parents=True, exist_ok=True)
    evidence_path.write_text(
        json.dumps({"results": results, "summary": {"total": len(TEST_CASES), "passed": passed, "failed": failed, "skipped": skipped}},
                   ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"\n  Evidence saved: {evidence_path}")

    if failed > 0:
        sys.exit(1)


if __name__ == "__main__":
    run_smoke_tests()
