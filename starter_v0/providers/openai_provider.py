from __future__ import annotations

import json
import os
from typing import Any, Iterator

from providers.base import ModelResponse, ToolCall


class OpenAIProvider:
    """OpenAI Chat Completions provider with normalized tool_calls output and real token streaming."""

    def __init__(
        self,
        *,
        api_key_env: str = "OPENAI_API_KEY",
        base_url: str | None = None,
        default_model: str = "gpt-4o-mini",
    ) -> None:
        self.api_key_env = api_key_env
        self.base_url = base_url
        self.default_model = default_model

    def complete(
        self,
        messages: list[dict[str, str]],
        tools: list[dict[str, Any]] | None = None,
        *,
        model: str | None = None,
        temperature: float = 0.0,
        tool_choice: Any | None = None,
    ) -> ModelResponse:
        try:
            from openai import OpenAI
        except ImportError as exc:
            raise RuntimeError("Install live provider dependency first: pip install openai") from exc

        api_key = os.getenv(self.api_key_env)
        if not api_key:
            raise RuntimeError(f"Missing API key env var: {self.api_key_env}")

        client = OpenAI(api_key=api_key, base_url=self.base_url)
        kwargs: dict[str, Any] = {
            "model": model or self.default_model,
            "messages": messages,
            "temperature": temperature,
        }
        if tools:
            kwargs["tools"] = tools
        if tool_choice is not None:
            kwargs["tool_choice"] = tool_choice

        resp = client.chat.completions.create(**kwargs)
        msg = resp.choices[0].message
        calls: list[ToolCall] = []
        for call in msg.tool_calls or []:
            args = json.loads(call.function.arguments or "{}")
            calls.append(ToolCall(name=call.function.name, args=args))
        return ModelResponse(text=msg.content, tool_calls=calls, raw=resp)

    def complete_stream(
        self,
        messages: list[dict[str, str]],
        tools: list[dict[str, Any]] | None = None,
        *,
        model: str | None = None,
        temperature: float = 0.0,
        tool_choice: Any | None = None,
    ) -> Iterator[tuple[str, Any]]:
        """Stream LLM response tokens directly as generated via generator yielding (event_type, payload)."""
        try:
            from openai import OpenAI
        except ImportError as exc:
            raise RuntimeError("Install live provider dependency first: pip install openai") from exc

        api_key = os.getenv(self.api_key_env)
        if not api_key:
            raise RuntimeError(f"Missing API key env var: {self.api_key_env}")

        client = OpenAI(api_key=api_key, base_url=self.base_url)
        kwargs: dict[str, Any] = {
            "model": model or self.default_model,
            "messages": messages,
            "temperature": temperature,
            "stream": True,
        }
        if tools:
            kwargs["tools"] = tools
        if tool_choice is not None:
            kwargs["tool_choice"] = tool_choice

        stream = client.chat.completions.create(**kwargs)
        text_acc = ""
        tool_calls_dict: dict[int, dict[str, str]] = {}

        for chunk in stream:
            if not getattr(chunk, "choices", None):
                continue
            choice = chunk.choices[0]
            delta = getattr(choice, "delta", None)
            if not delta:
                continue

            content_delta = getattr(delta, "content", None)
            if content_delta:
                text_acc += content_delta
                yield ("chunk", content_delta)

            tool_calls_delta = getattr(delta, "tool_calls", None)
            if tool_calls_delta:
                for tc in tool_calls_delta:
                    idx = getattr(tc, "index", 0)
                    if idx not in tool_calls_dict:
                        tool_calls_dict[idx] = {"name": "", "args_str": ""}
                    fn = getattr(tc, "function", None)
                    if fn:
                        name = getattr(fn, "name", None)
                        if name:
                            tool_calls_dict[idx]["name"] += name
                        args_part = getattr(fn, "arguments", None)
                        if args_part:
                            tool_calls_dict[idx]["args_str"] += args_part

        calls: list[ToolCall] = []
        for idx in sorted(tool_calls_dict.keys()):
            t = tool_calls_dict[idx]
            try:
                args = json.loads(t["args_str"] or "{}")
            except Exception:
                args = {}
            calls.append(ToolCall(name=t["name"], args=args))

        yield ("response", ModelResponse(text=text_acc or None, tool_calls=calls))
