import json
import os
from pathlib import Path
import streamlit as st

from env_loader import load_lab_env
from providers import make_provider
from tools import TOOL_FUNCTIONS, load_tool_declarations, to_openai_tools
from versioning import build_artifact_version

ROOT = Path(__file__).parent
ARTIFACTS_DIR = ROOT / "artifacts"
load_lab_env(ROOT)

st.set_page_config(
    page_title="Research Agent Day04 UI",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom Styling
st.markdown("""
<style>
    .main-header {
        background: linear-gradient(135deg, #1e293b, #0f172a);
        padding: 20px;
        border-radius: 12px;
        color: white;
        margin-bottom: 20px;
    }
    .version-badge {
        background-color: #2563eb;
        color: white;
        padding: 4px 10px;
        border-radius: 9999px;
        font-size: 0.85rem;
        font-weight: bold;
    }
    .tool-box {
        background-color: #1e293b;
        border-left: 4px solid #3b82f6;
        padding: 12px;
        border-radius: 6px;
        margin: 8px 0;
        font-family: monospace;
    }
</style>
""", unsafe_allow_html=True)

# Load artifacts
prompt_path = ARTIFACTS_DIR / "system_prompt.md"
tools_path = ARTIFACTS_DIR / "tools.yaml"
system_prompt = prompt_path.read_text(encoding="utf-8") if prompt_path.exists() else ""
declarations = load_tool_declarations(tools_path) if tools_path.exists() else []
openai_tools = to_openai_tools(declarations)
artifact_version = build_artifact_version("v3", prompt_path, tools_path)

# Sidebar Configuration
with st.sidebar:
    st.title("⚙️ Agent Settings")
    provider_name = st.selectbox("Provider", ["openrouter", "openai", "anthropic", "gemini"], index=0)
    version_name = st.text_input("Version Tag", value="v3")
    
    st.divider()
    st.markdown("### 📌 Active Tool Declarations")
    st.caption(f"Total Tools Loaded: **{len(declarations)}**")
    for tool in declarations:
        st.markdown(f"- **`{tool['name']}`**: {tool.get('description', '')}")

# App Header
st.markdown(f"""
<div class="main-header">
    <h2>🤖 Research Agent Dashboard <span class="version-badge">{version_name}</span></h2>
    <p style="margin-bottom: 0;">Evidence-Driven LLM Tool Calling & Routing Engine</p>
    <small style="color: #94a3b8;">Artifact Version: <code>{artifact_version}</code></small>
</div>
""", unsafe_allow_html=True)

# Session State for Chat History
if "messages" not in st.session_state:
    st.session_state.messages = []
if "tool_traces" not in st.session_state:
    st.session_state.tool_traces = []

col_chat, col_trace = st.columns([6, 4])

with col_chat:
    st.subheader("💬 Interactive Chat")
    
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            
    user_input = st.chat_input("Enter your research request (e.g., 'Tin tức AI mới nhất')...")
    
    if user_input:
        st.session_state.messages.append({"role": "user", "content": user_input})
        with st.chat_message("user"):
            st.markdown(user_input)
            
        with st.chat_message("assistant"):
            with st.spinner("Agent is reasoning and executing tools..."):
                try:
                    provider = make_provider(provider_name)
                    llm_messages = [{"role": "system", "content": system_prompt}] + [
                        {"role": m["role"], "content": m["content"]} for m in st.session_state.messages
                    ]
                    
                    response = provider.complete(llm_messages, openai_tools, temperature=0.0)
                    tool_calls = response.tool_calls or []
                    
                    if tool_calls:
                        trace_logs = []
                        for call in tool_calls:
                            fn = TOOL_FUNCTIONS.get(call.name)
                            if fn:
                                result = fn(**call.args)
                                trace_logs.append({
                                    "tool": call.name,
                                    "args": call.args,
                                    "status": "SUCCESS",
                                    "result": result
                                })
                            else:
                                trace_logs.append({
                                    "tool": call.name,
                                    "args": call.args,
                                    "status": "ERROR",
                                    "result": "Tool not found"
                                })
                        st.session_state.tool_traces.append(trace_logs)
                        
                        final_text = response.text or f"Called tool `{tool_calls[0].name}` successfully."
                        st.markdown(final_text)
                        st.session_state.messages.append({"role": "assistant", "content": final_text})
                    else:
                        reply_text = response.text or "Completed request without calling tools."
                        st.markdown(reply_text)
                        st.session_state.messages.append({"role": "assistant", "content": reply_text})
                        
                except Exception as e:
                    st.error(f"Execution Error: {e}")

with col_trace:
    st.subheader("🔍 Tool Execution Trace Logs")
    if not st.session_state.tool_traces:
        st.info("No tool calls executed yet. Send a prompt to view tool traces.")
    else:
        for idx, round_trace in enumerate(reversed(st.session_state.tool_traces)):
            st.markdown(f"#### Round {len(st.session_state.tool_traces) - idx}")
            for t in round_trace:
                with st.expander(f"🛠️ Tool: `{t['tool']}` - Status: {t['status']}"):
                    st.markdown("**Arguments:**")
                    st.json(t["args"])
                    st.markdown("**Execution Result:**")
                    st.json(t["result"])
