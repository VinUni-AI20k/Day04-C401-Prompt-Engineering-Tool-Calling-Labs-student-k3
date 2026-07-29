from __future__ import annotations

import io
import sys
from pathlib import Path

from chat import run_model_tool_loop
from providers.demo_provider import DemoProvider
from tools import load_tool_declarations, to_openai_tools


ROOT = Path(__file__).resolve().parents[1]


def test_unicode_request_does_not_crash_cp1252_console(monkeypatch) -> None:
    """Regression test for Windows consoles that cannot encode emoji."""
    output = io.BytesIO()
    strict_cp1252_console = io.TextIOWrapper(
        output,
        encoding="cp1252",
        errors="strict",
    )
    monkeypatch.setattr(sys, "stdout", strict_cp1252_console)

    declarations = load_tool_declarations(ROOT / "artifacts" / "tools.yaml")
    result = run_model_tool_loop(
        provider=DemoProvider(),
        messages=[
            {
                "role": "user",
                "content": (
                    "Tôi bị đau bụng, khó tiêu hóa hãy tìm cho tôi bác sĩ "
                    "và xem bác sĩ nào đang có lịch rảnh sẵn"
                ),
            }
        ],
        tools=to_openai_tools(declarations),
        model="deterministic-medical-demo",
        max_tool_rounds=4,
    )
    strict_cp1252_console.flush()

    assert result["status"] == "waiting_for_user"
    assert [event["tool"] for event in result["tool_events"]] == [
        "suggest_specialty",
        "clarify",
    ]
    assert b"TOOL suggest_specialty" in output.getvalue()
