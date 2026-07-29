from __future__ import annotations

import csv
import html
import json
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


ROOT = Path(__file__).parent
ARTIFACTS_DIR = ROOT / "artifacts"
TRANSCRIPTS_DIR = ROOT / "transcripts"
RUNS_DIR = ROOT / "runs"
load_lab_env(ROOT)

SCENARIOS = {
    "AI news today": "Tin tức AI hôm nay có gì nổi bật?",
    "Missing account": "Tóm tắt 5 tweet mới nhất giúp mình.",
    "Source diversity": (
        "Kiểm tra độ đa dạng của các nguồn sau, yêu cầu ít nhất 3 nguồn độc lập: "
        "OpenAI https://openai.com/research/a, Anthropic "
        "https://anthropic.com/research/b, và OpenAI bản trùng "
        "https://openai.com/research/a."
    ),
}


def inject_styles() -> None:
    st.markdown(
        """
        <style>
        :root {
          --rt-bg: #06111c;
          --rt-sidebar: #081622;
          --rt-surface: #0b1b29;
          --rt-raised: #0e2232;
          --rt-border: #243746;
          --rt-text: #eef6f8;
          --rt-muted: #8fa4b3;
          --rt-mint: #76e6b6;
          --rt-coral: #ff837a;
        }
        html, body, [class*="css"] {
          font-family: Inter, ui-sans-serif, system-ui, -apple-system, "Segoe UI", sans-serif;
        }
        .stApp { background: var(--rt-bg); color: var(--rt-text); }
        [data-testid="stHeader"] { background: transparent; }
        [data-testid="stSidebar"] {
          background: var(--rt-sidebar);
          border-right: 1px solid var(--rt-border);
        }
        [data-testid="stSidebar"] > div:first-child { padding-top: 1.25rem; }
        .block-container {
          max-width: 1700px;
          padding-top: 1.1rem;
          padding-bottom: 2rem;
        }
        h1, h2, h3 { letter-spacing: -0.025em; color: var(--rt-text); }
        h1 { font-size: 1.42rem !important; font-weight: 680 !important; }
        h2 { font-size: 1.05rem !important; }
        p, label, [data-testid="stCaptionContainer"] { color: var(--rt-muted); }
        .rt-brand {
          display: flex; align-items: center; justify-content: space-between;
          border-bottom: 1px solid var(--rt-border);
          padding: 0.2rem 0 0.85rem; margin-bottom: 1rem;
        }
        .rt-brand-title { color: var(--rt-text); font-size: 1.05rem; font-weight: 700; }
        .rt-brand-meta {
          color: var(--rt-muted); font: 0.76rem/1.4 ui-monospace, SFMono-Regular, Consolas, monospace;
        }
        .rt-runline {
          color: var(--rt-muted); font: 0.76rem/1.6 ui-monospace, SFMono-Regular, Consolas, monospace;
          padding-bottom: 0.65rem;
        }
        .rt-turn {
          border: 1px solid var(--rt-border);
          border-radius: 11px;
          background: var(--rt-surface);
          padding: 0.9rem 1rem;
          margin-bottom: 0.7rem;
        }
        .rt-role {
          color: var(--rt-mint); font-size: 0.69rem; font-weight: 750;
          letter-spacing: 0.09em; text-transform: uppercase; margin-bottom: 0.35rem;
        }
        .rt-user .rt-role { color: #a8bfd0; }
        .rt-copy { color: var(--rt-text); font-size: 0.92rem; line-height: 1.58; white-space: pre-wrap; }
        .rt-status {
          display: inline-flex; align-items: center; gap: 0.4rem;
          color: var(--rt-mint); font: 0.73rem/1.4 ui-monospace, SFMono-Regular, Consolas, monospace;
        }
        .rt-status.error { color: var(--rt-coral); }
        .rt-dot {
          width: 7px; height: 7px; border-radius: 50%; background: currentColor; display: inline-block;
        }
        [data-testid="stVerticalBlockBorderWrapper"] {
          border-color: var(--rt-border) !important;
          background: var(--rt-surface);
          border-radius: 11px;
        }
        [data-testid="stExpander"] {
          border-color: var(--rt-border) !important;
          background: var(--rt-surface);
          border-radius: 10px;
        }
        [data-baseweb="tab-list"] { gap: 1.1rem; border-bottom: 1px solid var(--rt-border); }
        [data-baseweb="tab"] {
          font-size: 0.78rem; font-weight: 650; padding-left: 0; padding-right: 0;
        }
        [aria-selected="true"] { color: var(--rt-mint) !important; }
        .stButton > button, .stDownloadButton > button {
          border: 1px solid var(--rt-border);
          border-radius: 9px;
          background: var(--rt-raised);
          color: var(--rt-text);
          font-size: 0.79rem;
          font-weight: 650;
        }
        .stButton > button:hover, .stDownloadButton > button:hover {
          border-color: var(--rt-mint); color: var(--rt-mint);
        }
        div[data-testid="stFormSubmitButton"] button {
          background: var(--rt-mint); color: #052017; border-color: var(--rt-mint);
        }
        textarea, input, [data-baseweb="select"] > div {
          background: #091824 !important;
          border-color: var(--rt-border) !important;
          color: var(--rt-text) !important;
          border-radius: 9px !important;
          font-size: 0.84rem !important;
        }
        code, pre {
          font-family: ui-monospace, SFMono-Regular, Consolas, monospace !important;
          font-size: 0.75rem !important;
        }
        [data-testid="stMetricValue"] {
          color: var(--rt-text); font: 1.05rem/1.2 ui-monospace, SFMono-Regular, Consolas, monospace;
        }
        [data-testid="stDataFrame"] { border: 1px solid var(--rt-border); border-radius: 10px; }
        hr { border-color: var(--rt-border); }
        @media (max-width: 900px) {
          .block-container { padding-left: 1rem; padding-right: 1rem; }
          .rt-brand { align-items: flex-start; gap: 0.5rem; flex-direction: column; }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def initialize_state() -> None:
    defaults: dict[str, Any] = {
        "turn_records": [],
        "chat_history": [],
        "transcript": None,
        "transcript_path": None,
        "active_config": None,
        "composer": SCENARIOS["AI news today"],
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def reset_run() -> None:
    for key in ("turn_records", "chat_history"):
        st.session_state[key] = []
    st.session_state.transcript = None
    st.session_state.transcript_path = None
    st.session_state.active_config = None


def json_dump(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, indent=2, default=str)


def start_transcript(
    *,
    provider_name: str,
    model: str,
    version: str,
    artifact: Any,
    system_prompt_path: Path,
    tools_path: Path,
    history_window: int,
    max_tool_rounds: int,
) -> None:
    timestamp = datetime.now().strftime("%Y%m%dT%H%M%S%f")
    transcript_id = "_".join(
        [safe_slug(version), safe_slug(provider_name), timestamp]
    )
    path = TRANSCRIPTS_DIR / f"{transcript_id}.transcript.json"
    transcript = {
        "transcript_id": transcript_id,
        **artifact_version_dict(artifact),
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
    st.session_state.transcript = transcript
    st.session_state.transcript_path = path
    st.session_state.active_config = {
        "provider": provider_name,
        "model": model,
        "version": version,
        "artifact_version": artifact.artifact_version,
    }
    write_transcript(path, transcript)


def execute_request(
    *,
    request: str,
    provider_name: str,
    model_override: str | None,
    version: str,
    history_window: int,
    max_tool_rounds: int,
    system_prompt_path: Path,
    tools_path: Path,
) -> None:
    system_prompt = system_prompt_path.read_text(encoding="utf-8")
    declarations = load_tool_declarations(tools_path)
    tools = to_openai_tools(declarations)
    provider = make_provider(provider_name)
    selected_model = model_override or getattr(provider, "default_model", None) or ""
    artifact = build_artifact_version(version, system_prompt_path, tools_path)

    if st.session_state.transcript is None:
        start_transcript(
            provider_name=provider_name,
            model=selected_model,
            version=version,
            artifact=artifact,
            system_prompt_path=system_prompt_path,
            tools_path=tools_path,
            history_window=history_window,
            max_tool_rounds=max_tool_rounds,
        )

    turn_index = len(st.session_state.turn_records) + 1
    turn = {
        "turn_index": turn_index,
        "started_at": now_iso(),
        "user": request,
        "status": "started",
        "assistant_text": None,
        "rounds": [],
        "tool_events": [],
    }
    messages = [
        {"role": "system", "content": system_prompt},
        *trim_history(st.session_state.chat_history, history_window),
        {"role": "user", "content": request},
    ]

    try:
        result = run_model_tool_loop(
            provider=provider,
            messages=messages,
            tools=tools,
            model=model_override,
            max_tool_rounds=max_tool_rounds,
        )
        turn.update(result)
        st.session_state.chat_history.extend(
            [
                {"role": "user", "content": request},
                {"role": "assistant", "content": result["assistant_text"]},
            ]
        )
    except Exception as exc:
        turn.update(
            {
                "status": "provider_error",
                "assistant_text": "",
                "error": f"{type(exc).__name__}: {exc}",
            }
        )

    turn["ended_at"] = now_iso()
    st.session_state.turn_records.append(turn)
    st.session_state.transcript["turns"].append(turn)
    write_transcript(
        st.session_state.transcript_path,
        st.session_state.transcript,
    )


@st.cache_data(ttl=3)
def load_version_evidence() -> list[dict[str, Any]]:
    log_path = ARTIFACTS_DIR / "version_log.csv"
    if not log_path.exists():
        return []
    evidence: list[dict[str, Any]] = []
    with log_path.open("r", encoding="utf-8-sig", newline="") as file:
        for row in csv.DictReader(file):
            run_path = ROOT / row.get("run_file", "")
            if not run_path.exists():
                continue
            try:
                run = json.loads(run_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            evidence.append({"log": row, "run": run, "path": str(run_path)})
    return evidence


def render_turns() -> None:
    if not st.session_state.turn_records:
        st.markdown(
            """
            <div class="rt-turn">
              <div class="rt-role">Ready</div>
              <div class="rt-copy">Choose a saved scenario or write a request below.
              The final response and every tool round will remain visible as demo evidence.</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    for turn in st.session_state.turn_records:
        request_text = html.escape(str(turn["user"]))
        st.markdown(
            f"""
            <div class="rt-turn rt-user">
              <div class="rt-role">Request · Turn {turn["turn_index"]}</div>
              <div class="rt-copy">{request_text}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        status = turn.get("status", "unknown")
        if status == "provider_error":
            response = turn.get("error", "Unknown provider error")
            status_class = "error"
        else:
            response = turn.get("assistant_text") or "No final text returned."
            status_class = ""
        response_text = html.escape(str(response))
        safe_status = html.escape(str(status))
        st.markdown(
            f"""
            <div class="rt-turn">
              <div class="rt-role">Final response · {safe_status}</div>
              <div class="rt-copy">{response_text}</div>
              <div class="rt-status {status_class}" style="margin-top:.65rem">
                <span class="rt-dot"></span>{len(turn.get("rounds", []))} round(s) ·
                {len(turn.get("tool_events", []))} tool event(s)
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def event_status(event: dict[str, Any]) -> tuple[str, str]:
    result = event.get("result")
    if isinstance(result, dict) and result.get("error"):
        return "error", str(result["error"])
    if isinstance(result, dict) and result.get("awaiting_user"):
        return "waiting", "awaiting user"
    return "success", "completed"


def render_live_trace() -> None:
    if not st.session_state.turn_records:
        st.caption("Run a scenario to populate round-by-round evidence.")
        return
    turn = st.session_state.turn_records[-1]
    top_status = "error" if turn.get("status") == "provider_error" else "success"
    label = turn.get("status", "unknown")
    st.markdown(
        f'<div class="rt-status {"error" if top_status == "error" else ""}">'
        f'<span class="rt-dot"></span>{label} · {len(turn.get("rounds", []))} rounds</div>',
        unsafe_allow_html=True,
    )
    for round_record in turn.get("rounds", []):
        calls = round_record.get("tool_calls", [])
        with st.expander(
            f'Round {round_record.get("round", "?")} · {len(calls)} tool(s)',
            expanded=True,
        ):
            if round_record.get("assistant_text"):
                st.caption(round_record["assistant_text"])
            for index, event in enumerate(round_record.get("tool_results", []), 1):
                status, status_label = event_status(event)
                st.markdown(
                    f"**{index}. `{event.get('tool', 'unknown')}`** · "
                    f":{'red' if status == 'error' else 'green'}[{status_label}]"
                )
                st.caption("Args")
                st.code(json_dump(event.get("args", {})), language="json")
                st.caption("Result / error")
                st.code(json_dump(event.get("result", {})), language="json")
            if not calls:
                st.caption("No tool call — final response returned in this round.")


def render_version_compare() -> None:
    evidence = load_version_evidence()
    if not evidence:
        st.caption("No version evidence found in artifacts/version_log.csv.")
        return

    case_labels: dict[str, str] = {}
    for entry in evidence:
        for item in entry["run"].get("results", []):
            case_labels[item["id"]] = item.get("metadata", {}).get(
                "what_it_tests", item["id"]
            )
    if not case_labels:
        st.caption("The versioned runs contain no case-level evidence.")
        return

    case_id = st.selectbox(
        "Scenario evidence",
        sorted(case_labels),
        format_func=lambda value: f"{value} — {case_labels[value]}",
    )
    rows: list[dict[str, Any]] = []
    details: list[dict[str, Any]] = []
    for entry in evidence:
        result_item = next(
            (
                item
                for item in entry["run"].get("results", [])
                if item.get("id") == case_id
            ),
            None,
        )
        if not result_item:
            continue
        result = result_item["result"]
        calls = result.get("actual_tool_calls") or []
        rows.append(
            {
                "Version": entry["log"]["version"],
                "Accuracy": entry["log"]["metric_after"],
                "Case": "PASS" if result.get("passed") else "FAIL",
                "Actual tool": " | ".join(call.get("name", "") for call in calls)
                or "none",
                "Artifact": entry["log"]["artifact_version"],
            }
        )
        details.append(
            {
                "version": entry["log"]["version"],
                "input": result_item.get("input"),
                "expected": result_item.get("expect"),
                "actual": calls,
                "failures": result.get("failures") or [],
            }
        )
    st.dataframe(rows, hide_index=True, use_container_width=True)
    if len(details) >= 2:
        before, after = details[0], details[-1]
        left, right = st.columns(2)
        with left:
            st.caption(f'Before · {before["version"]}')
            st.code(
                json_dump(
                    {"actual": before["actual"], "failures": before["failures"]}
                ),
                language="json",
            )
        with right:
            st.caption(f'After · {after["version"]}')
            st.code(
                json_dump(
                    {"actual": after["actual"], "failures": after["failures"]}
                ),
                language="json",
            )


def render_transcript() -> None:
    transcript = st.session_state.transcript
    if not transcript:
        st.caption("A transcript is created when the first request runs.")
        return
    path = st.session_state.transcript_path
    st.markdown(
        f"""
        <div class="rt-runline">
          ID&nbsp;&nbsp; {transcript["transcript_id"]}<br>
          Artifact&nbsp;&nbsp; {transcript["artifact_version"]}<br>
          Provider&nbsp;&nbsp; {transcript["provider"]}<br>
          Model&nbsp;&nbsp; {transcript["model"]}<br>
          Saved&nbsp;&nbsp; {path}
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.download_button(
        "Download transcript JSON",
        data=json_dump(transcript),
        file_name=Path(path).name,
        mime="application/json",
        use_container_width=True,
    )
    with st.expander("Raw transcript"):
        st.code(json_dump(transcript), language="json")


def main() -> None:
    st.set_page_config(
        page_title="Research Trace Studio",
        page_icon="R",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    inject_styles()
    initialize_state()

    with st.sidebar:
        st.markdown("## Run scenario")
        provider_name = st.selectbox(
            "Provider", ["openrouter", "openai", "anthropic", "gemini"]
        )
        model_text = st.text_input(
            "Model override", value="", placeholder="Use provider default"
        )
        version = st.text_input("Artifact label", value="v4")
        history_window = st.number_input(
            "History window", min_value=1, max_value=20, value=5
        )
        max_tool_rounds = st.number_input(
            "Max tool rounds", min_value=1, max_value=8, value=4
        )
        if st.button("New run", use_container_width=True):
            reset_run()
            st.rerun()

        st.divider()
        st.markdown("### Saved demo scenarios")
        for name, prompt in SCENARIOS.items():
            if st.button(name, key=f"scenario_{name}", use_container_width=True):
                st.session_state.composer = prompt
                st.rerun()
            st.caption(prompt)

    system_prompt_path = ARTIFACTS_DIR / "system_prompt.md"
    tools_path = ARTIFACTS_DIR / "tools.yaml"
    artifact = build_artifact_version(
        version, system_prompt_path, tools_path
    )
    transcript = st.session_state.transcript
    transcript_id = transcript["transcript_id"] if transcript else "not started"

    st.markdown(
        f"""
        <div class="rt-brand">
          <div class="rt-brand-title">Research Trace Studio</div>
          <div class="rt-brand-meta">
            Provider&nbsp; {provider_name} &nbsp;&nbsp; Artifact&nbsp; {artifact.artifact_version}
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    conversation_col, evidence_col = st.columns([1.5, 1], gap="large")
    with conversation_col:
        st.markdown(
            f'<div class="rt-runline">Run&nbsp; {transcript_id} &nbsp;·&nbsp; '
            f'{len(st.session_state.turn_records)} turn(s) &nbsp;·&nbsp; '
            f'Artifact&nbsp; {artifact.artifact_version}</div>',
            unsafe_allow_html=True,
        )
        render_turns()
        st.markdown("### Your request")
        with st.form("request_form", clear_on_submit=False):
            request = st.text_area(
                "Request",
                key="composer",
                height=110,
                label_visibility="collapsed",
                placeholder="Ask the research agent…",
            )
            submitted = st.form_submit_button(
                "Run scenario", use_container_width=True
            )
        if submitted:
            if not request.strip():
                st.warning("Enter a request before running the scenario.")
            elif st.session_state.active_config and (
                st.session_state.active_config["artifact_version"]
                != artifact.artifact_version
                or st.session_state.active_config["provider"] != provider_name
                or (
                    model_text.strip()
                    and st.session_state.active_config["model"] != model_text.strip()
                )
            ):
                st.warning(
                    "This transcript belongs to another artifact. Start a New run "
                    "before changing version or prompt/tool files."
                )
            else:
                with st.spinner("Running model and collecting trace evidence…"):
                    execute_request(
                        request=request.strip(),
                        provider_name=provider_name,
                        model_override=model_text.strip() or None,
                        version=version,
                        history_window=int(history_window),
                        max_tool_rounds=int(max_tool_rounds),
                        system_prompt_path=system_prompt_path,
                        tools_path=tools_path,
                    )
                st.rerun()

    with evidence_col:
        trace_tab, compare_tab, transcript_tab = st.tabs(
            ["Live Trace", "Version Compare", "Transcript"]
        )
        with trace_tab:
            render_live_trace()
        with compare_tab:
            render_version_compare()
        with transcript_tab:
            render_transcript()


if __name__ == "__main__":
    main()
