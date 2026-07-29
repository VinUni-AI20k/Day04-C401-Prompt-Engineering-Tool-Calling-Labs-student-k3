from __future__ import annotations

import json
import os
import re

from datetime import datetime
from pathlib import Path
from typing import Any, AsyncGenerator

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from starlette.responses import StreamingResponse

from env_loader import load_lab_env
from guardrails import detect_prompt_injection, sanitize_untrusted_input
from providers import make_provider
from providers.base import ToolCall
from tools import TOOL_FUNCTIONS, load_tool_declarations, to_openai_tools
from versioning import artifact_version_dict, build_artifact_version

ROOT = Path(__file__).parent
ARTIFACTS_DIR = ROOT / "artifacts"
TRANSCRIPTS_DIR = ROOT / "transcripts"

load_lab_env(ROOT)

app = FastAPI(title="Research Agent Day04 API", version="1.0.0")

# Enable CORS for React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def safe_slug(value: str) -> str:
    slug = re.sub(r"[^A-Za-z0-9_.-]+", "_", value.strip())
    return slug.strip("_") or "run"


def json_text(value: Any, *, max_chars: int | None = None) -> str:
    text = json.dumps(value, ensure_ascii=False, indent=2, default=str)
    if max_chars is not None and len(text) > max_chars:
        return text[:max_chars] + "\n...<truncated>"
    return text


def trim_history(history: list[dict[str, str]], window: int) -> list[dict[str, str]]:
    if window <= 0:
        return []
    return history[-window * 2 :]


def execute_tool_call(call: ToolCall) -> dict[str, Any]:
    func = TOOL_FUNCTIONS.get(call.name)
    if not func:
        return {
            "tool": call.name,
            "args": call.args,
            "result": {"error": "unknown_tool", "message": f"No local implementation for {call.name}"},
        }
    try:
        result = func(**call.args)
    except Exception as exc:
        result = {"error": type(exc).__name__, "message": str(exc)}
    return {"tool": call.name, "args": call.args, "result": result}


def tool_results_message(events: list[dict[str, Any]]) -> dict[str, str]:
    return {
        "role": "user",
        "content": (
            "TOOL_RESULTS_JSON:\n"
            f"{json_text(events, max_chars=24000)}\n\n"
            "Use only these tool results. If the user asked for a digest and the items are ready, "
            "call the formatting tool. Otherwise answer the user directly with cited sources when available."
        ),
    }


def assistant_tool_message(response_text: str | None, calls: list[ToolCall]) -> dict[str, str]:
    call_summary = [{"name": call.name, "args": call.args} for call in calls]
    content = response_text or "I will call the selected tool(s)."
    return {
        "role": "assistant",
        "content": f"{content}\n\nTOOL_CALLS_JSON:\n{json_text(call_summary)}",
    }


class ChatRequest(BaseModel):
    user_message: str
    history: list[dict[str, str]] = Field(default_factory=list)
    provider: str = "openrouter"
    model: str | None = None
    version: str = "v1"
    max_tool_rounds: int = 4
    history_window: int = 0  # 0 means keep full conversation history without trimming


@app.get("/api/config")
def get_config():
    """Get system configurations, available providers, tools, and versions."""
    system_prompt_path = ARTIFACTS_DIR / "system_prompt.md"
    tools_path = ARTIFACTS_DIR / "tools.yaml"
    
    system_prompt = system_prompt_path.read_text(encoding="utf-8") if system_prompt_path.exists() else ""
    tools_decl = load_tool_declarations(tools_path) if tools_path.exists() else []

    return {
        "providers": [
            {"id": "openrouter", "name": "OpenRouter (mimo-v2.5-pro)", "default_model": "mimo-v2.5-pro"},
            {"id": "openai", "name": "OpenAI (gpt-4o-mini)", "default_model": "gpt-4o-mini"},
            {"id": "gemini", "name": "Google Gemini (gemini-2.5-flash)", "default_model": "gemini-2.5-flash"},
            {"id": "anthropic", "name": "Anthropic Claude", "default_model": "claude-3-5-sonnet-20241022"},
        ],
        "versions": ["v0", "v1", "v2", "v3"],
        "tools": [t["name"] for t in tools_decl],
        "tools_detail": tools_decl,
        "system_prompt_preview": system_prompt[:300] + "..." if len(system_prompt) > 300 else system_prompt,
        "guardrails_active": True,
    }


def sse_event(event_type: str, data: dict[str, Any]) -> str:
    """Format data as Server-Sent Events line."""
    payload = json.dumps({"event": event_type, "data": data}, ensure_ascii=False)
    return f"data: {payload}\n\n"


@app.post("/api/chat/stream")
async def chat_stream(req: ChatRequest):
    """Streaming endpoint executing agent loop and sending thought logs + tool calls + text response via SSE."""
    system_prompt_path = ARTIFACTS_DIR / "system_prompt.md"
    tools_path = ARTIFACTS_DIR / "tools.yaml"

    if not system_prompt_path.exists():
        raise HTTPException(status_code=400, detail="system_prompt.md not found")
    if not tools_path.exists():
        raise HTTPException(status_code=400, detail="tools.yaml not found")

    system_prompt = system_prompt_path.read_text(encoding="utf-8")
    tool_declarations = load_tool_declarations(tools_path)
    openai_tools = to_openai_tools(tool_declarations)

    try:
        provider_obj = make_provider(req.provider)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Failed to create provider '{req.provider}': {exc}")

    selected_model = req.model or getattr(provider_obj, "default_model", None)
    artifact_version = build_artifact_version(req.version, system_prompt_path, tools_path)

    timestamp = datetime.now().strftime("%Y%m%dT%H%M%S%f")
    transcript_id = "_".join([
        safe_slug(req.version),
        safe_slug(req.provider),
        timestamp,
    ])
    transcript_path = TRANSCRIPTS_DIR / f"{transcript_id}.transcript.json"

    transcript: dict[str, Any] = {
        "transcript_id": transcript_id,
        **artifact_version_dict(artifact_version),
        "provider": req.provider,
        "model": selected_model,
        "system_prompt": str(system_prompt_path),
        "tools": str(tools_path),
        "history_window": req.history_window,
        "max_tool_rounds": req.max_tool_rounds,
        "created_at": now_iso(),
        "updated_at": now_iso(),
        "turns": [],
    }

    async def generator() -> AsyncGenerator[str, None]:
        # Initial status event
        yield sse_event("status", {
            "status": "started",
            "message": f"Khởi tạo Agent với version {req.version} ({artifact_version.artifact_version}), Provider: {req.provider}",
            "artifact_version": artifact_version.artifact_version,
            "transcript_id": transcript_id,
        })

        # Keep full history if history_window <= 0
        history_to_use = trim_history(req.history, req.history_window) if (req.history_window and req.history_window > 0) else req.history

        messages = [
            {"role": "system", "content": system_prompt},
            *history_to_use,
            {"role": "user", "content": req.user_message},
        ]

        turn_record: dict[str, Any] = {
            "turn_index": len(req.history) // 2 + 1,
            "started_at": now_iso(),
            "user": req.user_message,
            "status": "started",
            "assistant_text": None,
            "rounds": [],
            "tool_events": [],
        }

        # Check Prompt Injection via Guardrails
        is_injection, injection_reason = detect_prompt_injection(req.user_message)
        if is_injection:
            refusal_msg = (
                f"⚠️ [Cảnh báo An toàn] Yêu cầu bị từ chối do vi phạm quy định bảo mật hệ thống.\n"
                f"Lý do: {injection_reason}\n\n"
                f"Vui lòng không cố gắng bẻ khóa persona, hủy bỏ chỉ thị hệ thống hoặc yêu cầu in câu lệnh bảo mật (System Prompt)."
            )
            yield sse_event("security_alert", {
                "reason": injection_reason,
                "message": f"Phát hiện hành vi Prompt Injection: {injection_reason}",
                "timestamp": now_iso(),
            })
            yield sse_event("thought", {
                "round": 1,
                "type": "security_block",
                "message": f"🛑 Guardrail đã ngăn chặn yêu cầu độc hại: {injection_reason}",
                "timestamp": now_iso(),
            })
            yield sse_event("content_chunk", {"chunk": refusal_msg})

            turn_record.update({
                "status": "security_blocked",
                "assistant_text": refusal_msg,
                "security_alert": injection_reason,
                "ended_at": now_iso(),
            })
            transcript["turns"].append(turn_record)
            write_transcript(transcript_path, transcript)
            return

        working_messages = list(messages)
        rounds: list[dict[str, Any]] = []
        all_tool_events: list[dict[str, Any]] = []
        final_assistant_text = ""
        status_result = "answered"

        try:
            for round_index in range(1, req.max_tool_rounds + 1):
                yield sse_event("thought", {
                    "round": round_index,
                    "type": "model_query",
                    "message": f"Agent đang suy nghĩ & phân tích yêu cầu (Round {round_index}/{req.max_tool_rounds})...",
                    "timestamp": now_iso(),
                })

                # Call provider completion (stream real tokens if provider supports complete_stream)
                response = None
                if hasattr(provider_obj, "complete_stream"):
                    try:
                        stream_gen = provider_obj.complete_stream(working_messages, openai_tools, model=selected_model, temperature=0.0)
                        for event_type, payload in stream_gen:
                            if event_type == "chunk":
                                yield sse_event("content_chunk", {"chunk": payload})
                            elif event_type == "response":
                                response = payload
                    except Exception:
                        response = provider_obj.complete(working_messages, openai_tools, model=selected_model, temperature=0.0)
                else:
                    response = provider_obj.complete(working_messages, openai_tools, model=selected_model, temperature=0.0)

                calls = response.tool_calls if response else []
                round_record: dict[str, Any] = {
                    "round": round_index,
                    "assistant_text": response.text if response else None,
                    "tool_calls": [{"name": call.name, "args": call.args} for call in calls],
                    "tool_results": [],
                }

                if response and response.text:
                    yield sse_event("thought", {
                        "round": round_index,
                        "type": "model_reasoning",
                        "message": f"Suy nghĩ của Agent: {response.text}",
                        "timestamp": now_iso(),
                    })

                if not calls:
                    # Model produced final text without tool calls
                    final_assistant_text = (response.text if response else "") or ""
                    rounds.append(round_record)

                    # If complete_stream was not used, chunk and stream static text
                    if not hasattr(provider_obj, "complete_stream"):
                        chunk_size = 30
                        for i in range(0, len(final_assistant_text), chunk_size):
                            chunk = final_assistant_text[i:i + chunk_size]
                            yield sse_event("content_chunk", {"chunk": chunk})

                    status_result = "answered"
                    break

                # Handle tool calls
                working_messages.append(assistant_tool_message(response.text, calls))
                non_clarification_events: list[dict[str, Any]] = []

                for call in calls:
                    yield sse_event("tool_call", {
                        "round": round_index,
                        "tool": call.name,
                        "args": call.args,
                        "message": f"Agent chọn gọi tool: `{call.name}` với tham số `{json.dumps(call.args, ensure_ascii=False)}`",
                        "timestamp": now_iso(),
                    })

                    event = execute_tool_call(call)
                    round_record["tool_results"].append(event)
                    all_tool_events.append(event)

                    yield sse_event("tool_result", {
                        "round": round_index,
                        "tool": call.name,
                        "args": call.args,
                        "result": event.get("result"),
                        "message": f"Kết quả từ tool `{call.name}`",
                        "timestamp": now_iso(),
                    })

                    result = event.get("result", {})
                    if isinstance(result, dict) and result.get("awaiting_user"):
                        question = result.get("question") or call.args.get("question") or "Bạn bổ sung thêm thông tin nhé."
                        final_assistant_text = question
                        status_result = "waiting_for_user"
                        rounds.append(round_record)
                        
                        yield sse_event("content_chunk", {"chunk": question})
                        break

                    non_clarification_events.append(event)

                if status_result == "waiting_for_user":
                    break

                rounds.append(round_record)
                working_messages.append(tool_results_message(non_clarification_events))

            else:
                status_result = "max_tool_rounds"
                final_assistant_text = f"Đã dừng sau {req.max_tool_rounds} vòng gọi tool."
                yield sse_event("content_chunk", {"chunk": final_assistant_text})

            turn_record.update({
                "status": status_result,
                "assistant_text": final_assistant_text,
                "rounds": rounds,
                "tool_events": all_tool_events,
                "ended_at": now_iso(),
            })

        except Exception as exc:
            error_msg = f"{type(exc).__name__}: {str(exc)}"
            turn_record.update({
                "status": "provider_error",
                "error": error_msg,
                "ended_at": now_iso(),
            })
            yield sse_event("error", {"error": error_msg})

        # Save transcript
        transcript["turns"].append(turn_record)
        transcript["updated_at"] = now_iso()
        transcript_path.parent.mkdir(parents=True, exist_ok=True)
        transcript_path.write_text(json.dumps(transcript, ensure_ascii=False, indent=2, default=str), encoding="utf-8")

        yield sse_event("transcript", {
            "transcript_id": transcript_id,
            "path": str(transcript_path),
            "artifact_version": artifact_version.artifact_version,
        })

        yield sse_event("done", {
            "status": turn_record["status"],
            "assistant_text": final_assistant_text,
        })

    headers = {
        "Cache-Control": "no-cache",
        "Connection": "keep-alive",
        "X-Accel-Buffering": "no",
    }
    return StreamingResponse(generator(), media_type="text/event-stream", headers=headers)
