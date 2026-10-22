from __future__ import annotations

from pathlib import Path

import streamlit as st

from chat import now_iso, run_model_tool_loop, safe_slug, trim_history, write_transcript
from env_loader import load_lab_env
from providers import make_provider
from tools import load_tool_declarations, to_openai_tools
from versioning import artifact_version_dict, build_artifact_version

ROOT = Path(__file__).parent
ARTIFACTS_DIR = ROOT / "artifacts"
HISTORY_DIR = ARTIFACTS_DIR / "prompt_history"


def available_artifact_versions() -> list[str]:
    """Version có ĐỦ cả snapshot prompt và tools thì mới chạy lại được."""
    prompts = {p.name.split(".")[1] for p in HISTORY_DIR.glob("system_prompt.*.md")}
    tools = {p.name.split(".")[1] for p in HISTORY_DIR.glob("tools.*.yaml")}
    return sorted(prompts & tools)


def missing_artifact_versions() -> list[str]:
    """Version có tools nhưng thiếu prompt (hoặc ngược lại) — không chạy lại được."""
    prompts = {p.name.split(".")[1] for p in HISTORY_DIR.glob("system_prompt.*.md")}
    tools = {p.name.split(".")[1] for p in HISTORY_DIR.glob("tools.*.yaml")}
    return sorted(prompts ^ tools)


def artifact_paths(choice: str) -> tuple[Path, Path]:
    if choice == "live":
        return ARTIFACTS_DIR / "system_prompt.md", ARTIFACTS_DIR / "tools.yaml"
    return HISTORY_DIR / f"system_prompt.{choice}.md", HISTORY_DIR / f"tools.{choice}.yaml"
TRANSCRIPTS_DIR = ROOT / "transcripts"
load_lab_env(ROOT)

st.set_page_config(page_title="Research Agent", page_icon="🔎", layout="wide", initial_sidebar_state="expanded")

STATUS_META = {
    "answered": ("💬", "Answered", "green"),
    "waiting_for_user": ("⏸️", "Waiting for you", "orange"),
    "max_tool_rounds": ("⚠️", "Max rounds reached", "yellow"),
    "provider_error": ("❌", "Provider error", "red"),
    "started": ("⏳", "Running", "blue"),
}

PROVIDER_ICONS = {
    "openrouter": "🧭",
    "openai": "🟢",
    "anthropic": "🟣",
    "gemini": "🔷",
}

SAMPLE_PROMPTS = [
    "Tìm 5 bài đăng gần đây nhất của một tài khoản nổi bật",
    "Tóm tắt nội dung của một bài báo từ URL",
    "Tìm kiếm thông tin mới nhất về một chủ đề và làm digest",
]

st.markdown(
    """
    <style>
    .block-container { padding-top: 2rem; }
    div[data-testid="stMetric"] {
        background: var(--secondary-background-color);
        border-radius: 0.75rem;
        padding: 0.75rem 1rem;
        border: 1px solid rgba(128, 128, 128, 0.15);
    }
    div[data-testid="stChatMessage"] {
        border-radius: 1rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

with st.sidebar:
    st.header("⚙️ Config")
    with st.container(border=True):
        provider_name = st.selectbox(
            "Provider",
            ["openrouter", "openai", "anthropic", "gemini"],
            format_func=lambda p: f"{PROVIDER_ICONS.get(p, '🔌')} {p}",
        )
        artifact_choice = st.selectbox(
            "Artifact",
            ["live"] + available_artifact_versions(),
            format_func=lambda v: "📄 live (artifacts/)" if v == "live" else f"🕓 {v} (snapshot)",
            help=(
                "Chọn snapshot cũ trong artifacts/prompt_history/ để chạy lại cùng một "
                "scenario trên prompt/tool cũ. Chỉ hiện version có ĐỦ cả system_prompt và tools."
            ),
        )
        version = st.text_input(
            "Version label",
            value="v0" if artifact_choice == "live" else artifact_choice,
            help="Nhãn artifact version ghi vào transcript, vd v0/v1/v2/v3",
        )
        history_window = st.slider("History window (turns)", min_value=0, max_value=20, value=5)
        max_tool_rounds = st.slider("Max tool rounds", min_value=1, max_value=10, value=4)
        start_new = st.button("🔄 Apply / restart session", type="primary", use_container_width=True)

    missing = missing_artifact_versions()
    if missing:
        st.caption(f"⚠️ Không có snapshot: {', '.join(missing)} — xem `artifacts/prompt_history/README.md`")

    st.divider()
    st.caption("Chạy `streamlit run app.py`, mở http://localhost:8501")

if "session_key" not in st.session_state or start_new:
    system_prompt_path, tools_path = artifact_paths(artifact_choice)

    system_prompt = system_prompt_path.read_text(encoding="utf-8")
    tool_declarations = load_tool_declarations(tools_path)
    openai_tools = to_openai_tools(tool_declarations)
    provider = make_provider(provider_name)
    selected_model = getattr(provider, "default_model", None)
    artifact_version = build_artifact_version(version, system_prompt_path, tools_path)

    timestamp = now_iso().replace(":", "").replace("-", "")
    transcript_id = "_".join([safe_slug(version), safe_slug(provider_name), timestamp])
    transcript_path = TRANSCRIPTS_DIR / f"{transcript_id}.transcript.json"
    transcript = {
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

    st.session_state.session_key = transcript_id
    st.session_state.system_prompt = system_prompt
    st.session_state.openai_tools = openai_tools
    st.session_state.provider = provider
    st.session_state.selected_model = selected_model
    st.session_state.artifact_version = artifact_version
    st.session_state.transcript_path = transcript_path
    st.session_state.transcript = transcript
    st.session_state.history = []
    st.session_state.turn_index = 0
    st.session_state.awaiting_clarification = False

with st.sidebar:
    with st.expander(f"🧰 Tools available ({len(st.session_state.openai_tools)})"):
        for item in st.session_state.openai_tools:
            fn = item["function"]
            st.markdown(f"**{fn['name']}**")
            st.caption(fn.get("description") or "—")

    with st.expander("🪪 Session info"):
        st.code(st.session_state.transcript_path.name, language="text")
        st.caption(f"prompt_hash: `{st.session_state.artifact_version.prompt_hash[:16]}`")
        st.caption(f"tools_hash: `{st.session_state.artifact_version.tools_hash[:16]}`")


def render_tool_trace(rounds: list[dict]) -> None:
    for round_record in rounds:
        for event in round_record.get("tool_results", []):
            is_error = bool(isinstance(event["result"], dict) and event["result"].get("error"))
            with st.expander(f"round {round_record['round']} · 🔧 {event['tool']}", expanded=is_error):
                st.badge("error" if is_error else "ok", color="red" if is_error else "green")
                col_args, col_result = st.columns(2)
                with col_args:
                    st.caption("Arguments")
                    st.json(event["args"])
                with col_result:
                    st.caption("Result")
                    st.json(event["result"])


def render_turn(turn: dict) -> None:
    with st.chat_message("user", avatar="🧑‍💻"):
        st.write(turn["user"])
    with st.chat_message("assistant", avatar="🤖"):
        status = turn.get("status", "answered")
        icon, label, color = STATUS_META.get(status, ("💬", status, "gray"))
        st.badge(label, icon=icon, color=color)
        text = turn.get("assistant_text") or turn.get("error") or ""
        st.write(text)
        render_tool_trace(turn.get("rounds", []))


st.title("🔎 Research Agent")
st.caption("Agent nghiên cứu: chọn tool, chạy thật, lưu log — hỏi trực tiếp bên dưới.")

m1, m2, m3, m4 = st.columns(4)
m1.metric("Artifact version", st.session_state.artifact_version.artifact_version)
m2.metric("Model", st.session_state.selected_model or "—")
m3.metric("Prompt hash", st.session_state.artifact_version.prompt_hash[:10])
m4.metric("Tools hash", st.session_state.artifact_version.tools_hash[:10])

st.divider()

turns = st.session_state.transcript["turns"]

if not turns:
    with st.container(border=True):
        st.markdown("#### 👋 Bắt đầu bằng một câu hỏi")
        st.caption("Chưa có lượt chat nào trong session này. Thử một trong các gợi ý bên dưới:")
        cols = st.columns(len(SAMPLE_PROMPTS))
        for col, sample in zip(cols, SAMPLE_PROMPTS):
            with col:
                if st.button(sample, use_container_width=True, key=f"sample_{sample}"):
                    st.session_state.pending_prompt = sample
                    st.rerun()
else:
    for turn in turns:
        render_turn(turn)

if st.session_state.awaiting_clarification:
    st.info("⏸️ Agent đang chờ bạn trả lời câu hỏi ở lượt trên trước khi tiếp tục.")

user_text = st.chat_input("Ask the research agent...")
if not user_text and "pending_prompt" in st.session_state:
    user_text = st.session_state.pop("pending_prompt")

if user_text:
    messages = [
        {"role": "system", "content": st.session_state.system_prompt},
        *trim_history(st.session_state.history, history_window),
        {"role": "user", "content": user_text},
    ]

    st.session_state.turn_index += 1
    turn_record = {
        "turn_index": st.session_state.turn_index,
        "started_at": now_iso(),
        "user": user_text,
        "status": "started",
        "assistant_text": None,
        "rounds": [],
        "tool_events": [],
    }

    try:
        with st.spinner("Running tool loop..."):
            result = run_model_tool_loop(
                provider=st.session_state.provider,
                messages=messages,
                tools=st.session_state.openai_tools,
                model=None,
                max_tool_rounds=max_tool_rounds,
            )
        turn_record.update(result)
        assistant_text = result["assistant_text"]
        st.session_state.history.append({"role": "user", "content": user_text})
        st.session_state.history.append({"role": "assistant", "content": assistant_text})
        # A "waiting_for_user" status means the agent (via `clarify`) paused for a reply.
        # The next chat_input is that reply — regular history already carries it forward,
        # so we only need this flag to keep the banner visible across reruns.
        st.session_state.awaiting_clarification = result["status"] == "waiting_for_user"
    except Exception as exc:
        error_text = f"{type(exc).__name__}: {exc}"
        turn_record.update({"status": "provider_error", "error": error_text})
        st.session_state.awaiting_clarification = False

    turn_record["ended_at"] = now_iso()
    st.session_state.transcript["turns"].append(turn_record)
    write_transcript(st.session_state.transcript_path, st.session_state.transcript)
    st.rerun()
