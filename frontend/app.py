import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import streamlit as st

st.set_page_config(
    page_title="Ops Agent Hub Console",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Apply premium modern design styling using CSS inject
st.markdown("""
<style>
    .main-title {
        font-size: 3rem;
        font-weight: 700;
        background: linear-gradient(90deg, #1f4068, #162447, #e43f5a);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0.5rem;
    }
    .subtitle {
        font-size: 1.25rem;
        color: #666;
        margin-bottom: 2rem;
    }
    .feature-card {
        padding: 1.5rem;
        border-radius: 10px;
        background: rgba(255, 255, 255, 0.05);
        border: 1px solid rgba(0, 0, 0, 0.1);
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.05);
        margin-bottom: 1.5rem;
    }
</style>
""", unsafe_allow_html=True)

st.markdown('<h1 class="main-title">Ops Agent Hub Console</h1>', unsafe_allow_html=True)
st.markdown('<p class="subtitle">An Intelligent Multi-Agent Workflow for IT Operations & Ticket Resolution</p>', unsafe_allow_html=True)

st.write("---")

col1, col2 = st.columns(2)

with col1:
    st.markdown("""
    <div class="feature-card">
        <h3>📋 Customer Portal</h3>
        <p>Submit and track your support tickets. Receive immediate email tracking links and get notified as soon as a resolution is ready.</p>
    </div>
    """, unsafe_allow_html=True)
    if st.button("Go to Ticket Submission", type="primary", use_container_width=True):
        st.switch_page("pages/Ticket_Submission.py")

with col2:
    st.markdown("""
    <div class="feature-card">
        <h3>🛠️ Operator Workspace</h3>
        <p>Review escalated high-priority requests, inspect agent retrieved context, audit execution logs, and provide human-in-the-loop validation.</p>
    </div>
    """, unsafe_allow_html=True)
    if st.button("Open Human Review Console", use_container_width=True):
        st.switch_page("pages/Human_Review.py")

st.write("")
st.write("")

with st.expander("ℹ️ About the Architecture"):
    st.markdown("""
    The Ops Agent Hub leverages a multi-agent orchestration pattern built on:
    *   **Triage Agent:** Categorizes tickets and assigns initial severity.
    *   **Knowledge Retrieval Service:** Performs semantic searches on ChromaDB with Gemini Vision OCR capabilities.
    *   **Action Agent:** Formulates resolutions strictly grounded in verified documentation.
    *   **Validation Agent:** Evaluates resolution confidence against thresholds to resolve automatically or route to human review.
    """)
