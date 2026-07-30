from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any

import streamlit as st

from chat import run_model_tool_loop, trim_history, write_transcript
from env_loader import load_lab_env
from providers import make_provider
from providers.demo_provider import DemoProvider
from tools import load_tool_declarations, to_openai_tools
from tools._medical_shared import reset_medical_demo_state
from versioning import artifact_version_dict, build_artifact_version


ROOT = Path(__file__).parent
ARTIFACTS_DIR = ROOT / "artifacts"
TRANSCRIPTS_DIR = Path(
    os.getenv("DAY04_TRANSCRIPTS_DIR", str(ROOT / "transcripts"))
).expanduser()
SYSTEM_PROMPT_PATH = ARTIFACTS_DIR / "system_prompt.md"
TOOLS_PATH = ARTIFACTS_DIR / "tools.yaml"
load_lab_env(ROOT)


def now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def inject_styles() -> None:
    st.markdown(
        """
        <style>
        :root {
            --medical-cyan: #38bdf8;
            --medical-blue: #2563eb;
            --medical-mint: #34d399;
            --medical-panel: rgba(15, 23, 42, 0.72);
            --medical-border: rgba(148, 163, 184, 0.18);
        }
        .stApp {
            background:
                radial-gradient(circle at 85% 0%, rgba(37, 99, 235, .14), transparent 28rem),
                radial-gradient(circle at 12% 34%, rgba(52, 211, 153, .08), transparent 24rem),
                #070b14;
        }
        .block-container {
            max-width: 1120px;
            padding-top: 2.2rem;
            padding-bottom: 7rem;
        }
        [data-testid="stSidebar"] {
            background: rgba(10, 15, 27, .96);
            border-right: 1px solid var(--medical-border);
        }
        [data-testid="stSidebar"] .block-container {
            padding-top: 2rem;
        }
        .sidebar-brand {
            margin-bottom: 1.5rem;
        }
        .sidebar-brand strong {
            display: block;
            font-size: 1.05rem;
            letter-spacing: -.01em;
        }
        .sidebar-brand span {
            color: #94a3b8;
            font-size: .82rem;
        }
        .status-line {
            display: flex;
            align-items: center;
            gap: .55rem;
            margin: .8rem 0 1.2rem;
            color: #a7f3d0;
            font-size: .84rem;
        }
        .status-dot {
            width: .55rem;
            height: .55rem;
            border-radius: 999px;
            background: var(--medical-mint);
            box-shadow: 0 0 0 .25rem rgba(52, 211, 153, .12);
        }
        .hero-card {
            position: relative;
            overflow: hidden;
            padding: 2rem 2.1rem;
            margin-bottom: 1.4rem;
            border: 1px solid rgba(56, 189, 248, .2);
            border-radius: 1.4rem;
            background:
                linear-gradient(135deg, rgba(30, 64, 175, .23), rgba(15, 23, 42, .72) 48%, rgba(6, 78, 59, .18));
            box-shadow: 0 1.25rem 4rem rgba(0, 0, 0, .22);
        }
        .hero-card::after {
            content: "";
            position: absolute;
            width: 14rem;
            height: 14rem;
            right: -5rem;
            top: -7rem;
            border-radius: 999px;
            background: rgba(56, 189, 248, .12);
            filter: blur(2px);
        }
        .hero-eyebrow {
            color: #7dd3fc;
            font-size: .76rem;
            font-weight: 700;
            letter-spacing: .14em;
            text-transform: uppercase;
        }
        .hero-card h1 {
            margin: .55rem 0 .6rem;
            font-size: clamp(2rem, 5vw, 3.25rem);
            line-height: 1.04;
            letter-spacing: -.045em;
            color: #f8fafc;
        }
        .hero-card p {
            max-width: 46rem;
            margin: 0;
            color: #b8c3d4;
            font-size: 1rem;
        }
        .hero-meta {
            display: flex;
            flex-wrap: wrap;
            gap: .55rem;
            margin-top: 1.3rem;
        }
        .hero-chip {
            padding: .38rem .68rem;
            border: 1px solid var(--medical-border);
            border-radius: 999px;
            background: rgba(15, 23, 42, .7);
            color: #cbd5e1;
            font-size: .78rem;
        }
        .scenario-card {
            padding: 1rem 1.15rem;
            margin-bottom: 1.1rem;
            border: 1px solid rgba(56, 189, 248, .16);
            border-radius: 1rem;
            background: rgba(14, 116, 144, .09);
            color: #cbd5e1;
        }
        .scenario-card strong {
            color: #7dd3fc;
        }
        [data-testid="stChatMessage"] {
            border: 1px solid var(--medical-border);
            border-radius: 1.1rem;
            background: rgba(15, 23, 42, .55);
            padding: .3rem .45rem;
            margin-bottom: .8rem;
        }
        [data-testid="stExpander"] {
            border-color: var(--medical-border);
            border-radius: .9rem;
            background: rgba(15, 23, 42, .38);
        }
        .trace-tool {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin: .35rem 0 .5rem;
            font-size: .88rem;
        }
        .trace-tool code {
            color: #7dd3fc;
        }
        .trace-ok {
            color: #6ee7b7;
            font-size: .76rem;
            font-weight: 700;
            text-transform: uppercase;
        }
        .trace-error {
            color: #fca5a5;
            font-size: .76rem;
            font-weight: 700;
            text-transform: uppercase;
        }
        .stButton > button, .stDownloadButton > button {
            border-radius: .75rem;
            border-color: rgba(56, 189, 248, .28);
        }
        [data-testid="stChatInput"] {
            border-color: rgba(56, 189, 248, .28);
            box-shadow: 0 .75rem 2.5rem rgba(0, 0, 0, .24);
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_hero(provider_name: str, tool_count: int) -> None:
    provider_label = "OpenRouter · Live API" if provider_name == "openrouter" else "Offline demo"
    st.markdown(
        f"""
        <section class="hero-card">
            <div class="hero-eyebrow">Medical scheduling copilot</div>
            <h1>Đặt lịch khám,<br>nhẹ nhàng hơn.</h1>
            <p>
                Mô tả triệu chứng để tìm đúng chuyên khoa, xem bác sĩ và lịch
                trống, sau đó xác nhận lịch hẹn ngay trong một cuộc trò chuyện.
            </p>
            <div class="hero-meta">
                <span class="hero-chip">● {provider_label}</span>
                <span class="hero-chip">{tool_count} công cụ đã kết nối</span>
                <span class="hero-chip">Có trace từng bước</span>
            </div>
        </section>
        """,
        unsafe_allow_html=True,
    )


@st.cache_data
def load_artifacts() -> tuple[str, list[dict[str, Any]], list[dict[str, Any]]]:
    system_prompt = SYSTEM_PROMPT_PATH.read_text(encoding="utf-8")
    declarations = load_tool_declarations(TOOLS_PATH)
    return system_prompt, declarations, to_openai_tools(declarations)


def init_state() -> None:
    if "history" not in st.session_state:
        st.session_state.history = []
    if "turns" not in st.session_state:
        st.session_state.turns = []
    if "demo_provider" not in st.session_state:
        st.session_state.demo_provider = DemoProvider()
    if "transcript_id" not in st.session_state:
        timestamp = datetime.now().strftime("%Y%m%dT%H%M%S%f")
        st.session_state.transcript_id = f"medical_demo_{timestamp}"


def reset_chat() -> None:
    reset_medical_demo_state()
    st.session_state.history = []
    st.session_state.turns = []
    st.session_state.demo_provider = DemoProvider()
    timestamp = datetime.now().strftime("%Y%m%dT%H%M%S%f")
    st.session_state.transcript_id = f"medical_demo_{timestamp}"


def display_trace(turn: dict[str, Any]) -> None:
    rounds = turn.get("rounds") or []
    if not rounds:
        st.caption("Lượt này model trả lời trực tiếp, không cần gọi công cụ.")
        return
    for round_record in rounds:
        calls = round_record.get("tool_calls") or []
        tool_names = ", ".join(call.get("name", "") for call in calls)
        label = f"Trace · Round {round_record.get('round')}"
        if tool_names:
            label += f" · {tool_names}"
        with st.expander(label, expanded=False):
            if turn.get("artifact_version"):
                st.caption(f"Artifact · {turn['artifact_version']}")
            if not calls:
                st.caption("Model trả lời trực tiếp, không gọi công cụ.")
            for index, call in enumerate(calls):
                events = round_record.get("tool_results") or []
                event = events[index] if index < len(events) else {}
                result = event.get("result", {})
                is_error = isinstance(result, dict) and bool(result.get("error"))
                status_class = "trace-error" if is_error else "trace-ok"
                status_label = "Lỗi" if is_error else "Hoàn tất"
                st.markdown(
                    f"""
                    <div class="trace-tool">
                        <span>Công cụ {index + 1} · <code>{call.get("name")}</code></span>
                        <span class="{status_class}">{status_label}</span>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                args_col, result_col = st.columns(2)
                with args_col:
                    st.caption("Arguments")
                    st.json(call.get("args") or {})
                with result_col:
                    st.caption("Result / error")
                    st.json(result)
                if index < len(calls) - 1:
                    st.divider()


def transcript_payload(
    *,
    version: str,
    artifact: Any,
    provider_name: str,
    model: str | None,
) -> dict[str, Any]:
    return {
        "transcript_id": st.session_state.transcript_id,
        **artifact_version_dict(artifact),
        "provider": provider_name,
        "model": model,
        "system_prompt": str(SYSTEM_PROMPT_PATH),
        "tools": str(TOOLS_PATH),
        "created_at": st.session_state.turns[0]["started_at"] if st.session_state.turns else now_iso(),
        "updated_at": now_iso(),
        "turns": st.session_state.turns,
    }

st.set_page_config(
    page_title="Medical Appointment Agent",
    page_icon="🩺",
    layout="wide",
)
inject_styles()
init_state()
system_prompt, declarations, openai_tools = load_artifacts()

with st.sidebar:
    st.markdown(
        """
        <div class="sidebar-brand">
            <strong>🩺 Medical Agent</strong>
            <span>Control center</span>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.subheader("Kết nối")
    public_demo_only = os.getenv("PUBLIC_DEMO_ONLY", "").strip().lower() in {
        "1",
        "true",
        "yes",
    }
    available_providers = (
        ["demo"]
        if public_demo_only
        else ["openrouter", "demo", "openai", "anthropic", "gemini"]
    )
    configured_default = os.getenv("DEFAULT_PROVIDER", "").strip().lower()
    if configured_default not in available_providers:
        configured_default = (
            "openrouter"
            if not public_demo_only and os.getenv("OPENROUTER_API_KEY")
            else "demo"
        )
    provider_name = st.selectbox(
        "Provider",
        available_providers,
        index=available_providers.index(configured_default),
        help="Dùng demo để chạy offline; dùng OpenRouter/API thật để lấy evidence nộp bài.",
    )
    if public_demo_only:
        st.markdown(
            '<div class="status-line"><span class="status-dot"></span>Offline demo sẵn sàng</div>',
            unsafe_allow_html=True,
        )
    elif os.getenv("OPENROUTER_API_KEY"):
        st.markdown(
            '<div class="status-line"><span class="status-dot"></span>OpenRouter API sẵn sàng</div>',
            unsafe_allow_html=True,
        )

    version = "v7-medical"
    max_tool_rounds = 6
    history_window = 5
    with st.expander("Cài đặt nâng cao", expanded=False):
        version = st.text_input("Nhãn phiên bản", value=version)
        max_tool_rounds = st.slider(
            "Số round công cụ tối đa",
            min_value=2,
            max_value=8,
            value=max_tool_rounds,
        )
        history_window = st.slider(
            "Số lượt hội thoại ghi nhớ",
            min_value=1,
            max_value=10,
            value=history_window,
        )

    if st.button("＋ Cuộc hội thoại mới", use_container_width=True):
        reset_chat()
        st.rerun()

artifact = build_artifact_version(version, SYSTEM_PROMPT_PATH, TOOLS_PATH)
selected_model: str | None
if provider_name == "demo":
    provider = st.session_state.demo_provider
    selected_model = provider.default_model
else:
    try:
        provider = make_provider(provider_name)
        selected_model = getattr(provider, "default_model", None)
    except Exception as exc:
        st.error(f"Không khởi tạo được provider: {type(exc).__name__}: {exc}")
        st.stop()

render_hero(provider_name, len(declarations))

st.markdown(
    """
    <div class="scenario-card">
        <strong>Thử ngay</strong><br>
        “Cho tôi xem bác sĩ khoa Tiêu hóa, kinh nghiệm và lịch trống gần nhất.”
        Hoặc đặt lịch: “Tôi tên Nguyễn An, hay đầy hơi và khó tiêu. Hãy đặt lịch
        ngày 2026-08-01 với bác sĩ có giờ sớm nhất.”
    </div>
    """,
    unsafe_allow_html=True,
)

with st.expander("Hành trình cải tiến qua các phiên bản", expanded=False):
    journey_columns = st.columns(3)
    journey_columns[0].metric("v5 · Baseline", "9/10")
    journey_columns[0].caption("Thiếu ưu tiên xác nhận trước booking.")
    journey_columns[1].metric("v6 · Safety", "10/10")
    journey_columns[1].caption("Sửa confirmation boundary.")
    journey_columns[2].metric("v7 · UX", "10/10")
    journey_columns[2].caption("Xem danh sách bác sĩ không còn bắt buộc ngày.")
    st.caption(
        "Evidence chi tiết nằm trong runs/, version_log.csv và transcript tải xuống."
    )

with st.expander("Thông tin phiên chạy", expanded=False):
    st.caption("Artifact version")
    st.code(artifact.artifact_version, language=None)
    session_columns = st.columns(3)
    session_columns[0].caption(f"Provider · {provider_name}")
    session_columns[1].caption(f"Model · {selected_model or 'default'}")
    session_columns[2].caption(f"Tools · {len(declarations)}")
    st.caption(f"Transcript · {st.session_state.transcript_id}")

for turn in st.session_state.turns:
    with st.chat_message("user"):
        st.write(turn["user"])
    with st.chat_message("assistant"):
        if turn.get("status") == "provider_error":
            st.error(turn.get("error", "Provider error"))
        else:
            st.write(turn.get("assistant_text") or "")
        display_trace(turn)

user_text = st.chat_input("Nhập yêu cầu đặt lịch hoặc câu hỏi cho agent...")
if user_text:
    with st.chat_message("user"):
        st.write(user_text)

    messages = [
        {"role": "system", "content": system_prompt},
        *trim_history(st.session_state.history, history_window),
        {"role": "user", "content": user_text},
    ]
    turn_record: dict[str, Any] = {
        "turn_index": len(st.session_state.turns) + 1,
        "started_at": now_iso(),
        "user": user_text,
        "status": "started",
        "assistant_text": None,
        "rounds": [],
        "tool_events": [],
        "artifact_version": artifact.artifact_version,
    }

    with st.chat_message("assistant"):
        try:
            with st.spinner("Agent đang chọn và chạy tool..."):
                result = run_model_tool_loop(
                    provider=provider,
                    messages=messages,
                    tools=openai_tools,
                    model=selected_model,
                    max_tool_rounds=max_tool_rounds,
                )
            turn_record.update(result)
            st.write(result["assistant_text"])
            display_trace(turn_record)
            st.session_state.history.append({"role": "user", "content": user_text})
            st.session_state.history.append(
                {"role": "assistant", "content": result["assistant_text"]}
            )
        except Exception as exc:
            turn_record.update(
                {
                    "status": "provider_error",
                    "error": f"{type(exc).__name__}: {exc}",
                }
            )
            st.error(turn_record["error"])

    turn_record["ended_at"] = now_iso()
    st.session_state.turns.append(turn_record)
    transcript_path = TRANSCRIPTS_DIR / f"{st.session_state.transcript_id}.transcript.json"
    write_transcript(
        transcript_path,
        transcript_payload(
            version=version,
            artifact=artifact,
            provider_name=provider_name,
            model=selected_model,
        ),
    )
    st.rerun()

if st.session_state.turns:
    transcript = transcript_payload(
        version=version,
        artifact=artifact,
        provider_name=provider_name,
        model=selected_model,
    )
    st.download_button(
        "Tải transcript JSON",
        data=json.dumps(transcript, ensure_ascii=False, indent=2, default=str),
        file_name=f"{st.session_state.transcript_id}.transcript.json",
        mime="application/json",
    )
