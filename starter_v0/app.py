from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

import streamlit as st

from chat import now_iso, run_model_tool_loop, safe_slug, today_system_message, trim_history, write_transcript
from env_loader import load_lab_env
from providers import make_provider
from tools import load_tool_declarations, to_openai_tools
from versioning import artifact_version_dict, build_artifact_version

ROOT = Path(__file__).parent
ARTIFACTS_DIR = ROOT / "artifacts"
TRANSCRIPTS_DIR = ROOT / "transcripts"
RUNS_DIR = ROOT / "runs"
load_lab_env(ROOT)

st.set_page_config(page_title="Research Agent — Day 04", layout="wide")
st.title("Research Agent — Live Chat & Trace")


@st.cache_resource(show_spinner=False)
def get_provider(name: str):
    return make_provider(name)


def load_tools():
    system_prompt_path = ARTIFACTS_DIR / "system_prompt.md"
    tools_path = ARTIFACTS_DIR / "tools.yaml"
    system_prompt = system_prompt_path.read_text(encoding="utf-8")
    declarations = load_tool_declarations(tools_path)
    openai_tools = to_openai_tools(declarations)
    return system_prompt, openai_tools, system_prompt_path, tools_path


with st.sidebar:
    st.header("Config")
    provider_name = st.selectbox("Provider", ["openrouter", "gemini", "openai", "anthropic"], index=0)
    version = st.text_input("Artifact version label", value="v3")
    model_override = st.text_input("Model override (optional)", value="")
    history_window = st.slider("History window (turn pairs)", 1, 10, 5)
    max_tool_rounds = st.slider("Max tool rounds", 1, 6, 4)

    if st.button("Reset conversation"):
        for key in ("history", "turns", "transcript", "transcript_path"):
            st.session_state.pop(key, None)
        st.rerun()

    st.divider()
    st.caption("So sánh run JSON qua các version")
    run_files = sorted(RUNS_DIR.glob("*.json")) if RUNS_DIR.exists() else []
    picked = st.multiselect("Chọn run để xem summary", [f.name for f in run_files])
    for name in picked:
        data = json.loads((RUNS_DIR / name).read_text(encoding="utf-8"))
        st.write(f"**{name}**")
        st.json(data.get("summary", {}), expanded=False)

try:
    system_prompt, openai_tools, system_prompt_path, tools_path = load_tools()
    provider = get_provider(provider_name)
except Exception as exc:
    st.error(f"Không khởi tạo được provider/tools: {type(exc).__name__}: {exc}")
    st.stop()

selected_model = model_override.strip() or getattr(provider, "default_model", None)
artifact_version = build_artifact_version(version, system_prompt_path, tools_path)

st.caption(
    f"artifact_version=`{artifact_version.artifact_version}` · "
    f"provider=`{provider_name}` · model=`{selected_model}`"
)

if "history" not in st.session_state:
    st.session_state.history = []
if "turns" not in st.session_state:
    st.session_state.turns = []
if "transcript_path" not in st.session_state:
    timestamp = datetime.now().strftime("%Y%m%dT%H%M%S%f")
    transcript_id = "_".join([safe_slug(version), safe_slug(provider_name), timestamp])
    st.session_state.transcript_path = TRANSCRIPTS_DIR / f"{transcript_id}.transcript.json"
    st.session_state.transcript = {
        "transcript_id": transcript_id,
        **artifact_version_dict(artifact_version),
        "provider": provider_name,
        "model": selected_model,
        "system_prompt": str(system_prompt_path),
        "tools": str(tools_path),
        "history_window": history_window,
        "max_tool_rounds": max_tool_rounds,
        "created_at": now_iso(),
        "updated_at": now_iso(),
        "turns": [],
    }

st.caption(f"Transcript: `{st.session_state.transcript_path.name}`")


def render_rounds(rounds: list[dict]) -> None:
    for round_ in rounds:
        with st.expander(f"Round {round_['round']} — {len(round_['tool_calls'])} tool call(s)", expanded=True):
            if not round_["tool_calls"]:
                st.write("(không gọi tool)")
                continue
            for call, event in zip(round_["tool_calls"], round_["tool_results"]):
                st.markdown(f"**{call['name']}** `{json.dumps(call['args'], ensure_ascii=False)}`")
                result = event.get("result", {})
                if isinstance(result, dict) and result.get("error"):
                    st.error(f"{result.get('error')}: {result.get('message')}")
                else:
                    st.json(result, expanded=False)


for turn in st.session_state.turns:
    with st.chat_message("user"):
        st.write(turn["user"])
    with st.chat_message("assistant"):
        st.write(turn.get("assistant_text") or "(không có phản hồi văn bản)")
        st.caption(f"status=`{turn.get('status')}`")
        render_rounds(turn.get("rounds", []))

user_text = st.chat_input("Nhập yêu cầu...")
if user_text:
    with st.chat_message("user"):
        st.write(user_text)

    messages = [
        {"role": "system", "content": system_prompt},
        today_system_message(),
        *trim_history(st.session_state.history, history_window),
        {"role": "user", "content": user_text},
    ]

    turn_record: dict = {
        "turn_index": len(st.session_state.turns) + 1,
        "started_at": now_iso(),
        "user": user_text,
        "status": "started",
        "assistant_text": None,
        "rounds": [],
        "tool_events": [],
    }

    with st.chat_message("assistant"):
        status_box = st.status("Đang xử lý...", expanded=True)
        progress_bar = status_box.progress(0, text="Khởi động...")
        log_area = status_box.container()

        def on_event(evt: dict) -> None:
            etype = evt.get("type")
            if etype == "thinking":
                r, mx = evt["round"], evt["max_rounds"]
                progress_bar.progress(min(r / mx, 1.0), text=f"Round {r}/{mx} — model đang suy nghĩ...")
                status_box.update(label=f"Đang xử lý — round {r}/{mx}...")
            elif etype == "tool_start":
                log_area.write(f"🔧 Gọi `{evt['name']}`({json.dumps(evt['args'], ensure_ascii=False)})")
                status_box.update(label=f"Đang gọi tool `{evt['name']}`...")
            elif etype == "tool_end":
                icon = "✅" if evt["ok"] else "❌"
                log_area.write(f"{icon} `{evt['name']}` hoàn tất")
            elif etype == "done":
                progress_bar.progress(1.0, text="Hoàn tất")

        try:
            result = run_model_tool_loop(
                provider=provider,
                messages=messages,
                tools=openai_tools,
                model=model_override.strip() or None,
                max_tool_rounds=max_tool_rounds,
                on_event=on_event,
            )
            turn_record.update(result)
            assistant_text = result["assistant_text"]
            st.session_state.history.append({"role": "user", "content": user_text})
            st.session_state.history.append({"role": "assistant", "content": assistant_text})
            status_box.update(label="Hoàn tất", state="complete", expanded=False)
        except Exception as exc:
            assistant_text = f"[provider_error] {type(exc).__name__}: {exc}"
            turn_record.update({"status": "provider_error", "error": f"{type(exc).__name__}: {exc}"})
            status_box.update(label="Lỗi", state="error", expanded=True)

        st.write(assistant_text)
        st.caption(f"status=`{turn_record.get('status')}`")
        render_rounds(turn_record.get("rounds", []))

    turn_record["ended_at"] = now_iso()
    st.session_state.turns.append(turn_record)
    st.session_state.transcript["turns"].append(turn_record)
    write_transcript(st.session_state.transcript_path, st.session_state.transcript)
    st.toast(f"Transcript saved: {st.session_state.transcript_path.name}")
