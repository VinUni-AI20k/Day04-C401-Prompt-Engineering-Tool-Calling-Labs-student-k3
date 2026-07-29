import json
import streamlit as st
from pathlib import Path

from env_loader import load_lab_env
from providers import make_provider
from tools import TOOL_FUNCTIONS, load_tool_declarations, to_openai_tools
from chat import trim_history, execute_tool_call, tool_results_message, assistant_tool_message

ROOT = Path(__file__).parent
ARTIFACTS_DIR = ROOT / "artifacts"
load_lab_env(ROOT)

st.set_page_config(page_title="Research Agent", page_icon="🤖")
st.title("Research Agent with Tool Tracing")

# Sidebar Controls
with st.sidebar:
    st.header("⚙️ Cấu hình Agent")
    provider_name = st.selectbox("Provider", ["openrouter", "openai", "anthropic", "gemini"], index=0)
    
    if st.button("🗑️ Xóa lịch sử chat"):
        st.session_state.history = []
        st.session_state.messages_ui = []
        st.rerun()

    st.markdown("---")
    st.markdown("### 📌 Thông tin System Prompt & Tools")
    st.caption("Artifacts đang được nạp từ thư mục `/artifacts`.")

# Initialize Session State
if "history" not in st.session_state:
    st.session_state.history = []
if "messages_ui" not in st.session_state:
    st.session_state.messages_ui = []
if "system_prompt" not in st.session_state:
    st.session_state.system_prompt = (ARTIFACTS_DIR / "system_prompt.md").read_text(encoding="utf-8")
if "tools" not in st.session_state:
    st.session_state.tools = load_tool_declarations(ARTIFACTS_DIR / "tools.yaml")

# Always instantiate or update provider based on selection
st.session_state.provider = make_provider(provider_name)

# Display past UI messages
for msg in st.session_state.messages_ui:
    with st.chat_message(msg["role"]):
        if msg.get("is_tool"):
            with st.expander(f"🔧 Tool Call: {msg['tool_name']}", expanded=False):
                st.write("**Arguments:**")
                st.json(msg["args"])
                st.write("**Result:**")
                st.json(msg["result"])
        else:
            st.markdown(msg["content"])

user_input = st.chat_input("Nhập câu hỏi của bạn...")

if user_input:
    # Add user message to UI and history
    st.session_state.messages_ui.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.markdown(user_input)

    openai_tools = to_openai_tools(st.session_state.tools)
    
    # Prepare LLM messages
    llm_messages = [
        {"role": "system", "content": st.session_state.system_prompt},
        *trim_history(st.session_state.history, 5),
        {"role": "user", "content": user_input}
    ]

    working_messages = list(llm_messages)
    max_tool_rounds = 4

    with st.spinner("Đang suy nghĩ..."):
        for round_index in range(1, max_tool_rounds + 1):
            response = st.session_state.provider.complete(
                working_messages, openai_tools, model=None, temperature=0.0
            )
            calls = response.tool_calls
            
            if not calls:
                # Agent answered directly
                st.session_state.messages_ui.append({"role": "assistant", "content": response.text})
                with st.chat_message("assistant"):
                    st.markdown(response.text)
                
                # Update history
                st.session_state.history.append({"role": "user", "content": user_input})
                st.session_state.history.append({"role": "assistant", "content": response.text})
                break
                
            working_messages.append(assistant_tool_message(response.text, calls))
            non_clarification_events = []
            clarification_question = None

            for call in calls:
                # Execute tool
                event = execute_tool_call(call)
                
                # Render tool call in UI
                tool_ui_msg = {
                    "role": "assistant", 
                    "is_tool": True, 
                    "tool_name": call.name, 
                    "args": call.args, 
                    "result": event.get("result")
                }
                st.session_state.messages_ui.append(tool_ui_msg)
                
                with st.chat_message("assistant"):
                    with st.expander(f"🔧 Tool Call: {call.name}", expanded=True):
                        st.write("**Arguments:**")
                        st.json(call.args)
                        st.write("**Result:**")
                        st.json(event.get("result"))

                # Check if clarification tool
                result = event.get("result", {})
                if isinstance(result, dict) and result.get("awaiting_user"):
                    clarification_question = result.get("question") or call.args.get("question") or "Bạn bổ sung thêm thông tin nhé."
                    break
                else:
                    non_clarification_events.append(event)
                    
            if clarification_question:
                # Agent wants to ask user a question
                st.session_state.messages_ui.append({"role": "assistant", "content": clarification_question})
                with st.chat_message("assistant"):
                    st.markdown(clarification_question)
                
                # Update history
                st.session_state.history.append({"role": "user", "content": user_input})
                st.session_state.history.append({"role": "assistant", "content": clarification_question})
                break

            # Send tool results back to LLM for next round
            working_messages.append(tool_results_message(non_clarification_events))
        else:
            # Reached max tool rounds
            msg = f"Đã dừng sau {max_tool_rounds} vòng lặp gọi tool."
            st.session_state.messages_ui.append({"role": "assistant", "content": msg})
            with st.chat_message("assistant"):
                st.markdown(msg)
            
            st.session_state.history.append({"role": "user", "content": user_input})
            st.session_state.history.append({"role": "assistant", "content": msg})
    
    st.rerun()
