import streamlit as st
import os
import json
from symbiotic_core import SymbioticAgent

# Page configuration
st.set_page_config(page_title="Symbiotic AI", page_icon="🔮", layout="wide")

# Initialize agent in session state
if "agent" not in st.session_state:
    st.session_state.agent = SymbioticAgent()

if "messages" not in st.session_state:
    st.session_state.messages = []

# Sidebar for Mental State and Memory
with st.sidebar:
    st.title("🧠 Internal State")
    
    # Display detected emotion (from last analysis)
    if "last_analysis" in st.session_state:
        st.subheader("Current Emotion")
        emotion = st.session_state.last_analysis.get("emotion", "neutral")
        st.info(f"Detected: {emotion}")
        
        st.subheader("Intent")
        st.write(st.session_state.last_analysis.get("intent", "Unknown"))

    st.divider()
    
    st.title("📝 Memory")
    # Semantic Memory
    st.subheader("Semantic (Facts)")
    st.json(st.session_state.agent.memory.semantic)
    
    # Episodic Memory (Recent)
    st.subheader("Episodic (Recent)")
    recent = st.session_state.agent.memory.episodic[-5:]
    for m in recent:
        st.text(f"[{m['timestamp'][-8:]}] {m['role']}: {m['content'][:50]}...")

# Main Chat Interface
st.title("🔮 Symbiotic AI")
st.caption("A dual-process AI agent focused on empathy and growth.")

# Display chat history
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Chat input
if prompt := st.chat_input("What's on your mind?"):
    # Add user message to history
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # Generate response
    with st.spinner("🧠 Thinking..."):
        # We need to intercept the analysis to show it in the UI
        # For now, we'll just call chat and assume it updates internal state
        # In a more advanced version, we'd refactor SymbioticAgent to return analysis
        
        # Manually trigger analysis for the UI display
        analysis = st.session_state.agent._analyze_emotions_and_intent(prompt)
        st.session_state.last_analysis = analysis
        
        # Get the actual chat response
        response = st.session_state.agent.chat(prompt)
        
    # Add AI response to history
    st.session_state.messages.append({"role": "assistant", "content": response})
    with st.chat_message("assistant"):
        st.markdown(response)
        
    # Rerun to update sidebar
    st.rerun()
