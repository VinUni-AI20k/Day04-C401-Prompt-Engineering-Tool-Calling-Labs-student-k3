from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

import streamlit as st
import os
from pathlib import Path

from env_loader import load_lab_env

ROOT = Path(__file__).resolve().parent
load_lab_env(ROOT)
from chat import (
    ARTIFACTS_DIR,
    ROOT,
    now_iso,
    run_model_tool_loop,
    safe_slug,
    trim_history,
    write_transcript,
)
from providers import make_provider
from tools import load_tool_declarations, to_openai_tools
from versioning import artifact_version_dict, build_artifact_version


# ============================================================
# STREAMLIT CONFIG
# ============================================================

st.set_page_config(
    page_title="Research Agent Tool Eval",
    page_icon="🔎",
    layout="wide",
)

DEFAULT_SYSTEM_PROMPT = ARTIFACTS_DIR / "system_prompt.md"
DEFAULT_TOOLS_FILE = ARTIFACTS_DIR / "tools.yaml"
DEFAULT_TRANSCRIPTS_DIR = ROOT / "transcripts"


# ============================================================
# SESSION STATE
# ============================================================

if "history" not in st.session_state:
    st.session_state.history = []

if "turns" not in st.session_state:
    st.session_state.turns = []

if "last_result" not in st.session_state:
    st.session_state.last_result = None

if "transcript_path" not in st.session_state:
    st.session_state.transcript_path = None

if "transcript_id" not in st.session_state:
    st.session_state.transcript_id = None

if "active_config" not in st.session_state:
    st.session_state.active_config = None


# ============================================================
# HELPERS
# ============================================================

def json_download_bytes(data: Any) -> bytes:
    return json.dumps(
        data,
        ensure_ascii=False,
        indent=2,
        default=str,
    ).encode("utf-8")


def create_transcript(
    *,
    version: str,
    provider_name: str,
    model: str | None,
    system_prompt_path: Path,
    tools_path: Path,
    history_window: int,
    max_tool_rounds: int,
) -> tuple[dict[str, Any], Path]:
    artifact_version = build_artifact_version(
        version,
        system_prompt_path,
        tools_path,
    )

    timestamp = datetime.now().strftime("%Y%m%dT%H%M%S%f")
    transcript_id = "_".join(
        [
            safe_slug(version),
            safe_slug(provider_name),
            timestamp,
        ]
    )

    transcript_path = (
        DEFAULT_TRANSCRIPTS_DIR
        / f"{transcript_id}.transcript.json"
    )

    transcript = {
        "transcript_id": transcript_id,
        **artifact_version_dict(artifact_version),
        "provider": provider_name,
        "model": model,
        "system_prompt": str(system_prompt_path),
        "tools": str(tools_path),
        "history_window": history_window,
        "max_tool_rounds": max_tool_rounds,
        "created_at": now_iso(),
        "updated_at": now_iso(),
        "turns": [],
    }

    return transcript, transcript_path


def ensure_transcript(
    *,
    version: str,
    provider_name: str,
    model: str | None,
    system_prompt_path: Path,
    tools_path: Path,
    history_window: int,
    max_tool_rounds: int,
) -> dict[str, Any]:
    config = {
        "version": version,
        "provider": provider_name,
        "model": model,
        "system_prompt": str(system_prompt_path),
        "tools": str(tools_path),
        "history_window": history_window,
        "max_tool_rounds": max_tool_rounds,
    }

    if (
        st.session_state.active_config != config
        or st.session_state.transcript_path is None
    ):
        transcript, transcript_path = create_transcript(
            version=version,
            provider_name=provider_name,
            model=model,
            system_prompt_path=system_prompt_path,
            tools_path=tools_path,
            history_window=history_window,
            max_tool_rounds=max_tool_rounds,
        )

        st.session_state.active_config = config
        st.session_state.transcript_id = transcript["transcript_id"]
        st.session_state.transcript_path = str(transcript_path)
        st.session_state.turns = []
        st.session_state.history = []
        st.session_state.last_result = None

        write_transcript(transcript_path, transcript)
        return transcript

    transcript_path = Path(st.session_state.transcript_path)

    if transcript_path.exists():
        return json.loads(transcript_path.read_text(encoding="utf-8"))

    transcript, transcript_path = create_transcript(
        version=version,
        provider_name=provider_name,
        model=model,
        system_prompt_path=system_prompt_path,
        tools_path=tools_path,
        history_window=history_window,
        max_tool_rounds=max_tool_rounds,
    )

    st.session_state.transcript_id = transcript["transcript_id"]
    st.session_state.transcript_path = str(transcript_path)
    write_transcript(transcript_path, transcript)
    return transcript


def render_tool_event(
    event: dict[str, Any],
    *,
    index: int,
    round_number: int | None = None,
) -> None:
    tool_name = event.get("tool", "unknown_tool")
    args = event.get("args", {})
    result = event.get("result")

    status = "success"
    if isinstance(result, dict) and result.get("error"):
        status = "error"

    round_text = f"Round {round_number} · " if round_number else ""

    with st.expander(
        f"{round_text}Tool {index}: {tool_name} · {status}",
        expanded=True,
    ):
        st.markdown("**Arguments**")
        st.json(args)

        st.markdown("**Result**")
        if isinstance(result, (dict, list)):
            st.json(result)
        else:
            st.code(str(result))


def render_rounds(rounds: list[dict[str, Any]]) -> None:
    for round_record in rounds:
        round_number = round_record.get("round", "?")
        assistant_text = round_record.get("assistant_text")
        tool_calls = round_record.get("tool_calls", [])
        tool_results = round_record.get("tool_results", [])

        with st.container(border=True):
            st.markdown(f"### Round {round_number}")

            if assistant_text:
                st.markdown("**Assistant reasoning/output**")
                st.write(assistant_text)

            if tool_calls:
                st.markdown("**Tool calls**")
                st.json(tool_calls)

            if tool_results:
                st.markdown("**Tool results**")
                for index, event in enumerate(tool_results, start=1):
                    render_tool_event(
                        event,
                        index=index,
                        round_number=round_number
                        if isinstance(round_number, int)
                        else None,
                    )


def reset_chat() -> None:
    st.session_state.history = []
    st.session_state.turns = []
    st.session_state.last_result = None
    st.session_state.transcript_path = None
    st.session_state.transcript_id = None
    st.session_state.active_config = None


# ============================================================
# SIDEBAR
# ============================================================

with st.sidebar:
    st.title("⚙️ Configuration")

    provider_name = st.selectbox(
        "Provider",
        options=["openrouter", "openai", "anthropic", "gemini"],
        index=0,
    )

    version = st.selectbox(
        "Artifact version",
        options=["v0", "v1", "v2", "v3"],
        index=0,
    )

    model_input = st.text_input(
        "Model override",
        value="",
        help="Để trống để dùng default model của provider.",
    )
    model_override = model_input.strip() or None

    history_window = st.number_input(
        "History window",
        min_value=0,
        max_value=20,
        value=5,
        step=1,
    )

    max_tool_rounds = st.number_input(
        "Max tool rounds",
        min_value=1,
        max_value=10,
        value=4,
        step=1,
    )

    system_prompt_path = Path(
        st.text_input(
            "System prompt path",
            value=str(DEFAULT_SYSTEM_PROMPT),
        )
    )

    tools_path = Path(
        st.text_input(
            "Tools path",
            value=str(DEFAULT_TOOLS_FILE),
        )
    )

    st.divider()

    if st.button(
        "🗑️ Xóa hội thoại",
        use_container_width=True,
    ):
        reset_chat()
        st.rerun()


# ============================================================
# LOAD AGENT CONFIG
# ============================================================

config_error: str | None = None
provider = None
selected_model: str | None = None
system_prompt = ""
openai_tools: list[dict[str, Any]] = []

try:
    if not system_prompt_path.exists():
        raise FileNotFoundError(
            f"Không tìm thấy system prompt: {system_prompt_path}"
        )

    if not tools_path.exists():
        raise FileNotFoundError(
            f"Không tìm thấy tools file: {tools_path}"
        )

    system_prompt = system_prompt_path.read_text(encoding="utf-8")
    tool_declarations = load_tool_declarations(tools_path)
    openai_tools = to_openai_tools(tool_declarations)

    provider = make_provider(provider_name)
    selected_model = (
        model_override
        or getattr(provider, "default_model", None)
    )

except Exception as exc:
    config_error = f"{type(exc).__name__}: {exc}"


# ============================================================
# MAIN PAGE
# ============================================================

st.title("🔎 Research Agent Tool Eval")
st.caption(
    "Demo response, tool routing, arguments, results, transcript và artifact version."
)

if config_error:
    st.error("Không thể khởi tạo agent.")
    st.code(config_error)
    st.stop()

transcript = ensure_transcript(
    version=version,
    provider_name=provider_name,
    model=selected_model,
    system_prompt_path=system_prompt_path,
    tools_path=tools_path,
    history_window=int(history_window),
    max_tool_rounds=int(max_tool_rounds),
)

artifact_col, provider_col, model_col = st.columns(3)

artifact_col.metric(
    "Artifact version",
    transcript.get("artifact_version", version),
)
provider_col.metric("Provider", provider_name)
model_col.metric("Model", selected_model or "default")

tab_chat, tab_trace, tab_transcript = st.tabs(
    ["💬 Chat", "🛠️ Tool Trace", "📄 Transcript"]
)


# ============================================================
# CHAT TAB
# ============================================================

with tab_chat:
    for turn in st.session_state.turns:
        with st.chat_message("user"):
            st.markdown(turn.get("user", ""))

        with st.chat_message("assistant"):
            assistant_text = turn.get("assistant_text")

            if assistant_text:
                st.markdown(assistant_text)

            if turn.get("status") == "provider_error":
                st.error(turn.get("error", "Unknown provider error"))

    user_text = st.chat_input(
        "Nhập yêu cầu cho research agent..."
    )

    if user_text:
        with st.chat_message("user"):
            st.markdown(user_text)

        turn_index = len(st.session_state.turns) + 1

        messages = [
            {"role": "system", "content": system_prompt},
            *trim_history(
                st.session_state.history,
                int(history_window),
            ),
            {"role": "user", "content": user_text},
        ]

        turn_record: dict[str, Any] = {
            "turn_index": turn_index,
            "started_at": now_iso(),
            "user": user_text,
            "status": "started",
            "assistant_text": None,
            "rounds": [],
            "tool_events": [],
        }

        with st.chat_message("assistant"):
            with st.spinner("Agent đang xử lý..."):
                try:
                    result = run_model_tool_loop(
                        provider=provider,
                        messages=messages,
                        tools=openai_tools,
                        model=model_override,
                        max_tool_rounds=int(max_tool_rounds),
                    )

                    turn_record.update(result)
                    assistant_text = result["assistant_text"]

                    st.markdown(assistant_text)

                    st.session_state.history.append(
                        {
                            "role": "user",
                            "content": user_text,
                        }
                    )
                    st.session_state.history.append(
                        {
                            "role": "assistant",
                            "content": assistant_text,
                        }
                    )

                    st.session_state.last_result = result

                except Exception as exc:
                    turn_record.update(
                        {
                            "status": "provider_error",
                            "error": (
                                f"{type(exc).__name__}: {str(exc)}"
                            ),
                        }
                    )

                    st.error("Provider hoặc agent gặp lỗi.")
                    st.exception(exc)

        turn_record["ended_at"] = now_iso()
        st.session_state.turns.append(turn_record)

        transcript["turns"] = st.session_state.turns
        write_transcript(
            Path(st.session_state.transcript_path),
            transcript,
        )

        st.rerun()


# ============================================================
# TOOL TRACE TAB
# ============================================================

with tab_trace:
    if not st.session_state.turns:
        st.info("Chưa có lượt chạy nào.")

    else:
        selected_turn_index = st.selectbox(
            "Chọn turn",
            options=list(range(1, len(st.session_state.turns) + 1)),
            index=len(st.session_state.turns) - 1,
        )

        selected_turn = st.session_state.turns[
            selected_turn_index - 1
        ]

        status_col, tool_col, round_col = st.columns(3)

        status_col.metric(
            "Status",
            selected_turn.get("status", "unknown"),
        )
        tool_col.metric(
            "Tool events",
            len(selected_turn.get("tool_events", [])),
        )
        round_col.metric(
            "Rounds",
            len(selected_turn.get("rounds", [])),
        )

        st.markdown("### Request")
        st.info(selected_turn.get("user", ""))

        st.markdown("### Final response")
        st.success(
            selected_turn.get("assistant_text")
            or selected_turn.get("error")
            or ""
        )

        st.markdown("### Round details")
        render_rounds(selected_turn.get("rounds", []))

        with st.expander("Full turn JSON"):
            st.json(selected_turn)


# ============================================================
# TRANSCRIPT TAB
# ============================================================

with tab_transcript:
    transcript_path = Path(st.session_state.transcript_path)

    st.markdown("### Transcript metadata")

    metadata = {
        key: value
        for key, value in transcript.items()
        if key != "turns"
    }
    st.json(metadata)

    st.markdown("### Transcript path")
    st.code(str(transcript_path))

    st.markdown("### Full transcript")
    st.json(transcript)

    st.download_button(
        label="⬇️ Tải transcript JSON",
        data=json_download_bytes(transcript),
        file_name=transcript_path.name,
        mime="application/json",
        use_container_width=True,
    )