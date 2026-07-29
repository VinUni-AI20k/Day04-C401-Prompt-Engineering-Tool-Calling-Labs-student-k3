from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

import streamlit as st

from chat import now_iso, run_model_tool_loop, trim_history, write_transcript
from env_loader import load_lab_env
from providers import make_provider
from tools import load_tool_declarations, to_openai_tools
from versioning import artifact_version_dict, build_artifact_version


ROOT = Path(__file__).parent
PROMPT_PATH = ROOT / "artifacts" / "system_prompt.md"
TOOLS_PATH = ROOT / "artifacts" / "tools.yaml"
TRANSCRIPTS_DIR = ROOT / "transcripts"
load_lab_env(ROOT)


@st.cache_resource
def runtime(provider_name: str) -> tuple[Any, str, list[dict[str, Any]], dict[str, str]]:
    provider = make_provider(provider_name)
    prompt = PROMPT_PATH.read_text(encoding="utf-8")
    tools = to_openai_tools(load_tool_declarations(TOOLS_PATH))
    version = build_artifact_version("v3", PROMPT_PATH, TOOLS_PATH)
    return provider, prompt, tools, artifact_version_dict(version)


def new_transcript(version_info: dict[str, str], provider_name: str, model: str | None) -> tuple[Path, dict[str, Any]]:
    stamp = datetime.now().strftime("%Y%m%dT%H%M%S%f")
    transcript_id = f"v3_{provider_name}_ui_{stamp}"
    path = TRANSCRIPTS_DIR / f"{transcript_id}.transcript.json"
    return path, {
        "transcript_id": transcript_id,
        **version_info,
        "provider": provider_name,
        "model": model,
        "system_prompt": str(PROMPT_PATH),
        "tools": str(TOOLS_PATH),
        "created_at": now_iso(),
        "updated_at": now_iso(),
        "source": "streamlit",
        "turns": [],
    }


st.set_page_config(page_title="G17 Research Agent", page_icon="🔎", layout="wide")
st.title("🔎 G17 Research Agent")
st.caption("Research có bằng chứng: response, tool trace, result/error và artifact version.")

with st.sidebar:
    provider_name = st.selectbox("Provider", ["openrouter", "openai", "anthropic", "gemini"])
    max_rounds = st.slider("Max tool rounds", 1, 6, 4)
    if st.button("Bắt đầu transcript mới", use_container_width=True):
        for key in ("messages", "history", "transcript", "transcript_path"):
            st.session_state.pop(key, None)
        st.rerun()

provider, system_prompt, openai_tools, version_info = runtime(provider_name)
selected_model = getattr(provider, "default_model", None)
st.sidebar.code(version_info["artifact_version"])
st.sidebar.write(f"Model: `{selected_model}`")
st.sidebar.write(f"Tools: **{len(openai_tools)}**")

if "messages" not in st.session_state:
    st.session_state.messages = []
    st.session_state.history = []
    path, transcript = new_transcript(version_info, provider_name, selected_model)
    st.session_state.transcript_path = path
    st.session_state.transcript = transcript

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if message.get("trace"):
            with st.expander("Tool trace", expanded=False):
                for round_record in message["trace"]:
                    st.markdown(f"**Round {round_record['round']}**")
                    st.json({
                        "tool_calls": round_record.get("tool_calls", []),
                        "tool_results": round_record.get("tool_results", []),
                    })

if prompt := st.chat_input("Nhập yêu cầu research…"):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    messages = [
        {"role": "system", "content": system_prompt},
        *trim_history(st.session_state.history, 5),
        {"role": "user", "content": prompt},
    ]
    with st.chat_message("assistant"):
        with st.spinner("Đang chạy agent và tools…"):
            started_at = now_iso()
            try:
                result = run_model_tool_loop(
                    provider=provider,
                    messages=messages,
                    tools=openai_tools,
                    model=None,
                    max_tool_rounds=max_rounds,
                )
            except Exception as exc:
                result = {
                    "status": "provider_error",
                    "assistant_text": f"{type(exc).__name__}: {exc}",
                    "rounds": [],
                    "tool_events": [],
                }
            st.markdown(result["assistant_text"])
            with st.expander("Tool trace", expanded=True):
                if not result["rounds"]:
                    st.info("Không có tool call.")
                for round_record in result["rounds"]:
                    st.markdown(f"**Round {round_record['round']}**")
                    st.json({
                        "tool_calls": round_record.get("tool_calls", []),
                        "tool_results": round_record.get("tool_results", []),
                    })

    st.session_state.messages.append({
        "role": "assistant",
        "content": result["assistant_text"],
        "trace": result["rounds"],
    })
    st.session_state.history.extend([
        {"role": "user", "content": prompt},
        {"role": "assistant", "content": result["assistant_text"]},
    ])
    st.session_state.transcript["turns"].append({
        "turn_index": len(st.session_state.transcript["turns"]) + 1,
        "started_at": started_at,
        "ended_at": now_iso(),
        "user": prompt,
        **result,
    })
    write_transcript(st.session_state.transcript_path, st.session_state.transcript)

st.divider()
st.caption(f"Transcript: {st.session_state.transcript_path} · Status được lưu sau mỗi turn.")
