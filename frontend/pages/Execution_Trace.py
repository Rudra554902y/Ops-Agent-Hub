import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

import streamlit as st
from datetime import datetime
from frontend.api import APIClient

st.set_page_config(page_title="Execution Trace - Ops Agent Hub", page_icon="⚙️", layout="wide")

st.markdown("""
<style>
    .trace-title {
        font-size: 2.25rem;
        font-weight: 700;
        color: #1f4068;
        margin-bottom: 0.25rem;
    }
    .trace-desc {
        color: #666;
        margin-bottom: 2rem;
    }
</style>
""", unsafe_allow_html=True)

st.markdown('<h1 class="trace-title">Execution Trace Viewer</h1>', unsafe_allow_html=True)
st.markdown('<p class="trace-desc">Audit tool to inspect agent node actions and step execution history.</p>', unsafe_allow_html=True)

st.write("---")

ticket_id = st.text_input("Enter Ticket ID:", placeholder="e.g. TKT-RESOLVE-1000")
if ticket_id:
    ticket_id = ticket_id.strip()

if ticket_id:
    with st.spinner("Fetching execution trace history..."):
        try:
            ticket_details = APIClient.get_ticket(ticket_id)
            
            st.markdown(f"### Execution Flow Details")
            st.markdown(f"**Ticket ID:** `{ticket_details['ticket_id']}`")
            st.markdown(f"**Thread ID:** `{ticket_details.get('thread_id', 'N/A')}`")
            st.markdown(f"**Current Status:** `{ticket_details.get('status', 'processing')}`")
            
            trace_logs = ticket_details.get("trace", [])
            
            if trace_logs:
                st.write("Click on each node step to expand details:")
                for idx, log in enumerate(trace_logs):
                    node_name = log.get("node", "UnknownNode")
                    status = log.get("status", "SUCCESS")
                    duration = log.get("duration_ms", 0)
                    timestamp = log.get("time", "")
                    message = log.get("message", "")
                    
                    status_emoji = "✅" if status == "SUCCESS" else "❌"
                    
                    expander_label = f"Step {idx + 1}: {status_emoji} Node '{node_name}' (Duration: {duration} ms)"
                    
                    with st.expander(expander_label):
                        st.markdown(f"**Timestamp:** `{timestamp}`")
                        st.markdown(f"**Status:** `{status}`")
                        st.markdown(f"**Duration:** `{duration} ms`")
                        st.markdown(f"**Execution Log Message:**")
                        st.info(message)
            else:
                st.warning("⚠️ No execution trace log records found for this ticket ID.")
                
        except Exception as e:
            st.error(f"❌ Ticket ID '{ticket_id}' was not found.")
            st.exception(e)
else:
    st.info("👉 Enter a valid Ticket ID to audit the LangGraph execution flow history.")
