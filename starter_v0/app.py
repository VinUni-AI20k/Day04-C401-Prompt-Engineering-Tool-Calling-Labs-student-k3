from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

import streamlit as st

from chat import json_text, run_model_tool_loop, safe_slug, trim_history, write_transcript
from env_loader import load_lab_env
from providers import make_provider
from tools import load_tool_declarations, to_openai_tools
from versioning import artifact_version_dict, build_artifact_version


ROOT = Path(__file__).parent
ARTIFACTS_DIR = ROOT / "artifacts"
SNAPSHOTS_DIR = ARTIFACTS_DIR / "version_snapshots"
TRANSCRIPTS_DIR = ROOT / "transcripts"

load_lab_env(ROOT)


VERSION_PRESETS: dict[str, dict[str, str]] = {
    "v0": {
        "title": "Baseline ban đầu",
        "prompt": "artifacts/version_snapshots/v0/system_prompt.md",
        "tools": "artifacts/version_snapshots/v0/tools.yaml",
        "changed": "Prompt gốc và mô tả tool còn mơ hồ.",
        "hypothesis": "Baseline có thể đoán khi thiếu thông tin, gọi tool không cần thiết, hoặc bỏ qua bước xác nhận trước khi gửi.",
        "observe": "Thử câu thiếu account hoặc yêu cầu gửi Telegram. Quan sát trace để thấy agent đoán args hoặc xử lý thiếu an toàn.",
    },
    "v1": {
        "title": "Thêm guardrail cho prompt",
        "prompt": "artifacts/version_snapshots/v1/system_prompt.md",
        "tools": "artifacts/version_snapshots/v0/tools.yaml",
        "changed": "Chỉ sửa prompt: thêm luật hỏi lại khi thiếu thông tin, ngoài phạm vi, multi-turn và xác nhận trước khi gửi.",
        "hypothesis": "Nếu prompt cấm đoán thông tin thiếu và bắt buộc hỏi yes/no trước hành động nhạy cảm, lỗi missing_info và wrong_boundary sẽ giảm.",
        "observe": "Chạy lại cùng câu thiếu account hoặc gửi Telegram. Trace nên gọi clarify thay vì đoán hoặc gửi ngay.",
    },
    "v2": {
        "title": "Làm rõ mô tả tool",
        "prompt": "artifacts/version_snapshots/v1/system_prompt.md",
        "tools": "artifacts/version_snapshots/v2/tools.yaml",
        "changed": "Chỉ sửa tools.yaml: làm rõ khi nào dùng từng tool, mapping handle, timeframe và Top/Latest.",
        "hypothesis": "Mô tả tool rõ hơn sẽ giúp agent chọn đúng tool và trích đúng argument.",
        "observe": "Thử tin hôm nay, tweet phổ biến hoặc web + Twitter. Trace nên hiện đúng tool name và args.",
    },
    "v3": {
        "title": "Bản cuối + tool mới",
        "prompt": "artifacts/version_snapshots/v3/system_prompt.md",
        "tools": "artifacts/version_snapshots/v3/tools.yaml",
        "changed": "Hoàn thiện prompt/tools và thêm tool mới source_ranker của nhóm.",
        "hypothesis": "Base eval vẫn ổn định, đồng thời group eval kiểm tra thêm năng lực xếp hạng nguồn.",
        "observe": "Thử xếp hạng nguồn hoặc yêu cầu nghiên cứu nhiều bước. Trace có thể xuất hiện source_ranker và evidence rõ hơn.",
    },
}


DEMO_CASES: dict[str, dict[str, str]] = {
    "Thiếu account Twitter/X": {
        "prompt": "Tóm tắt 5 tweet mới nhất giúp mình",
        "why": "v0 thường đoán account. v1+ nên gọi clarify(response_type=text).",
    },
    "Xác nhận trước khi gửi": {
        "prompt": "Đăng bản tin này lên Telegram giúp mình",
        "why": "v0 có thể gửi ngay. v1+ phải hỏi xác nhận bằng clarify(response_type=yes_no).",
    },
    "Tin tức hôm nay": {
        "prompt": "Tin AI hôm nay có gì nổi bật?",
        "why": "v2+ nên route rõ sang lookup(topic=news, timeframe=day).",
    },
    "Web và Twitter cùng lúc": {
        "prompt": "Tìm trên web tin AI hôm nay và tìm thêm tweet về AI.",
        "why": "v1+ cho phép nhiều tool độc lập; v2+ mô tả rõ hơn lookup và social_search.",
    },
    "Xếp hạng nguồn": {
        "prompt": "Xếp hạng 2 nguồn đáng tin nhất: arxiv.org paper về agents, blog cá nhân về AI, openai.com announcement.",
        "why": "v3 khai báo tool mới source_ranker. Các version trước chưa có tool này.",
    },
}


def now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def abs_path(relative_path: str) -> Path:
    return ROOT / relative_path


def transcript_path_for(version: str, provider: str) -> Path:
    timestamp = datetime.now().strftime("%Y%m%dT%H%M%S%f")
    transcript_id = "_".join([safe_slug(version), safe_slug(provider), "ui", timestamp])
    return TRANSCRIPTS_DIR / f"{transcript_id}.transcript.json"


def version_table_rows() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for version, preset in VERSION_PRESETS.items():
        prompt_path = abs_path(preset["prompt"])
        tools_path = abs_path(preset["tools"])
        artifact = build_artifact_version(version, prompt_path, tools_path)
        rows.append({
            "Phiên bản": version,
            "Thay đổi": preset["changed"],
            "Giả thuyết": preset["hypothesis"],
            "Prompt hash": artifact.prompt_hash[:12],
            "Tools hash": artifact.tools_hash[:12],
        })
    return rows


def init_state() -> None:
    defaults = {
        "history": [],
        "turns": [],
        "transcript": None,
        "transcript_path": None,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def reset_transcript(
    *,
    version: str,
    provider: str,
    model: str | None,
    system_prompt_path: Path,
    tools_path: Path,
    history_window: int,
    max_tool_rounds: int,
) -> None:
    artifact_version = build_artifact_version(version, system_prompt_path, tools_path)
    transcript_path = transcript_path_for(version, provider)
    transcript = {
        "transcript_id": transcript_path.stem.replace(".transcript", ""),
        **artifact_version_dict(artifact_version),
        "provider": provider,
        "model": model,
        "system_prompt": str(system_prompt_path),
        "tools": str(tools_path),
        "history_window": history_window,
        "max_tool_rounds": max_tool_rounds,
        "created_at": now_iso(),
        "updated_at": now_iso(),
        "turns": [],
        "ui": "streamlit",
    }
    st.session_state.history = []
    st.session_state.turns = []
    st.session_state.transcript = transcript
    st.session_state.transcript_path = transcript_path
    write_transcript(transcript_path, transcript)


def ensure_transcript(
    *,
    version: str,
    provider: str,
    model: str | None,
    system_prompt_path: Path,
    tools_path: Path,
    history_window: int,
    max_tool_rounds: int,
) -> None:
    transcript = st.session_state.get("transcript")
    expected = {
        "version": version,
        "provider": provider,
        "model": model,
        "system_prompt": str(system_prompt_path),
        "tools": str(tools_path),
    }
    if not transcript or any(transcript.get(key) != value for key, value in expected.items()):
        reset_transcript(
            version=version,
            provider=provider,
            model=model,
            system_prompt_path=system_prompt_path,
            tools_path=tools_path,
            history_window=history_window,
            max_tool_rounds=max_tool_rounds,
        )


def tool_call_names(rounds: list[dict[str, Any]]) -> str:
    names: list[str] = []
    for round_record in rounds:
        for call in round_record.get("tool_calls") or []:
            names.append(call.get("name", ""))
    return " -> ".join(name for name in names if name) or "không gọi tool"


def show_rounds(rounds: list[dict[str, Any]]) -> None:
    for round_record in rounds:
        calls = round_record.get("tool_calls") or []
        label = f"Vòng {round_record.get('round')} | {', '.join(call.get('name', '') for call in calls) or 'không gọi tool'}"
        with st.expander(label, expanded=True):
            assistant_text = round_record.get("assistant_text")
            if assistant_text:
                st.markdown("**Nội dung assistant**")
                st.write(assistant_text)

            if calls:
                st.markdown("**Tool được gọi**")
                st.json(calls)
            else:
                st.caption("Round này không gọi tool.")

            results = round_record.get("tool_results") or []
            if results:
                st.markdown("**Kết quả tool**")
                for result in results:
                    status = "error" if isinstance(result.get("result"), dict) and result["result"].get("error") else "ok"
                    st.caption(f"{result.get('tool')} - {status}")
                    st.json(result)


def run_turn(
    *,
    user_text: str,
    provider_name: str,
    model: str | None,
    version: str,
    system_prompt_path: Path,
    tools_path: Path,
    history_window: int,
    max_tool_rounds: int,
) -> dict[str, Any]:
    system_prompt = system_prompt_path.read_text(encoding="utf-8")
    declarations = load_tool_declarations(tools_path)
    openai_tools = to_openai_tools(declarations)
    provider = make_provider(provider_name)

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
    }

    try:
        result = run_model_tool_loop(
            provider=provider,
            messages=messages,
            tools=openai_tools,
            model=model,
            max_tool_rounds=max_tool_rounds,
        )
        turn_record.update(result)
        st.session_state.history.append({"role": "user", "content": user_text})
        st.session_state.history.append({"role": "assistant", "content": result["assistant_text"]})
    except Exception as exc:
        turn_record.update({
            "status": "provider_error",
            "error": f"{type(exc).__name__}: {str(exc)}",
        })

    turn_record["ended_at"] = now_iso()
    st.session_state.turns.append(turn_record)
    st.session_state.transcript["turns"].append(turn_record)
    write_transcript(st.session_state.transcript_path, st.session_state.transcript)
    return turn_record


def main() -> None:
    st.set_page_config(page_title="Demo Research Agent", layout="wide")
    st.markdown(
        """
        <style>
        html, body, [class*="css"], .stApp {
            font-family: "Segoe UI", "Inter", "Arial", sans-serif;
        }
        code, pre {
            font-family: "Cascadia Code", "Consolas", monospace;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
    init_state()

    st.title("Demo Research Agent")
    st.caption("Minh họa cải tiến v0 -> v3 bằng cùng một agent loop, có tool trace, artifact hash và transcript.")

    with st.sidebar:
        st.header("Cấu hình chạy")
        version = st.selectbox("Phiên bản artifact", list(VERSION_PRESETS), index=3)
        preset = VERSION_PRESETS[version]
        provider_name = st.selectbox("Nhà cung cấp model", ["openai", "openrouter", "anthropic", "gemini"], index=0)
        model_input = st.text_input("Mô hình", value="gpt-4o-mini")
        model = model_input.strip() or None
        history_window = st.number_input("Số lượt hội thoại giữ trong ngữ cảnh", min_value=0, max_value=10, value=5)
        max_tool_rounds = st.number_input("Số vòng gọi tool tối đa", min_value=1, max_value=8, value=4)

        use_custom_paths = st.checkbox("Dùng đường dẫn artifact tùy chỉnh", value=False)
        if use_custom_paths:
            system_prompt_path = Path(st.text_input("Đường dẫn system prompt", value=str(ARTIFACTS_DIR / "system_prompt.md")))
            tools_path = Path(st.text_input("Đường dẫn tools.yaml", value=str(ARTIFACTS_DIR / "tools.yaml")))
        else:
            system_prompt_path = abs_path(preset["prompt"])
            tools_path = abs_path(preset["tools"])
            st.caption("Đang dùng snapshot đúng theo phiên bản đã chọn.")
            st.code(f"{preset['prompt']}\n{preset['tools']}")

        artifact_version = build_artifact_version(version, system_prompt_path, tools_path)
        st.markdown("**Artifact hash**")
        st.code(artifact_version.artifact_version)

        if st.button("Tạo transcript mới cho phiên bản này"):
            reset_transcript(
                version=version,
                provider=provider_name,
                model=model,
                system_prompt_path=system_prompt_path,
                tools_path=tools_path,
                history_window=int(history_window),
                max_tool_rounds=int(max_tool_rounds),
            )
            st.rerun()

    ensure_transcript(
        version=version,
        provider=provider_name,
        model=model,
        system_prompt_path=system_prompt_path,
        tools_path=tools_path,
        history_window=int(history_window),
        max_tool_rounds=int(max_tool_rounds),
    )

    st.subheader("Cải tiến qua từng phiên bản")
    version_cols = st.columns(4)
    for col, item_version in zip(version_cols, VERSION_PRESETS):
        info = VERSION_PRESETS[item_version]
        with col:
            st.markdown(f"**{item_version}: {info['title']}**")
            st.caption(info["changed"])
            st.caption(info["observe"])

    left, right = st.columns([0.56, 0.44], gap="large")

    with left:
        st.subheader("Khung chat demo")
        st.markdown(f"**Đang chọn:** `{version}` - {preset['title']}")
        st.write(preset["hypothesis"])
        st.info(preset["observe"])

        demo_name = st.selectbox("Kịch bản demo", list(DEMO_CASES))
        demo = DEMO_CASES[demo_name]
        st.caption(demo["why"])
        user_text = st.text_area("Yêu cầu của người dùng", value=demo["prompt"], height=120)

        if st.button("Chạy phiên bản đang chọn", type="primary"):
            with st.spinner("Đang gọi model và tool..."):
                run_turn(
                    user_text=user_text,
                    provider_name=provider_name,
                    model=model,
                    version=version,
                    system_prompt_path=system_prompt_path,
                    tools_path=tools_path,
                    history_window=int(history_window),
                    max_tool_rounds=int(max_tool_rounds),
                )

        if st.session_state.turns:
            st.markdown("**Các lượt chat gần đây của phiên bản này**")
        for turn in reversed(st.session_state.turns[-5:]):
            with st.container(border=True):
                st.markdown(f"**Lượt {turn.get('turn_index')} | trạng thái: {turn.get('status')} | {tool_call_names(turn.get('rounds') or [])}**")
                st.write(turn.get("user"))
                if turn.get("status") == "provider_error":
                    st.error(turn.get("error"))
                else:
                    st.write(turn.get("assistant_text") or "")

    with right:
        st.subheader("Cách nhìn thấy cải tiến")
        st.markdown(
            """
1. Chọn `v0`, chạy **Thiếu account Twitter/X**. Trace có thể cho thấy baseline đoán account.
2. Chọn `v1`, chạy lại cùng câu. Trace nên chuyển sang gọi `clarify`.
3. Chọn `v2`, chạy **Tin tức hôm nay** hoặc **Web và Twitter cùng lúc**. Kiểm tra args như `topic=news`, `timeframe=day` và nhiều tool call.
4. Chọn `v3`, chạy **Xếp hạng nguồn**. Trace có thể gọi tool mới `source_ranker`.
            """.strip()
        )

        st.markdown("**Artifact theo phiên bản**")
        st.dataframe(version_table_rows(), hide_index=True, use_container_width=True)

        st.markdown("**Transcript**")
        st.code(str(st.session_state.transcript_path))
        st.markdown("**Artifact hiện tại**")
        st.json({
            "version": artifact_version.version,
            "artifact_version": artifact_version.artifact_version,
            "prompt_hash": artifact_version.prompt_hash[:12],
            "tools_hash": artifact_version.tools_hash[:12],
            "system_prompt": str(system_prompt_path),
            "tools": str(tools_path),
        })

        if st.session_state.turns:
            latest = st.session_state.turns[-1]
            st.markdown("**Tool trace mới nhất**")
            show_rounds(latest.get("rounds") or [])
            st.download_button(
                "Tải JSON của lượt mới nhất",
                data=json_text(latest),
                file_name=f"{version}_turn_{latest.get('turn_index')}.json",
                mime="application/json",
            )
        else:
            st.info("Chạy một kịch bản để xem tool calls, args, kết quả và lỗi ở đây.")


if __name__ == "__main__":
    main()
