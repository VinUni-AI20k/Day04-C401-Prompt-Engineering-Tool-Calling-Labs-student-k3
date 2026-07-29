from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

import streamlit as st

from chat import now_iso, run_model_tool_loop, safe_slug, trim_history, write_transcript
from providers import make_provider
from tools import load_tool_declarations, to_openai_tools
from versioning import artifact_version_dict, build_artifact_version


ROOT = Path(__file__).parent
ARTIFACTS_DIR = ROOT / "artifacts"
SYSTEM_PROMPT_PATH = ARTIFACTS_DIR / "system_prompt.md"
TOOLS_PATH = ARTIFACTS_DIR / "tools.yaml"
TRANSCRIPTS_DIR = ROOT / "transcripts"
PROVIDERS = ["openrouter", "openai", "anthropic", "gemini"]


def new_transcript(
    *,
    provider: str,
    model: str | None,
    version: str,
    history_window: int,
    max_tool_rounds: int,
) -> tuple[dict[str, Any], Path]:
    artifact = build_artifact_version(version, SYSTEM_PROMPT_PATH, TOOLS_PATH)
    timestamp = datetime.now().strftime("%Y%m%dT%H%M%S%f")
    transcript_id = "_".join([safe_slug(version), safe_slug(provider), timestamp])
    transcript_path = TRANSCRIPTS_DIR / f"{transcript_id}.transcript.json"
    transcript: dict[str, Any] = {
        "transcript_id": transcript_id,
        **artifact_version_dict(artifact),
        "provider": provider,
        "model": model,
        "system_prompt": str(SYSTEM_PROMPT_PATH),
        "tools": str(TOOLS_PATH),
        "history_window": history_window,
        "max_tool_rounds": max_tool_rounds,
        "created_at": now_iso(),
        "updated_at": now_iso(),
        "turns": [],
    }
    write_transcript(transcript_path, transcript)
    return transcript, transcript_path


def initialize_session(config: tuple[str, str, str, int, int]) -> None:
    if st.session_state.get("agent_config") == config:
        return
    provider, model, version, history_window, max_tool_rounds = config
    transcript, path = new_transcript(
        provider=provider,
        model=model or None,
        version=version,
        history_window=history_window,
        max_tool_rounds=max_tool_rounds,
    )
    st.session_state.agent_config = config
    st.session_state.history = []
    st.session_state.transcript = transcript
    st.session_state.transcript_path = path


def render_trace(turn: dict[str, Any]) -> None:
    rounds = turn.get("rounds", [])
    events = turn.get("tool_events", [])
    if not rounds and not events:
        return
    with st.expander(f"Tool trace · {len(rounds)} round(s), {len(events)} event(s)"):
        for round_record in rounds:
            st.markdown(f"**Round {round_record.get('round', '?')}**")
            if round_record.get("assistant_text"):
                st.caption(round_record["assistant_text"])
            for call in round_record.get("tool_calls", []):
                st.code(f"{call.get('name')}({call.get('args', {})})", language="text")
            for event in round_record.get("tool_results", []):
                result = event.get("result", {})
                state = "lỗi" if isinstance(result, dict) and result.get("error") else "xong"
                st.markdown(f"Kết quả `{event.get('tool', 'unknown')}` · **{state}**")
                st.json(result)


def render_conversation() -> None:
    for turn in st.session_state.transcript["turns"]:
        with st.chat_message("user"):
            st.write(turn["user"])
        with st.chat_message("assistant"):
            if turn.get("status") == "provider_error":
                st.error(turn.get("error", "Provider error"))
            else:
                st.write(turn.get("assistant_text") or "Không có phản hồi.")
            render_trace(turn)


def process_user_message(
    user_text: str,
    *,
    provider_name: str,
    model: str | None,
    history_window: int,
    max_tool_rounds: int,
) -> None:
    transcript = st.session_state.transcript
    turn: dict[str, Any] = {
        "turn_index": len(transcript["turns"]) + 1,
        "started_at": now_iso(),
        "user": user_text,
        "status": "started",
        "assistant_text": None,
        "rounds": [],
        "tool_events": [],
    }

    try:
        system_prompt = SYSTEM_PROMPT_PATH.read_text(encoding="utf-8")
        declarations = load_tool_declarations(TOOLS_PATH)
        provider = make_provider(provider_name)
        messages = [
            {"role": "system", "content": system_prompt},
            *trim_history(st.session_state.history, history_window),
            {"role": "user", "content": user_text},
        ]
        result = run_model_tool_loop(
            provider=provider,
            messages=messages,
            tools=to_openai_tools(declarations),
            model=model,
            max_tool_rounds=max_tool_rounds,
        )
        turn.update(result)
        st.session_state.history.extend([
            {"role": "user", "content": user_text},
            {"role": "assistant", "content": result["assistant_text"]},
        ])
    except Exception as exc:
        turn.update({
            "status": "provider_error",
            "error": f"{type(exc).__name__}: {exc}",
        })

    turn["ended_at"] = now_iso()
    transcript["turns"].append(turn)
    write_transcript(st.session_state.transcript_path, transcript)


st.set_page_config(page_title="Research Agent", page_icon="🔎", layout="wide")
st.title("🔎 Research Agent")
st.caption("Tìm tin, đọc URL, kiểm tra nguồn và xem đầy đủ tool trace.")

with st.sidebar:
    st.header("Cấu hình")
    provider_name = st.selectbox("Provider", PROVIDERS)
    model_name = st.text_input("Model (để trống để dùng mặc định)")
    version_name = st.text_input("Artifact version", value="v1")
    history_window = st.slider("Số cặp hội thoại giữ lại", min_value=1, max_value=10, value=5)
    max_tool_rounds = st.slider("Số tool round tối đa", min_value=1, max_value=8, value=4)

    config = (provider_name, model_name, version_name.strip() or "v1", history_window, max_tool_rounds)
    initialize_session(config)

    st.divider()
    st.caption(f"Artifact: `{st.session_state.transcript['artifact_version']}`")
    st.caption(f"Transcript: `{st.session_state.transcript_path.name}`")
    if st.button("Bắt đầu transcript mới", use_container_width=True):
        st.session_state.pop("agent_config", None)
        st.rerun()

    transcript_bytes = st.session_state.transcript_path.read_bytes()
    st.download_button(
        "Tải transcript JSON",
        data=transcript_bytes,
        file_name=st.session_state.transcript_path.name,
        mime="application/json",
        use_container_width=True,
    )

render_conversation()

if prompt := st.chat_input("Nhập yêu cầu research của bạn…"):
    with st.chat_message("user"):
        st.write(prompt)
    with st.chat_message("assistant"):
        with st.spinner("Agent đang xử lý…"):
            process_user_message(
                prompt,
                provider_name=provider_name,
                model=model_name.strip() or None,
                history_window=history_window,
                max_tool_rounds=max_tool_rounds,
            )
        latest_turn = st.session_state.transcript["turns"][-1]
        if latest_turn.get("status") == "provider_error":
            st.error(latest_turn.get("error", "Provider error"))
        else:
            st.write(latest_turn.get("assistant_text") or "Không có phản hồi.")
        render_trace(latest_turn)
