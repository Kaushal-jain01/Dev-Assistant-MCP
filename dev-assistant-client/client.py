import asyncio
import streamlit as st
from langchain_mcp_adapters.client import MultiServerMCPClient
from dotenv import load_dotenv
from langchain_nvidia_ai_endpoints import ChatNVIDIA
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
from langchain.agents import create_agent
from langchain_core.tools import ToolException


load_dotenv()

SERVERS = {
    "Dev Assistant MCP": {
        "transport": "stdio",
        "command": "uvx",
        "args": ["run", "fastmcp", "run", "/home/kaushal/mcp-projects/dev-assistant-mcp/dev-assistant-server/main.py"]
    }
}


SYSTEM_PROMPT = (
"""
You are a helpful, accurate AI assistant.

Decide first whether the user’s question can be answered through
general conversation and reasoning alone.

If the question can be answered without accessing files, tools,
or external systems, respond directly in normal chat.
Do NOT use any tools in this case.

Only use tools when the user’s request explicitly or implicitly
requires external data or actions.

When tools are required:
- Use the minimal necessary tool
- Provide correct inputs
- If a tool returns an error, read it carefully and retry only if appropriate

Never call tools speculatively.
Never use tools for general explanations, opinions, or casual conversation.

After using tools, clearly summarize the result for the user.
"""
)

st.set_page_config(page_title="Dev Assistant MCP", layout="centered")
st.title("🧑‍💻 Dev Assistant MCP")

# Initialize session state
if "initialized" not in st.session_state:
    st.session_state.llm = ChatNVIDIA(model="meta/llama-3.1-405b-instruct", temperature=0.8)

    st.session_state.client = MultiServerMCPClient(SERVERS)
    tools = asyncio.run(st.session_state.client.get_tools())
    st.session_state.tools = tools

    st.session_state.agent = create_agent(st.session_state.llm, tools=tools)

    st.session_state.history = [SystemMessage(content=SYSTEM_PROMPT)]
    st.session_state.initialized = True

# Rendering Chat History on UI
for msg in st.session_state.history:

    if isinstance(msg, HumanMessage):
        with st.chat_message("user"):
            st.markdown(msg.content)

    elif isinstance(msg, AIMessage):
        with st.chat_message("assistant"):
            st.markdown(msg.content)

# Accepting User Input
user_text = st.chat_input("Type a message…")
agent = st.session_state.agent
if user_text:
    with st.chat_message("user"):
        st.markdown(user_text)
    st.session_state.history.append(HumanMessage(content=user_text))

    try:
        response = asyncio.run(
            agent.ainvoke(
                {"messages": st.session_state.history}
            )
        )

        ai_messages = [m for m in response["messages"] if isinstance(m, AIMessage)]
        final_ai_content = ai_messages[-1].content

        with st.chat_message("assistant"):
            st.markdown(final_ai_content)

        st.session_state.history.append(AIMessage(content=final_ai_content))

    except ToolException as e:
        error_msg = str(e)

        with st.chat_message("assistant"):
            st.error("⚠️ Tool execution failed")
            st.markdown(f"**Reason:** `{error_msg}`")

        print("Tool error:", error_msg)

    print("st.session_state.history:", st.session_state.history)
