from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any

import streamlit as st

from chat import (
    now_iso,
    run_model_tool_loop,
    safe_slug,
    trim_history,
    write_transcript,
)
from env_loader import load_lab_env
from providers import make_provider
from tools import load_tool_declarations, to_openai_tools
from versioning import artifact_version_dict, build_artifact_version


ROOT = Path(__file__).resolve().parent
ARTIFACTS_DIR = ROOT / "artifacts"
RUNS_DIR = ROOT / "runs"
TRANSCRIPTS_DIR = ROOT / "transcripts"
SYSTEM_PROMPT_PATH = ARTIFACTS_DIR / "system_prompt.md"
TOOLS_PATH = ARTIFACTS_DIR / "tools.yaml"
VERSION_LOG_PATH = ARTIFACTS_DIR / "version_log.csv"

PROVIDER_KEYS = {
    "openrouter": "OPENROUTER_API_KEY",
    "openai": "OPENAI_API_KEY",
    "anthropic": "ANTHROPIC_API_KEY",
    "gemini": "GEMINI_API_KEY",
}

DEMO_PROMPTS = [
    "Tin tức AI hôm nay có gì nổi bật?",
    "Lấy 5 tweet mới nhất của Sam Altman.",
    "Tóm tắt bài viết này giúp mình.",
    "Tìm trên web tin robotics tuần này và tìm thêm tweet về robotics.",
]

load_lab_env(ROOT)

st.set_page_config(
    page_title="Research Agent Workbench",
    page_icon="🔎",
    layout="wide",
)


def init_state() -> None:
    defaults: dict[str, Any] = {
        "chat_history": [],
        "transcript": None,
        "transcript_path": None,
        "selected_demo": None,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def reset_conversation() -> None:
    st.session_state.chat_history = []
    st.session_state.transcript = None
    st.session_state.transcript_path = None
    st.session_state.selected_demo = None


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def json_preview(value: Any, *, limit: int = 12_000) -> str:
    text = json.dumps(value, ensure_ascii=False, indent=2, default=str)
    if len(text) <= limit:
        return text
    return text[:limit] + "\n...<truncated>"


def load_json_files(directory: Path, pattern: str) -> list[tuple[Path, dict[str, Any]]]:
    loaded: list[tuple[Path, dict[str, Any]]] = []
    if not directory.exists():
        return loaded
    for path in sorted(directory.glob(pattern), reverse=True):
        try:
            loaded.append((path, read_json(path)))
        except (OSError, ValueError):
            continue
    return loaded


def tool_result_label(event: dict[str, Any]) -> str:
    result = event.get("result")
    if isinstance(result, dict):
        if result.get("error"):
            return f"Error: {result['error']}"
        if result.get("awaiting_user"):
            return "Waiting for user"
        items = result.get("items")
        if isinstance(items, list):
            return f"Completed · {len(items)} item(s)"
        if result.get("sent"):
            return "Sent"
    return "Completed"


def render_trace(turn: dict[str, Any], *, key_prefix: str) -> None:
    status = turn.get("status", "unknown")
    status_icons = {
        "answered": "✅",
        "waiting_for_user": "🟡",
        "max_tool_rounds": "⚠️",
        "provider_error": "🔴",
    }
    st.caption(f"{status_icons.get(status, '•')} Status: `{status}`")

    rounds = turn.get("rounds") or []
    if not rounds:
        if turn.get("error"):
            st.error(turn["error"])
        else:
            st.info("Lượt này không có tool trace.")
        return

    for round_item in rounds:
        round_number = round_item.get("round", "?")
        calls = round_item.get("tool_calls") or []
        label = f"Round {round_number} · {len(calls)} tool call(s)"
        with st.expander(label, expanded=round_number == len(rounds)):
            if round_item.get("assistant_text"):
                st.caption("Assistant planning")
                st.write(round_item["assistant_text"])

            results = round_item.get("tool_results") or []
            for index, call in enumerate(calls):
                name = call.get("name", "unknown")
                event = results[index] if index < len(results) else {}
                st.markdown(f"**🔧 `{name}` — {tool_result_label(event)}**")
                args_col, result_col = st.columns(2)
                with args_col:
                    st.caption("Arguments")
                    st.code(json_preview(call.get("args", {})), language="json")
                with result_col:
                    st.caption("Result")
                    st.code(json_preview(event.get("result", {})), language="json")


def current_artifact(version_label: str):
    return build_artifact_version(version_label, SYSTEM_PROMPT_PATH, TOOLS_PATH)


def create_transcript(
    *,
    provider_name: str,
    model_name: str | None,
    version_label: str,
    history_window: int,
    max_tool_rounds: int,
) -> tuple[dict[str, Any], Path]:
    artifact = current_artifact(version_label)
    timestamp = datetime.now().strftime("%Y%m%dT%H%M%S%f")
    transcript_id = "_".join(
        [safe_slug(version_label), safe_slug(provider_name), timestamp]
    )
    path = TRANSCRIPTS_DIR / f"{transcript_id}.transcript.json"
    transcript = {
        "transcript_id": transcript_id,
        **artifact_version_dict(artifact),
        "provider": provider_name,
        "model": model_name,
        "system_prompt": str(SYSTEM_PROMPT_PATH),
        "tools": str(TOOLS_PATH),
        "history_window": history_window,
        "max_tool_rounds": max_tool_rounds,
        "created_at": now_iso(),
        "updated_at": now_iso(),
        "turns": [],
    }
    write_transcript(path, transcript)
    return transcript, path


def run_user_turn(
    *,
    user_text: str,
    provider_name: str,
    model_override: str,
    version_label: str,
    history_window: int,
    max_tool_rounds: int,
) -> None:
    system_prompt = SYSTEM_PROMPT_PATH.read_text(encoding="utf-8")
    declarations = load_tool_declarations(TOOLS_PATH)
    tools = to_openai_tools(declarations)
    provider = make_provider(provider_name)
    model_name = model_override.strip() or getattr(provider, "default_model", None)
    artifact = current_artifact(version_label)

    transcript = st.session_state.transcript
    transcript_path = st.session_state.transcript_path
    if transcript and transcript.get("artifact_version") != artifact.artifact_version:
        raise RuntimeError(
            "Prompt hoặc tools đã thay đổi trong phiên hiện tại. "
            "Hãy bấm “Cuộc trò chuyện mới” để transcript không trộn artifact version."
        )
    if transcript is None:
        transcript, transcript_path = create_transcript(
            provider_name=provider_name,
            model_name=model_name,
            version_label=version_label,
            history_window=history_window,
            max_tool_rounds=max_tool_rounds,
        )
        st.session_state.transcript = transcript
        st.session_state.transcript_path = transcript_path

    messages = [
        {"role": "system", "content": system_prompt},
        *trim_history(st.session_state.chat_history, history_window),
        {"role": "user", "content": user_text},
    ]
    turn_record: dict[str, Any] = {
        "turn_index": len(transcript["turns"]) + 1,
        "started_at": now_iso(),
        "user": user_text,
        "status": "started",
        "assistant_text": None,
        "rounds": [],
        "tool_events": [],
    }

    try:
        result = run_model_tool_loop(
            provider=provider,
            messages=messages,
            tools=tools,
            model=model_override.strip() or None,
            max_tool_rounds=max_tool_rounds,
        )
        turn_record.update(result)
        assistant_text = result["assistant_text"]
        st.session_state.chat_history.extend(
            [
                {"role": "user", "content": user_text},
                {"role": "assistant", "content": assistant_text},
            ]
        )
    except Exception as exc:
        turn_record.update(
            {
                "status": "provider_error",
                "assistant_text": "Không thể hoàn thành lượt này.",
                "error": f"{type(exc).__name__}: {exc}",
            }
        )

    turn_record["ended_at"] = now_iso()
    transcript["turns"].append(turn_record)
    write_transcript(transcript_path, transcript)


def render_summary(summary: dict[str, Any]) -> None:
    columns = st.columns(4)
    metrics = [
        ("Case accuracy", "case_accuracy"),
        ("Routing accuracy", "tool_routing_accuracy"),
        ("Argument accuracy", "argument_accuracy"),
        ("Multiturn accuracy", "multiturn_accuracy"),
    ]
    for column, (label, key) in zip(columns, metrics):
        value = summary.get(key)
        display = "—" if value is None else f"{float(value) * 100:.1f}%"
        column.metric(label, display)
    st.caption(
        "Measured: "
        f"{summary.get('measured_cases', '—')}/{summary.get('total_cases', '—')} · "
        f"Provider errors: {summary.get('provider_error_cases', '—')}"
    )


def run_label(item: tuple[Path, dict[str, Any]]) -> str:
    path, payload = item
    return (
        f"{payload.get('version', '?')} · {payload.get('suite', '?')} · "
        f"{payload.get('provider', '?')} · {path.name}"
    )


def result_by_id(payload: dict[str, Any], case_id: str) -> dict[str, Any] | None:
    return next(
        (item for item in payload.get("results", []) if item.get("id") == case_id),
        None,
    )


def render_case_result(case: dict[str, Any] | None) -> None:
    if not case:
        st.info("Case không có trong run này.")
        return
    result = case.get("result", {})
    st.markdown(f"**{'PASS' if result.get('passed') else 'FAIL'} · `{case.get('id')}`**")
    st.caption(
        f"Mismatch: {result.get('observed_mismatch') or 'none'} · "
        f"Failure type: {result.get('failure_type') or 'none'}"
    )
    st.markdown("**Expected**")
    st.code(json_preview(case.get("expect", {})), language="json")
    st.markdown("**Actual tool calls**")
    st.code(json_preview(result.get("actual_tool_calls", [])), language="json")
    if result.get("failures"):
        st.error("\n".join(result["failures"]))


init_state()

with st.sidebar:
    st.header("Run configuration")
    provider_name = st.selectbox(
        "Provider",
        ["openrouter", "openai", "anthropic", "gemini"],
        disabled=bool(st.session_state.transcript),
    )
    model_override = st.text_input(
        "Model override",
        placeholder="Để trống để dùng model mặc định",
        disabled=bool(st.session_state.transcript),
    )
    version_label = st.text_input(
        "Artifact version",
        value="v0",
        disabled=bool(st.session_state.transcript),
    ).strip() or "v0"
    history_window = st.slider(
        "History window",
        1,
        10,
        5,
        disabled=bool(st.session_state.transcript),
    )
    max_tool_rounds = st.slider(
        "Max tool rounds",
        1,
        8,
        4,
        disabled=bool(st.session_state.transcript),
    )

    provider_key = PROVIDER_KEYS[provider_name]
    if os.getenv(provider_key):
        st.success(f"{provider_key}: available")
    else:
        st.warning(f"{provider_key}: missing")

    if st.button("Cuộc trò chuyện mới", use_container_width=True):
        reset_conversation()
        st.rerun()

artifact = current_artifact(version_label)
declarations = load_tool_declarations(TOOLS_PATH)

st.title("🔎 Research Agent Workbench")
st.caption(
    f"`{artifact.artifact_version}` · {len(declarations)} declared tools · "
    "Chat, trace và evidence trong cùng một giao diện"
)

playground_tab, compare_tab, evidence_tab, setup_tab = st.tabs(
    ["Playground", "Compare versions", "Eval evidence", "Setup"]
)

with playground_tab:
    st.subheader("Agent playground")
    st.caption("Chọn một scenario mẫu hoặc nhập yêu cầu riêng ở cuối trang.")

    demo_columns = st.columns(2)
    for index, demo in enumerate(DEMO_PROMPTS):
        if demo_columns[index % 2].button(
            demo,
            key=f"demo_{index}",
            use_container_width=True,
        ):
            st.session_state.selected_demo = demo

    chat_column, trace_column = st.columns([1.05, 0.95], gap="large")
    turns = (st.session_state.transcript or {}).get("turns", [])

    with chat_column:
        st.markdown("#### Conversation")
        if not turns:
            st.info("Chưa có lượt chat. API chỉ được gọi sau khi bạn gửi yêu cầu.")
        for turn in turns:
            with st.chat_message("user"):
                st.write(turn.get("user", ""))
            with st.chat_message("assistant"):
                st.write(turn.get("assistant_text") or "")
                if turn.get("error"):
                    st.error(turn["error"])

    with trace_column:
        st.markdown("#### Execution trace")
        if turns:
            selected_turn = st.selectbox(
                "Turn",
                range(len(turns), 0, -1),
                format_func=lambda value: f"Turn {value}: {turns[value - 1].get('user', '')[:45]}",
            )
            render_trace(turns[selected_turn - 1], key_prefix=f"turn_{selected_turn}")
            if st.session_state.transcript_path:
                st.caption(f"Transcript: `{Path(st.session_state.transcript_path).name}`")
        else:
            st.info("Tool name, arguments, result và error sẽ xuất hiện tại đây.")

    prompt = st.chat_input("Nhập yêu cầu cho research agent…")
    queued_prompt = st.session_state.pop("selected_demo", None)
    user_text = queued_prompt or prompt
    if user_text:
        try:
            with st.spinner("Agent đang xử lý và ghi tool trace…"):
                run_user_turn(
                    user_text=user_text,
                    provider_name=provider_name,
                    model_override=model_override,
                    version_label=version_label,
                    history_window=history_window,
                    max_tool_rounds=max_tool_rounds,
                )
            st.rerun()
        except Exception as exc:
            st.error(f"Không thể bắt đầu lượt chạy: {type(exc).__name__}: {exc}")

with compare_tab:
    st.subheader("Compare versions")
    run_files = load_json_files(RUNS_DIR, "*.json")
    if len(run_files) < 2:
        st.info(
            "Cần ít nhất hai file trong `runs/` để so sánh. "
            "Sau khi chạy v0 và một version mới, tab này sẽ tự cập nhật."
        )
    else:
        left_run = st.selectbox(
            "Run A",
            run_files,
            format_func=run_label,
            index=len(run_files) - 1,
            key="compare_a",
        )
        right_run = st.selectbox(
            "Run B",
            run_files,
            format_func=run_label,
            index=0,
            key="compare_b",
        )
        left_payload, right_payload = left_run[1], right_run[1]
        left_column, right_column = st.columns(2)
        with left_column:
            st.markdown(f"#### {left_payload.get('version', 'Run A')}")
            render_summary(left_payload.get("summary", {}))
        with right_column:
            st.markdown(f"#### {right_payload.get('version', 'Run B')}")
            render_summary(right_payload.get("summary", {}))

        left_ids = {item.get("id") for item in left_payload.get("results", [])}
        right_ids = {item.get("id") for item in right_payload.get("results", [])}
        common_ids = sorted(case_id for case_id in left_ids & right_ids if case_id)
        if common_ids:
            case_id = st.selectbox("Compare one scenario", common_ids)
            left_column, right_column = st.columns(2)
            with left_column:
                render_case_result(result_by_id(left_payload, case_id))
            with right_column:
                render_case_result(result_by_id(right_payload, case_id))
        else:
            st.warning("Hai run không có case ID chung.")

with evidence_tab:
    st.subheader("Eval evidence")
    run_files = load_json_files(RUNS_DIR, "*.json")
    if not run_files:
        st.info("Chưa có run JSON. Hãy chạy baseline v0 trước.")
    else:
        selected_run = st.selectbox(
            "Run",
            run_files,
            format_func=run_label,
            key="evidence_run",
        )
        payload = selected_run[1]
        render_summary(payload.get("summary", {}))

        rows = []
        for item in payload.get("results", []):
            result = item.get("result", {})
            rows.append(
                {
                    "Case": item.get("id"),
                    "Type": "multi" if item.get("is_multiturn") else "single",
                    "Result": "PASS" if result.get("passed") else "FAIL",
                    "Mismatch": result.get("observed_mismatch"),
                    "Failure": result.get("failure_type"),
                }
            )
        st.dataframe(rows, use_container_width=True, hide_index=True)

        failed = [
            item for item in payload.get("results", [])
            if not item.get("result", {}).get("passed")
        ]
        if failed:
            selected_failure = st.selectbox(
                "Inspect a failed case",
                failed,
                format_func=lambda item: item.get("id", "unknown"),
            )
            render_case_result(selected_failure)

    st.divider()
    st.markdown("#### Saved transcripts")
    transcript_files = load_json_files(TRANSCRIPTS_DIR, "*.transcript.json")
    if not transcript_files:
        st.caption("Chưa có transcript.")
    else:
        selected_transcript = st.selectbox(
            "Transcript",
            transcript_files,
            format_func=lambda item: (
                f"{item[1].get('artifact_version', '?')} · "
                f"{len(item[1].get('turns', []))} turn(s) · {item[0].name}"
            ),
        )
        transcript_payload = selected_transcript[1]
        st.caption(
            f"Provider: `{transcript_payload.get('provider', '?')}` · "
            f"Model: `{transcript_payload.get('model', '?')}`"
        )
        for turn in transcript_payload.get("turns", []):
            with st.expander(
                f"Turn {turn.get('turn_index', '?')}: {turn.get('user', '')[:70]}"
            ):
                st.write(turn.get("assistant_text", ""))
                render_trace(
                    turn,
                    key_prefix=f"saved_{selected_transcript[0].stem}_{turn.get('turn_index')}",
                )

with setup_tab:
    st.subheader("Project readiness")
    key_rows = [
        {"Capability": "Model provider", "Variable": PROVIDER_KEYS[provider_name]},
        {"Capability": "Web lookup", "Variable": "TAVILY_API_KEY"},
        {"Capability": "URL reading", "Variable": "FIRECRAWL_API_KEY"},
        {"Capability": "Twitter tools", "Variable": "RAPIDAPI_KEY"},
    ]
    for row in key_rows:
        row["Status"] = "Available" if os.getenv(row["Variable"]) else "Missing"
    st.dataframe(key_rows, use_container_width=True, hide_index=True)

    st.markdown("#### Current artifact")
    st.code(
        json_preview(
            {
                **artifact_version_dict(artifact),
                "declared_tools": [item["name"] for item in declarations],
            }
        ),
        language="json",
    )
    st.markdown("#### Run locally")
    st.code("python -m streamlit run app.py", language="powershell")
    st.caption(
        "Điền key trong `.env`, chạy provider preflight, sau đó mới gửi prompt "
        "để tránh tạo transcript lỗi."
    )
