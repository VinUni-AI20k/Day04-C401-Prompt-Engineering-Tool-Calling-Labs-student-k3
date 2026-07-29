from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

import streamlit as st

from chat import (
    assistant_tool_message,
    execute_tool_call,
    json_text,
    now_iso,
    run_model_tool_loop,
    safe_slug,
    tool_results_message,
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
SAVED_PAPERS_PATH = ARTIFACTS_DIR / "saved_papers.json"
load_lab_env(ROOT)

# Page Configuration
st.set_page_config(
    page_title="Research Agent - Paper Scout & Policy UI",
    page_icon="🔬",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom Styling (Glassmorphism & Modern UI/UX)
st.markdown(
    """
    <style>
    /* Main Background & Font Styling */
    .stApp {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
    }
    
    /* Header Container */
    .main-header {
        background: linear-gradient(135deg, rgba(99, 102, 241, 0.1) 0%, rgba(168, 85, 247, 0.1) 100%);
        border: 1px solid rgba(99, 102, 241, 0.2);
        border-radius: 12px;
        padding: 20px 24px;
        margin-bottom: 20px;
    }
    .main-header h1 {
        margin: 0;
        font-size: 1.8rem;
        font-weight: 700;
        color: #4F46E5;
    }
    .main-header p {
        margin: 6px 0 0 0;
        color: #6B7280;
        font-size: 0.95rem;
    }

    /* Badges */
    .badge {
        display: inline-block;
        padding: 4px 10px;
        border-radius: 20px;
        font-size: 0.8rem;
        font-weight: 600;
        margin-right: 8px;
    }
    .badge-primary { background-color: #EEF2FF; color: #4F46E5; border: 1px solid #C7D2FE; }
    .badge-success { background-color: #ECFDF5; color: #059669; border: 1px solid #A7F3D0; }
    .badge-warning { background-color: #FFFBEB; color: #D97706; border: 1px solid #FDE68A; }
    .badge-info { background-color: #F0F9FF; color: #0284C7; border: 1px solid #BAE6FD; }

    /* Tool Call Card */
    .tool-card {
        background-color: #F9FAFB;
        border: 1px solid #E5E7EB;
        border-left: 4px solid #6366F1;
        border-radius: 8px;
        padding: 12px 16px;
        margin: 8px 0;
    }
    .tool-title {
        font-weight: 600;
        color: #374151;
        font-size: 0.9rem;
        display: flex;
        align-items: center;
        gap: 8px;
    }

    /* Saved Paper Card */
    .paper-card {
        background: #FFFFFF;
        border: 1px solid #E5E7EB;
        border-radius: 10px;
        padding: 16px;
        margin-bottom: 12px;
        box-shadow: 0 1px 3px rgba(0,0,0,0.05);
        transition: all 0.2s ease;
    }
    .paper-card:hover {
        border-color: #818CF8;
        box-shadow: 0 4px 12px rgba(99, 102, 241, 0.1);
    }
    .paper-title {
        font-size: 1.05rem;
        font-weight: 700;
        color: #1F2937;
        margin-bottom: 6px;
    }

    /* Sidebar Section Headers */
    .sidebar-section {
        font-weight: 700;
        text-transform: uppercase;
        font-size: 0.75rem;
        letter-spacing: 0.05em;
        color: #6B7280;
        margin-top: 16px;
        margin-bottom: 8px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def load_saved_papers() -> list[dict[str, Any]]:
    if not SAVED_PAPERS_PATH.exists():
        return []
    try:
        data = json.loads(SAVED_PAPERS_PATH.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []


def save_saved_papers(papers: list[dict[str, Any]]) -> None:
    SAVED_PAPERS_PATH.parent.mkdir(parents=True, exist_ok=True)
    SAVED_PAPERS_PATH.write_text(json.dumps(papers, ensure_ascii=False, indent=2), encoding="utf-8")


def initialize_session():
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "history" not in st.session_state:
        st.session_state.history = []
    if "transcript_id" not in st.session_state:
        st.session_state.transcript_id = None
    if "transcript_path" not in st.session_state:
        st.session_state.transcript_path = None
    if "turn_index" not in st.session_state:
        st.session_state.turn_index = 0


initialize_session()

# Sidebar: Control Panel & Settings
with st.sidebar:
    st.image("https://img.icons8.com/illustrations/100/research.png", width=64)
    st.title("Control Panel")
    st.caption("UI/UX & Deployment Dashboard")

    st.markdown('<div class="sidebar-section">📌 Phiên bản & Configuration</div>', unsafe_allow_html=True)
    
    # Load available versions from version_log.csv
    default_version_options = ["v1", "v0", "v2"]
    version_options: list[str] = []
    version_log_path = ARTIFACTS_DIR / "version_log.csv"
    if version_log_path.exists():
        try:
            import csv
            with version_log_path.open("r", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    v_name = row.get("version", "").strip()
                    if v_name and v_name not in version_options:
                        version_options.append(v_name)
        except Exception:
            pass
            
    for opt in default_version_options:
        if opt not in version_options:
            version_options.append(opt)
            
    version_options.append("➕ Nhập tùy chỉnh...")

    selected_ver_opt = st.selectbox(
        "Chọn Version Label",
        options=version_options,
        index=0,
        help="Chọn mốc thử nghiệm (Version Label) được ghi nhận trong version_log.csv hoặc nhập tùy chỉnh.",
    )
    if selected_ver_opt == "➕ Nhập tùy chỉnh...":
        version_input = st.text_input("Nhập Version Label tùy chỉnh", value="v1_custom")
    else:
        version_input = selected_ver_opt
    
    prompt_file = st.text_input("System Prompt Path", value="artifacts/system_prompt.md")
    tools_file = st.text_input("Tools YAML Path", value="artifacts/tools.yaml")

    system_prompt_path = ROOT / prompt_file
    tools_path = ROOT / tools_file

    # Load Prompt & Tools
    try:
        system_prompt_text = system_prompt_path.read_text(encoding="utf-8")
    except Exception as e:
        st.error(f"Lỗi đọc prompt file: {e}")
        system_prompt_text = "You are a helpful research agent."

    try:
        tool_declarations = load_tool_declarations(tools_path)
        openai_tools = to_openai_tools(tool_declarations)
    except Exception as e:
        st.error(f"Lỗi đọc tools file: {e}")
        tool_declarations = []
        openai_tools = []

    # Compute Artifact Version
    try:
        artifact_ver = build_artifact_version(version_input, system_prompt_path, tools_path)
        art_version_str = artifact_ver.artifact_version
    except Exception:
        art_version_str = f"{version_input}+custom"

    st.markdown(f'<span class="badge badge-primary">Version: {art_version_str}</span>', unsafe_allow_html=True)

    st.markdown('<div class="sidebar-section">⚙️ Provider & Model Settings</div>', unsafe_allow_html=True)
    provider_name = st.selectbox("Provider", options=["gemini", "openrouter", "openai", "anthropic"], index=0)
    
    default_models = {
        "gemini": "gemini-2.5-flash",
        "openrouter": "google/gemini-2.5-flash",
        "openai": "gpt-4o-mini",
        "anthropic": "claude-3-5-haiku-20241022",
    }
    model_name = st.text_input("Model Name (Để trống để dùng mặc định)", value=default_models.get(provider_name, ""))

    st.markdown('<div class="sidebar-section">🎛️ Parameters</div>', unsafe_allow_html=True)
    history_window = st.slider("History Window (lượt chat)", min_value=1, max_value=15, value=5)
    max_tool_rounds = st.slider("Max Tool Rounds", min_value=1, max_value=8, value=4)

    st.markdown('<div class="sidebar-section">🛠️ Tools Active (' + str(len(tool_declarations)) + ')</div>', unsafe_allow_html=True)
    with st.expander("Xem danh sách Tools", expanded=False):
        for tool_dec in tool_declarations:
            st.markdown(f"**`{tool_dec['name']}`**")
            st.caption(tool_dec.get("description", "").strip()[:120] + "...")

    st.markdown("---")
    col_clear, col_export = st.columns(2)
    with col_clear:
        if st.button("🗑️ Xóa Chat", use_container_width=True):
            st.session_state.messages = []
            st.session_state.history = []
            st.session_state.turn_index = 0
            st.rerun()
    
    with col_export:
        if st.session_state.transcript_path and Path(st.session_state.transcript_path).exists():
            transcript_bytes = Path(st.session_state.transcript_path).read_bytes()
            st.download_button(
                "📥 Tải Transcript",
                data=transcript_bytes,
                file_name=Path(st.session_state.transcript_path).name,
                mime="application/json",
                use_container_width=True,
            )

# Main Application Panel Header
st.markdown(
    f"""
    <div class="main-header">
        <h1>🔬 Research Agent — Paper Scout & Policy Assistant</h1>
        <p>Hệ thống AI hỗ trợ tìm kiếm bài báo arXiv, kiểm tra citation, tra cứu chính sách công ty & tóm tắt/lưu báo cáo khoa học.</p>
        <div style="margin-top: 12px;">
            <span class="badge badge-primary">Provider: {provider_name}</span>
            <span class="badge badge-info">Model: {model_name or 'Default'}</span>
            <span class="badge badge-success">Version: {version_input}</span>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# Navigation Tabs: Chat vs Saved Papers
tab_chat, tab_saved = st.tabs(["💬 Chat Agent & Tool Trace", "📚 Danh Sách Bài Báo Đã Lưu (Bookmarks)"])

with tab_saved:
    st.markdown("### 📚 Danh Sách Bài Báo Khoa Học Yêu Thích")
    st.caption("Các bài báo được Agent tự động bookmark qua tool `save_paper` hoặc thêm thủ công bên dưới.")

    saved_papers = load_saved_papers()

    # Form to add paper manually
    with st.expander("➕ Thêm Bài Báo Thủ Công", expanded=False):
        with st.form("add_paper_form"):
            col_id, col_cites = st.columns([2, 1])
            with col_id:
                new_arxiv_id = st.text_input("arXiv ID (ví dụ: 2401.15391)", placeholder="2401.15391")
            with col_cites:
                new_citations = st.number_input("Citations Count", min_value=0, value=0)
            
            new_title = st.text_input("Tiêu đề bài báo (Title)", placeholder="MultiHop-RAG: Benchmarking...")
            new_summary = st.text_area("Tóm tắt bài báo (Summary)", placeholder="Tóm tắt phương pháp và đóng góp chính...")
            
            submit_paper = st.form_submit_button("💾 Lưu Bài Báo")
            if submit_paper:
                if not new_arxiv_id.strip() or not new_title.strip():
                    st.error("Vui lòng nhập arXiv ID và Tiêu đề bài báo.")
                else:
                    # Clean arXiv ID
                    import re
                    match = re.search(r"(\d{4}\.\d{4,5})", new_arxiv_id or "")
                    clean_id = match.group(1) if match else new_arxiv_id.strip()
                    
                    updated = [p for p in saved_papers if p.get("arxiv_id") != clean_id]
                    updated.insert(0, {
                        "arxiv_id": clean_id,
                        "title": new_title.strip(),
                        "summary": new_summary.strip(),
                        "citation_count": int(new_citations),
                        "saved_at": datetime.now().strftime("%Y-%m-%dT%H:%M:%S"),
                    })
                    save_saved_papers(updated)
                    st.success(f"Đã lưu bài báo arXiv `{clean_id}` thành công!")
                    st.rerun()

    if not saved_papers:
        st.info("Chưa có bài báo nào được lưu. Bạn có thể yêu cầu Agent trong chat: *'Lưu paper arXiv 2401.15391 vào danh sách'* hoặc bấm thêm thủ công ở trên.")
    else:
        st.write(f"Tổng số bài báo đã lưu: **{len(saved_papers)}**")
        for idx, paper in enumerate(saved_papers):
            arxiv_id = paper.get("arxiv_id", "N/A")
            title = paper.get("title", "Untitled Paper")
            summary = paper.get("summary", "")
            citations = paper.get("citation_count", 0)
            saved_at = paper.get("saved_at", "")

            with st.container():
                st.markdown(
                    f"""
                    <div class="paper-card">
                        <div class="paper-title">📄 {title}</div>
                        <div style="margin-bottom: 8px;">
                            <span class="badge badge-primary">arXiv: {arxiv_id}</span>
                            <span class="badge badge-success">Citations: {citations}</span>
                            <span class="badge badge-info">Saved at: {saved_at}</span>
                        </div>
                        <p style="color: #4B5563; font-size: 0.92rem; margin: 0;">{summary or 'Không có tóm tắt.'}</p>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                col_link, col_del = st.columns([4, 1])
                with col_link:
                    st.markdown(f"🔗 [Mở bài báo trên arXiv.org](https://arxiv.org/abs/{arxiv_id})")
                with col_del:
                    if st.button(f"🗑️ Xóa", key=f"del_paper_{idx}_{arxiv_id}"):
                        updated_list = [p for p in saved_papers if p.get("arxiv_id") != arxiv_id]
                        save_saved_papers(updated_list)
                        st.success(f"Đã xóa paper `{arxiv_id}`.")
                        st.rerun()
                st.markdown("---")

with tab_chat:
    # Deployment / Cloudflare Tunnel Notice Banner
    with st.expander("🌐 Hướng dẫn kết nối Public URL (Cloudflare Tunnel / LocalTunnel)", expanded=False):
        st.markdown(
            """
            Để chia sẻ ứng dụng này với các thành viên khác trong team thử nghiệm:
            1. **Cloudflare Tunnel (Khuyên dùng)**:
               ```bash
               cloudflared tunnel --url http://localhost:8501
               ```
            2. **LocalTunnel (Alternative via npx)**:
               ```bash
               npx localtunnel --port 8501
               ```
            Sau khi chạy lệnh trên, sao chép URL công khai được tạo ra (ví dụ: `https://xxxx.trycloudflare.com`) và dán vào mục **A1** trong file `artifacts/REPORT.md`.
            """
        )

    # Render Chat History & Tool Traces
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            
            # If assistant message contains Tool Execution Rounds
            if msg.get("role") == "assistant" and msg.get("rounds"):
                rounds = msg["rounds"]
                tool_events = msg.get("tool_events", [])
                
                if tool_events:
                    with st.expander(f"🔧 Tool Execution Trace ({len(tool_events)} tool call(s) / {len(rounds)} round(s))", expanded=False):
                        for round_idx, r in enumerate(rounds, 1):
                            st.markdown(f"##### 🔄 Round {r.get('round', round_idx)}")
                            if r.get("assistant_text"):
                                st.caption(f"Assistant thoughts/notes: {r['assistant_text']}")
                            
                            tool_results = r.get("tool_results", [])
                            for res in tool_results:
                                tool_name = res.get("tool", "unknown")
                                args = res.get("args", {})
                                result_data = res.get("result", {})
                                
                                # Determine Status
                                is_awaiting = isinstance(result_data, dict) and result_data.get("awaiting_user")
                                is_error = isinstance(result_data, dict) and "error" in result_data
                                
                                if is_awaiting:
                                    status_badge = '<span class="badge badge-warning">⏳ Awaiting User</span>'
                                elif is_error:
                                    status_badge = '<span class="badge badge-warning">⚠️ Error</span>'
                                else:
                                    status_badge = '<span class="badge badge-success">✅ Executed</span>'
                                
                                st.markdown(
                                    f"""
                                    <div class="tool-card">
                                        <div class="tool-title">
                                            🛠️ <code>{tool_name}</code> {status_badge}
                                        </div>
                                    </div>
                                    """,
                                    unsafe_allow_html=True,
                                )
                                
                                col_args, col_res = st.columns(2)
                                with col_args:
                                    st.markdown("**Input Arguments (`args`):**")
                                    st.code(json.dumps(args, ensure_ascii=False, indent=2), language="json")
                                with col_res:
                                    st.markdown("**Tool Output (`result`):**")
                                    st.code(json.dumps(result_data, ensure_ascii=False, indent=2), language="json")

    # Chat Input Handler
    user_input = st.chat_input("Hỏi agent về paper arXiv, citation, policy công ty...")

    if user_input:
        # Display user input in UI
        with st.chat_message("user"):
            st.markdown(user_input)

        st.session_state.messages.append({"role": "user", "content": user_input})
        st.session_state.turn_index += 1

        # Prepare provider & transcript metadata
        try:
            provider = make_provider(provider_name)
        except Exception as err:
            st.error(f"Không thể khởi tạo provider '{provider_name}': {err}")
            st.stop()

        selected_model = model_name if model_name.strip() else getattr(provider, "default_model", None)

        if not st.session_state.transcript_id:
            timestamp = datetime.now().strftime("%Y%m%dT%H%M%S%f")
            st.session_state.transcript_id = "_".join([
                safe_slug(version_input),
                safe_slug(provider_name),
                timestamp,
            ])
            st.session_state.transcript_path = str(TRANSCRIPTS_DIR / f"{st.session_state.transcript_id}.transcript.json")

        transcript_file = Path(st.session_state.transcript_path)

        # Load existing transcript or initialize new
        if transcript_file.exists():
            try:
                transcript = json.loads(transcript_file.read_text(encoding="utf-8"))
            except Exception:
                transcript = {}
        else:
            transcript = {}

        if "turns" not in transcript:
            transcript.update({
                "transcript_id": st.session_state.transcript_id,
                **artifact_version_dict(build_artifact_version(version_input, system_prompt_path, tools_path)),
                "provider": provider_name,
                "model": selected_model,
                "system_prompt": str(system_prompt_path),
                "tools": str(tools_path),
                "history_window": history_window,
                "max_tool_rounds": max_tool_rounds,
                "created_at": now_iso(),
                "updated_at": now_iso(),
                "turns": [],
            })

        # Prepare messages payload
        messages_payload = [
            {"role": "system", "content": system_prompt_text},
            *trim_history(st.session_state.history, history_window),
            {"role": "user", "content": user_input},
        ]

        turn_record: dict[str, Any] = {
            "turn_index": st.session_state.turn_index,
            "started_at": now_iso(),
            "user": user_input,
            "status": "started",
            "assistant_text": None,
            "rounds": [],
            "tool_events": [],
        }

        # Execute Agent Loop with Loading Spinner
        with st.chat_message("assistant"):
            with st.spinner("🤖 Agent đang xử lý suy nghĩ và thực thi các tool..."):
                try:
                    loop_result = run_model_tool_loop(
                        provider=provider,
                        messages=messages_payload,
                        tools=openai_tools,
                        model=selected_model,
                        max_tool_rounds=max_tool_rounds,
                    )
                    turn_record.update(loop_result)
                    assistant_text = loop_result["assistant_text"]

                    # Render assistant answer
                    st.markdown(assistant_text)

                    # Append to chat history
                    st.session_state.history.append({"role": "user", "content": user_input})
                    st.session_state.history.append({"role": "assistant", "content": assistant_text})

                    assistant_msg = {
                        "role": "assistant",
                        "content": assistant_text,
                        "rounds": loop_result.get("rounds", []),
                        "tool_events": loop_result.get("tool_events", []),
                        "status": loop_result.get("status"),
                    }
                    st.session_state.messages.append(assistant_msg)

                except Exception as exc:
                    err_msg = f"{type(exc).__name__}: {str(exc)}"
                    st.error(f"❌ Lỗi Provider/Model Execution: {err_msg}")
                    st.session_state.messages.append({"role": "assistant", "content": f"Lỗi execution: {err_msg}"})

        turn_record["ended_at"] = now_iso()
        transcript["turns"].append(turn_record)
        write_transcript(transcript_file, transcript)
        
        st.rerun()
