from __future__ import annotations

import json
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
RUNS_DIR = ROOT / "runs"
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


def load_version_evidence() -> tuple[list[dict[str, Any]], dict[str, dict[str, Any]]]:
    preferred: dict[str, Path] = {}
    for path in sorted(RUNS_DIR.glob("*_B_base_*.json")):
        payload = json.loads(path.read_text(encoding="utf-8"))
        preferred[payload["version"]] = path

    rows: list[dict[str, Any]] = []
    payloads: dict[str, dict[str, Any]] = {}
    for version in ("v0", "v1", "v2", "v3"):
        path = preferred.get(version)
        if not path:
            continue
        payload = json.loads(path.read_text(encoding="utf-8"))
        payloads[version] = payload
        summary = payload["summary"]
        rows.append({
            "version": version,
            "accuracy": summary["case_accuracy"],
            "routing": summary.get("tool_routing_accuracy"),
            "arguments": summary.get("argument_accuracy"),
            "multi-turn": summary.get("multiturn_accuracy"),
            "provider errors": summary["provider_error_cases"],
            "artifact_version": payload["artifact_version"],
            "run": path.name,
        })
    return rows, payloads


def case_evidence(payload: dict[str, Any], case_id: str) -> dict[str, Any] | None:
    return next((item for item in payload["results"] if item["id"] == case_id), None)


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

version_rows, version_payloads = load_version_evidence()
with st.expander("📊 So sánh cùng scenario qua v0–v3", expanded=False):
    st.dataframe(version_rows, use_container_width=True, hide_index=True)
    available_cases = [
        item["id"] for item in version_payloads.get("v3", {}).get("results", [])
    ]
    if available_cases:
        default_case = available_cases.index("R10_missing_handle") if "R10_missing_handle" in available_cases else 0
        selected_case = st.selectbox("Scenario", available_cases, index=default_case)
        comparison: list[dict[str, Any]] = []
        for version, payload in version_payloads.items():
            item = case_evidence(payload, selected_case)
            if not item:
                continue
            comparison.append({
                "version": version,
                "passed": item["result"]["passed"],
                "status": "PASS" if item["result"]["passed"] else "FAIL",
                "tool_calls": item["result"].get("actual_tool_calls", []),
                "mismatch": item["result"].get("observed_mismatch"),
                "artifact_version": payload["artifact_version"],
                "run": payload["run_id"] + ".json",
            })
        st.json(comparison)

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
                        "status": "tool_completed" if round_record.get("tool_calls") else "final_answer",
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
                        "status": (
                            result["status"]
                            if not round_record.get("tool_calls")
                            or round_record["round"] == result["rounds"][-1]["round"]
                            else "tool_completed"
                        ),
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
st.caption(
    f"Transcript: {st.session_state.transcript_path} · "
    f"Artifact: {version_info['artifact_version']} · Status được lưu sau mỗi turn."
)
