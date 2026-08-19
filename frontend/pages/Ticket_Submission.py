import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

import streamlit as st
from frontend.api import APIClient

st.set_page_config(page_title="Ticket Submission - Ops Agent Hub", page_icon="📋", layout="centered")

st.markdown("""
<style>
    .submit-title {
        font-size: 2.25rem;
        font-weight: 700;
        color: #1f4068;
        margin-bottom: 0.25rem;
    }
    .submit-desc {
        color: #666;
        margin-bottom: 2rem;
    }
</style>
""", unsafe_allow_html=True)

st.markdown('<h1 class="submit-title">Submit Support Ticket</h1>', unsafe_allow_html=True)
st.markdown('<p class="submit-desc">Describe your request below. A secure tracking link will be emailed immediately.</p>', unsafe_allow_html=True)

st.write("---")

with st.form("ticket_form", clear_on_submit=True):
    title = st.text_input("Title", placeholder="e.g. Cannot connect to company VPN", help="Brief summary of the issue")
    description = st.text_area("Description", placeholder="Please provide details about the issue...", height=150)
    email = st.text_input("User Email", placeholder="your.name@company.com", help="We will send tracking updates here")
    
    submitted = st.form_submit_button("Submit Request", type="primary")

if "submitted_tickets" not in st.session_state:
    st.session_state.submitted_tickets = set()

if submitted:
    if not title or not description or not email:
        st.error("⚠️ All fields (Title, Description, User Email) are required to submit a ticket.")
    elif "@" not in email or "." not in email:
        st.error("⚠️ Please enter a valid email address.")
    else:
        submission_key = f"{title.strip()}_{description.strip()}_{email.strip()}"
        if submission_key in st.session_state.submitted_tickets:
            st.warning("⚠️ This ticket has already been submitted in this session.")
        else:
            with st.spinner("Submitting request..."):
                try:
                    res = APIClient.create_ticket(title, description, email)
                    st.session_state.submitted_tickets.add(submission_key)
                    st.success("🎉 Support Ticket Submitted Successfully!")
                    st.markdown(f"**Ticket ID:** `{res.get('ticket_id')}`")
                    if res.get("access_token"):
                        st.markdown(f"**Access Token:** `{res.get('access_token')}`")
                    st.info("ℹ️ An acknowledgement email containing your access token and secure tracking link has also been sent to your email address.")
                    if res.get("access_token"):
                        st.page_link(f"pages/Ticket_Tracking.py", label="👉 Go to Ticket Tracking", icon="🔍", use_container_width=True)
                except Exception as e:
                    st.error(f"❌ Failed to submit ticket: {e}")
