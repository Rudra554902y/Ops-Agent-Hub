import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

import streamlit as st
from datetime import datetime
from frontend.api import APIClient

st.set_page_config(page_title="Ticket Tracking - Ops Agent Hub", page_icon="🔍", layout="centered")

st.markdown("""
<style>
    .track-title {
        font-size: 2.25rem;
        font-weight: 700;
        color: #1f4068;
        margin-bottom: 0.25rem;
    }
    .track-desc {
        color: #666;
        margin-bottom: 2rem;
    }
    .status-badge {
        padding: 0.25rem 0.5rem;
        border-radius: 4px;
        font-weight: bold;
        display: inline-block;
    }
    .status-processing {
        background-color: #ffeeba;
        color: #856404;
    }
    .status-waiting {
        background-color: #d1ecf1;
        color: #0c5460;
    }
    .status-resolved {
        background-color: #d4edda;
        color: #155724;
    }
</style>
""", unsafe_allow_html=True)

st.markdown('<h1 class="track-title">Ticket Tracking</h1>', unsafe_allow_html=True)
st.markdown('<p class="track-desc">Enter your secure access token below to view current ticket lifecycle status.</p>', unsafe_allow_html=True)

st.write("---")

# Retrieve token from URL parameters
token = st.query_params.get("token")

if not token:
    token = st.text_input("Secure Access Token", type="password", placeholder="Enter the access token from your email...")
    if token:
        # Update URL parameter dynamically
        st.query_params["token"] = token
        st.rerun()

if token:
    with st.spinner("Fetching ticket tracking details..."):
        try:
            ticket = APIClient.track_ticket(token)
            
            st.markdown(f"### Ticket Information")
            st.markdown(f"**Ticket ID:** `{ticket['ticket_id']}`")
            st.markdown(f"**Title:** {ticket['title']}")
            
            # Format times
            created_at = datetime.fromisoformat(ticket['created_at'].replace('Z', '+00:00'))
            st.markdown(f"**Created Time:** {created_at.strftime('%Y-%m-%d %H:%M:%S UTC')}")
            
            if ticket.get('updated_at'):
                updated_at = datetime.fromisoformat(ticket['updated_at'].replace('Z', '+00:00'))
                st.markdown(f"**Last Updated Time:** {updated_at.strftime('%Y-%m-%d %H:%M:%S UTC')}")
            
            # Status styling and custom messages
            status = ticket['status']
            if status == "processing":
                st.markdown('**Current Status:** <span class="status-badge status-processing">Processing</span>', unsafe_allow_html=True)
                st.info("ℹ️ Your request is currently being processed.")
            elif status == "waiting_human":
                st.markdown('**Current Status:** <span class="status-badge status-waiting">Waiting Review</span>', unsafe_allow_html=True)
                st.warning("⏳ Your request is currently under manual review.")
            elif status == "resolved":
                st.markdown('**Current Status:** <span class="status-badge status-resolved">Resolved</span>', unsafe_allow_html=True)
                st.success("✅ Resolution complete!")
                
                # Display resolution details
                st.markdown("### 📝 Final Resolution")
                st.info(ticket['resolution'])
                
                if ticket.get('resolved_at'):
                    resolved_at = datetime.fromisoformat(ticket['resolved_at'].replace('Z', '+00:00'))
                    st.markdown(f"**Resolution Time:** {resolved_at.strftime('%Y-%m-%d %H:%M:%S UTC')}")
            else:
                st.markdown(f"**Current Status:** `{status}`")
                
        except Exception as e:
            st.error(f"❌ Failed to retrieve ticket details. The access token might be invalid or expired.")
            st.exception(e)
else:
    st.info("👉 Please provide a valid secure access token to fetch tracking details.")
