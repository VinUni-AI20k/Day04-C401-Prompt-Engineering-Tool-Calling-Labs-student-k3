from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from providers.base import Provider, ToolCall
from tools import TOOL_FUNCTIONS


WEEKDAY_VI = ["Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ Nhật"]


def today_system_message() -> dict[str, str]:
    now = datetime.now()
    weekday = WEEKDAY_VI[now.weekday()]
    return {
        "role": "system",
        "content": (
            f"Bây giờ là {now.strftime('%H:%M')} ngày {now.strftime('%Y-%m-%d')} ({weekday}, giờ hệ thống). "
            "Dùng thông tin này để trả lời trực tiếp khi user hỏi giờ/ngày/thứ hiện tại, và để suy ra ngày cụ thể "
            "khi user nói \"hôm nay\", \"hôm qua\", \"tuần này\", v.v. — nhưng không chèn ngày/giờ cụ thể vào "
            "query của tool."
        ),
    }


@dataclass
class AgentRun:
    text: str | None
    tool_calls: list[ToolCall] = field(default_factory=list)
    tool_results: list[dict[str, Any]] = field(default_factory=list)


class ResearchAgent:
    def __init__(
        self,
        provider: Provider,
        *,
        system_prompt: str,
        tools: list[dict[str, Any]] | None = None,
        model: str | None = None,
    ) -> None:
        self.provider = provider
        self.system_prompt = system_prompt
        self.tools = tools or []
        self.model = model

    def run(self, user_messages: list[dict[str, str]], *, tool_choice: Any | None = None) -> AgentRun:
        messages = [{"role": "system", "content": self.system_prompt}, today_system_message(), *user_messages]
        response = self.provider.complete(
            messages,
            self.tools,
            model=self.model,
            temperature=0.0,
            tool_choice=tool_choice,
        )
        results: list[dict[str, Any]] = []
        for call in response.tool_calls:
            func = TOOL_FUNCTIONS.get(call.name)
            if not func:
                results.append({"tool": call.name, "error": "unknown_tool"})
                continue
            try:
                result = func(**call.args)
            except Exception as exc:  # keep eval robust; failures are evidence
                result = {"error": type(exc).__name__, "message": str(exc)}
            results.append({"tool": call.name, "args": call.args, "result": result})
        return AgentRun(text=response.text, tool_calls=response.tool_calls, tool_results=results)
