import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

import streamlit as st
from frontend.api import APIClient

st.set_page_config(page_title="Human Review Console - Ops Agent Hub", page_icon="🛠️", layout="wide")

st.markdown("""
<style>
    .review-title {
        font-size: 2.25rem;
        font-weight: 700;
        color: #1f4068;
        margin-bottom: 0.25rem;
    }
    .review-desc {
        color: #666;
        margin-bottom: 2rem;
    }
    .meta-card {
        padding: 1rem;
        border-radius: 6px;
        background: #f8f9fa;
        border: 1px solid #e9ecef;
        margin-bottom: 1rem;
    }
</style>
""", unsafe_allow_html=True)

st.markdown('<h1 class="review-title">Human Review Console</h1>', unsafe_allow_html=True)
st.markdown('<p class="review-desc">Operator validation panel for escalated IT support requests.</p>', unsafe_allow_html=True)

st.write("---")

# Retrieve list of escalated tickets
escalated_list = []
try:
    escalated_list = APIClient.get_escalated_tickets()
except Exception as e:
    st.error(f"❌ Failed to fetch escalated tickets: {e}")

# Read deep link ticket_id parameter
url_ticket_id = st.query_params.get("ticket_id")
selected_ticket_id = None

if url_ticket_id:
    # Verify the deep linked ticket is escalated
    escalated_ids = [t["ticket_id"] for t in escalated_list]
    if url_ticket_id in escalated_ids:
        selected_ticket_id = url_ticket_id
        st.info(f"👉 Automatically selected ticket `{url_ticket_id}` via deep link.")
    else:
        st.warning(f"⚠️ Ticket `{url_ticket_id}` was not found in the review queue (it might be already resolved).")

if not selected_ticket_id:
    if escalated_list:
        ticket_options = {f"{t['title']} ({t['ticket_id']})": t["ticket_id"] for t in escalated_list}
        selected_label = st.selectbox("Select a ticket to review:", list(ticket_options.keys()))
        selected_ticket_id = ticket_options[selected_label]
    else:
        st.success("🎉 No tickets currently require manual review.")
        st.stop()

if selected_ticket_id:
    with st.spinner("Loading ticket review details..."):
        try:
            review_details = APIClient.get_ticket_review(selected_ticket_id)
            
            # Form displays details in the exact requested order
            
            # 1. Ticket Title
            st.subheader("1. Ticket Title")
            st.info(review_details.get("title", "Support Request"))
            
            # 2. Description
            st.subheader("2. Description")
            st.text_area("Ticket raw text", value=review_details.get("ticket", ""), height=100, disabled=True)
            
            # 3. Escalation Reason
            st.subheader("3. Escalation Reason")
            st.error(review_details.get("reason", "Low confidence score"))
            
            # 4. AI Confidence
            st.subheader("4. AI Confidence Score")
            st.metric(label="AI Triage/Resolution Confidence", value=f"{review_details.get('confidence', 0.0):.2%}")
            
            # 5. Retrieved Knowledge Snippets
            st.subheader("5. Retrieved Knowledge Base Snippets")
            snippets = review_details.get("retrieved_documents", [])
            if snippets:
                for idx, doc in enumerate(snippets):
                    with st.expander(f"Context Chunk #{idx + 1}"):
                        st.markdown(doc)
            else:
                st.warning("⚠️ No matching context documents were found in the database.")
                
            st.write("---")
            
            # 6. Draft Response (editable)
            st.subheader("6. Final Customer Response Draft")
            draft_response = review_details.get("draft_response", "")
            
            # State management for edited draft response
            edited_response = st.text_area(
                "Modify the resolution response to deliver to the customer:",
                value=draft_response,
                height=250,
                key="edited_response_area"
            )
            
            col1, col2 = st.columns(2)
            with col1:
                if st.button("Approve & Send Resolution", type="primary", use_container_width=True):
                    if not edited_response.strip():
                        st.error("⚠️ Response text cannot be empty.")
                    else:
                        with st.spinner("Resolving ticket..."):
                            APIClient.resume_ticket(selected_ticket_id, edited_response, approved=True)
                            st.success("✅ Ticket approved and resolved! Resolution email dispatched.")
                            st.balloons()
                            st.query_params.clear()
                            st.button("Reload Review Queue", on_click=lambda: None)
            with col2:
                if st.button("Reject & Re-run Orchestrator", use_container_width=True):
                    with st.spinner("Re-submitting to LangGraph pipeline..."):
                        APIClient.resume_ticket(selected_ticket_id, edited_response, approved=False)
                        st.warning("🔄 Ticket rejected. AI workflow restarted with operator comments.")
                        st.query_params.clear()
                        st.button("Reload Review Queue", on_click=lambda: None)
            
            # File Uploader Section for KB updates
            st.write("---")
            st.subheader("📚 Ingest Configuration Correction to Knowledge Base")
            st.markdown("If the existing knowledge base has missing or outdated documentation, upload a corrected document here before resolving the ticket:")
            
            uploaded_file = st.file_uploader("Upload Correction File (TXT, MD, PDF, DOCX)", type=["txt", "md", "pdf", "docx"], key="reviewer_kb_upload")
            
            if uploaded_file is not None:
                cat_options = ["Authentication", "VPN", "Email", "Network", "Cloud", "Security", "Databases", "Applications", "Infrastructure"]
                ticket_category = review_details.get("category", "General")
                selected_cat = st.selectbox(
                    "Document Category", 
                    options=cat_options, 
                    index=cat_options.index(ticket_category) if ticket_category in cat_options else 0
                )
                doc_desc = st.text_input("Document Description", value=f"Knowledge correction from review of Ticket {selected_ticket_id}")
                
                if st.button("Upload & Ingest to KB"):
                    with st.spinner("Parsing and embedding file chunks..."):
                        try:
                            file_content = uploaded_file.read()
                            APIClient.upload_document(file_content, uploaded_file.name, selected_cat, doc_desc)
                            st.success(f"🎉 Successfully ingested '{uploaded_file.name}' into ChromaDB knowledge base!")
                        except Exception as e:
                            st.error(f"❌ Failed to ingest document: {e}")
                        
        except Exception as e:
            st.error(f"❌ Failed to load ticket details: {e}")
            st.exception(e)
