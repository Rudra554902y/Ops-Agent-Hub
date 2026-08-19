import requests
import logging
from backend.config.settings import settings

logger = logging.getLogger("NotificationsEmail")

def send_acknowledgement_email(ticket_id: str, title: str, user_email: str, access_token: str) -> None:
    if not settings.resend_api_key:
        logger.warning("RESEND_API_KEY is not configured. Skipping acknowledgement email.")
        return

    if not user_email:
        logger.warning(f"Ticket {ticket_id} does not have a user email. Skipping acknowledgement email.")
        return

    logger.info(f"Sending acknowledgement email for ticket {ticket_id} to {user_email}")
    url = "https://api.resend.com/emails"
    headers = {
        "Authorization": f"Bearer {settings.resend_api_key}",
        "Content-Type": "application/json"
    }
    
    subject = f"Confirmation: Support Ticket {ticket_id} Received"
    tracking_url = f"{settings.frontend_base_url.rstrip('/')}/Ticket_Tracking?token={access_token}"
    
    html_content = f"""
    <div style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
        <h2>Support Request Received</h2>
        <p>Hello,</p>
        <p>Your support request has been successfully received.</p>
        <ul>
            <li><strong>Ticket ID:</strong> {ticket_id}</li>
            <li><strong>Title:</strong> {title}</li>
            <li><strong>Status:</strong> Processing</li>
            <li><strong>Access Token:</strong> <code style="background-color: #f1f3f5; padding: 3px 6px; border-radius: 4px; font-weight: bold; font-family: monospace;">{access_token}</code></li>
        </ul>
        <p style="margin-top: 20px;">
            <a href="{tracking_url}" style="display: inline-block; padding: 10px 20px; background-color: #007bff; color: #ffffff; text-decoration: none; border-radius: 5px; font-weight: bold;">Track Ticket Progress</a>
        </p>
        <p style="font-size: 13px; color: #666; margin-top: 15px;">
            Or copy-paste this direct URL into your browser:<br>
            <a href="{tracking_url}">{tracking_url}</a>
        </p>
    </div>
    """

    text_content = f"""Hello,

Your support request has been received.

Ticket ID: {ticket_id}
Title: {title}
Status: Processing
Access Token: {access_token}

Track your ticket here:
{tracking_url}
"""
    
    payload = {
        "from": settings.resend_from_email,
        "to": [user_email],
        "subject": subject,
        "html": html_content,
        "text": text_content
    }
    
    try:
        response = requests.post(url, json=payload, headers=headers, timeout=10)
        if response.status_code not in [200, 201]:
            raise RuntimeError(f"Resend API status {response.status_code}: {response.text}")
        logger.info(f"Acknowledgement email sent successfully for ticket {ticket_id}")
    except Exception as e:
        logger.error(f"Failed to send acknowledgement email via Resend for ticket {ticket_id}: {e}")

def send_resolution_email(ticket_id: str, title: str, response_text: str, user_email: str, access_token: str) -> None:
    if not settings.resend_api_key:
        logger.warning("RESEND_API_KEY is not configured. Skipping resolution email.")
        return

    if not user_email:
        logger.warning(f"Ticket {ticket_id} does not have a user email. Skipping resolution email.")
        return

    logger.info(f"Sending resolution email for ticket {ticket_id} to {user_email}")
    url = "https://api.resend.com/emails"
    headers = {
        "Authorization": f"Bearer {settings.resend_api_key}",
        "Content-Type": "application/json"
    }
    
    subject = f"Resolution for Support Ticket {ticket_id}"
    tracking_url = f"{settings.frontend_base_url.rstrip('/')}/Ticket_Tracking?token={access_token}"
    
    html_content = f"""
    <div style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
        <h2>Support Request Resolved</h2>
        <p>Hello,</p>
        <p>Your support request <strong>{ticket_id}</strong> has been resolved.</p>
        <ul>
            <li><strong>Ticket ID:</strong> {ticket_id}</li>
            <li><strong>Title:</strong> {title}</li>
            <li><strong>Access Token:</strong> <code style="background-color: #f1f3f5; padding: 3px 6px; border-radius: 4px; font-weight: bold; font-family: monospace;">{access_token}</code></li>
        </ul>
        <p style="margin-top: 20px;">
            <a href="{tracking_url}" style="display: inline-block; padding: 10px 20px; background-color: #28a745; color: #ffffff; text-decoration: none; border-radius: 5px; font-weight: bold;">View Resolution</a>
        </p>
        <p style="font-size: 13px; color: #666; margin-top: 15px;">
            Or copy-paste this direct URL into your browser:<br>
            <a href="{tracking_url}">{tracking_url}</a>
        </p>
    </div>
    """

    text_content = f"""Hello,

Your support request {ticket_id} has been resolved.

Ticket ID: {ticket_id}
Title: {title}
Access Token: {access_token}

View resolution:
{tracking_url}
"""
    
    payload = {
        "from": settings.resend_from_email,
        "to": [user_email],
        "subject": subject,
        "html": html_content,
        "text": text_content
    }
    
    try:
        response = requests.post(url, json=payload, headers=headers, timeout=10)
        if response.status_code not in [200, 201]:
            raise RuntimeError(f"Resend API status {response.status_code}: {response.text}")
        logger.info(f"Resolution email sent successfully for ticket {ticket_id}")
    except Exception as e:
        logger.error(f"Failed to send resolution email via Resend for ticket {ticket_id}: {e}")
