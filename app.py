from __future__ import annotations

import uuid
from datetime import datetime

import streamlit as st

from app.core.config import APP_NAME, GROQ_MODEL, GROQ_API_KEY
from app.storage.database import (
    init_db, create_conversation, save_message, get_messages, list_conversations,
    list_executions, list_approvals, update_approval, save_knowledge, search_knowledge,
)
from app.mcp.client import discover_tools_sync
from app.agents.groq_agent import run_agent, AgentError

st.set_page_config(page_title=APP_NAME, page_icon="⚙️", layout="wide", initial_sidebar_state="expanded")
init_db()

st.markdown("""
<style>
.block-container {padding-top: 1.7rem; max-width: 1450px;}
[data-testid="stSidebar"] {border-right: 1px solid rgba(128,128,128,.18);}
.hero {padding: 1.25rem 1.4rem; border: 1px solid rgba(128,128,128,.22); border-radius: 16px;
background: linear-gradient(120deg, rgba(59,130,246,.10), rgba(16,185,129,.06)); margin-bottom: 1rem;}
.small-muted {color: #8b93a1; font-size: .86rem;}
.tool-chip {padding: .3rem .55rem; border: 1px solid rgba(128,128,128,.3); border-radius: 999px; font-size: .78rem; display:inline-block; margin: .15rem;}
</style>
""", unsafe_allow_html=True)

if "conversation_id" not in st.session_state:
    st.session_state.conversation_id = str(uuid.uuid4())
if "messages" not in st.session_state:
    st.session_state.messages = []
if "trace" not in st.session_state:
    st.session_state.trace = []

with st.sidebar:
    st.markdown(f"# ⚙️ {APP_NAME}")
    st.caption("Universal MCP-powered AI workspace")
    page = st.radio("Workspace", ["AI Workspace", "MCP Registry", "Knowledge Base", "Executions & Approvals", "System Health"], label_visibility="collapsed")
    st.divider()
    st.markdown("**Model provider**")
    st.markdown("🟢 Groq" if GROQ_API_KEY else "🔴 Groq key missing")
    st.caption(f"Model: {GROQ_MODEL}")
    if st.button("＋ New conversation", use_container_width=True):
        st.session_state.conversation_id = str(uuid.uuid4())
        st.session_state.messages = []
        st.session_state.trace = []
        st.rerun()
    recent_conversations = list_conversations(20)
    if recent_conversations:
        selected_conversation = st.selectbox(
            "Open saved conversation",
            options=[item["id"] for item in recent_conversations],
            index=None,
            placeholder="Choose a previous conversation...",
            format_func=lambda value: next(
                (f"{item['title'][:48]} · {item['created_at'][:10]}" for item in recent_conversations
                 if item["id"] == value), value
            ),
        )
        if selected_conversation and selected_conversation != st.session_state.conversation_id:
            st.session_state.conversation_id = selected_conversation
            st.session_state.messages = get_messages(selected_conversation)
            st.session_state.trace = []
            st.rerun()
    st.divider()
    st.caption("Local-first release · Docker-ready")

if page == "AI Workspace":
    st.markdown(f"<div class='hero'><h2 style='margin:0'>AgentForge</h2><p style='margin:.4rem 0 0'>Give an AI agent a task. It discovers MCP tools, executes workflows and returns traceable results.</p></div>", unsafe_allow_html=True)
    c1, c2, c3 = st.columns(3)
    c1.metric("AI provider", "Groq")
    c2.metric("MCP servers", "3")
    c3.metric("Available tools", "Dynamic discovery")
    st.info("Try: 'Research the Model Context Protocol, summarize its main capabilities, and save the findings to my knowledge base.'")
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
    prompt = st.chat_input("Ask AgentForge to research, retrieve knowledge or analyze...")
    if prompt:
        st.session_state.messages.append({"role": "user", "content": prompt})
        create_conversation(st.session_state.conversation_id, prompt[:80])
        save_message(st.session_state.conversation_id, "user", prompt)
        with st.chat_message("user"):
            st.markdown(prompt)
        with st.chat_message("assistant"):
            with st.spinner("Planning and executing with MCP tools..."):
                try:
                    answer, trace = run_agent(st.session_state.messages, conversation_id=st.session_state.conversation_id)
                    st.markdown(answer)
                    st.session_state.trace = trace
                    st.session_state.messages.append({"role": "assistant", "content": answer})
                    save_message(st.session_state.conversation_id, "assistant", answer)
                except AgentError as exc:
                    answer = f"**Agent error:** {exc}"
                    st.error(answer)
                except Exception as exc:
                    answer = f"**Unexpected error:** {type(exc).__name__}: {exc}"
                    st.error(answer)
        if st.session_state.trace:
            with st.expander(f"Execution trace · {len(st.session_state.trace)} tool calls", expanded=True):
                for event in st.session_state.trace:
                    st.write(f"**{event['tool']}** · {event['status']} · {event.get('duration_ms', 0)} ms")
                    if event.get("arguments"):
                        st.json(event["arguments"])
                    if event.get("result"):
                        st.code(event["result"][:1500])

elif page == "MCP Registry":
    st.title("MCP Server Registry")
    st.caption("Local MCP servers are launched as isolated STDIO subprocesses. Tool schemas are discovered at runtime.")
    try:
        tools = discover_tools_sync()
        st.success(f"Discovered {len(tools)} tools across configured MCP servers.")
        for tool in tools:
            fn = tool["function"]
            with st.expander(f"{fn['name']} — {fn.get('description', '')[:100]}"):
                st.json(fn.get("parameters", {}))
    except Exception as exc:
        st.error(f"MCP discovery failed: {exc}")

elif page == "Knowledge Base":
    st.title("Knowledge Base")
    with st.form("save_note"):
        title = st.text_input("Title")
        source = st.text_input("Source URL (optional)")
        content = st.text_area("Research content", height=180)
        submitted = st.form_submit_button("Save research note")
        if submitted:
            if title.strip() and content.strip():
                item_id = save_knowledge(title, content, source or None)
                st.success(f"Saved knowledge item #{item_id}")
            else:
                st.warning("Title and content are required.")
    st.divider()
    query = st.text_input("Search saved knowledge")
    if query:
        results = search_knowledge(query)
        st.write(f"{len(results)} matching notes")
        for item in results:
            with st.expander(item["title"]):
                st.write(item["content"])
                if item["source_url"]:
                    st.markdown(f"[Open source]({item['source_url']})")

elif page == "Executions & Approvals":
    st.title("Executions & Approvals")
    st.subheader("Recent execution events")
    events = list_executions(100)
    if events:
        st.dataframe(events, use_container_width=True, hide_index=True)
    else:
        st.caption("No executions recorded yet.")
    st.divider()
    st.subheader("Pending approvals")
    approvals = list_approvals("pending")
    if not approvals:
        st.caption("No pending approvals.")
    for approval in approvals:
        with st.expander(f"Approval #{approval['id']} · {approval['tool_name']}"):
            st.json(approval["arguments"])
            left, right = st.columns(2)
            if left.button("Approve", key=f"approve_{approval['id']}"):
                update_approval(approval["id"], "approved")
                st.success("Approval recorded. Note: this release records approval; it does not automatically replay the operation.")
                st.rerun()
            if right.button("Reject", key=f"reject_{approval['id']}"):
                update_approval(approval["id"], "rejected")
                st.rerun()

else:
    st.title("System Health")
    st.write("**Application:** running")
    st.write(f"**Groq API key:** {'Configured' if GROQ_API_KEY else 'Missing'}")
    st.write(f"**Database:** {'Initialized'}")
    try:
        discovered = discover_tools_sync()
        st.write(f"**MCP connectivity:** {len(discovered)} tools discovered")
        st.write("**MCP servers:** Web Intelligence · Knowledge Base · Analytics")
    except Exception as exc:
        st.error(f"MCP connectivity issue: {exc}")
    st.caption(f"Checked at {datetime.now().astimezone().isoformat(timespec='seconds')}")
