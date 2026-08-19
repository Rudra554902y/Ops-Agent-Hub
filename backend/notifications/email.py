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
    <p>Hello,</p>
    <p>Your support request has been successfully received.</p>
    <p><strong>Ticket ID:</strong> {ticket_id}</p>
    <p><strong>Title:</strong> {title}</p>
    <p><strong>Status:</strong> processing</p>
    <p>You can monitor the progress of your request at any time using the following secure link:</p>
    <p><a href="{tracking_url}" style="display: inline-block; padding: 10px 20px; background-color: #007bff; color: white; text-decoration: none; border-radius: 5px;">Track Ticket Progress</a></p>
    """
    
    payload = {
        "from": settings.resend_from_email,
        "to": [user_email],
        "subject": subject,
        "html": html_content
    }
    
    try:
        response = requests.post(url, json=payload, headers=headers, timeout=10)
        if response.status_code not in [200, 201]:
            raise RuntimeError(f"Resend API status {response.status_code}: {response.text}")
        logger.info(f"Acknowledgement email sent successfully for ticket {ticket_id}")
    except Exception as e:
        logger.error(f"Failed to send acknowledgement email via Resend for ticket {ticket_id}: {e}")
        raise e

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
    <p>Hello,</p>
    <p>Your support request has been resolved.</p>
    <p><strong>Ticket ID:</strong> {ticket_id}</p>
    <p><strong>Title:</strong> {title}</p>
    <p>Click below to view the complete resolution response securely:</p>
    <p><a href="{tracking_url}" style="display: inline-block; padding: 10px 20px; background-color: #007bff; color: white; text-decoration: none; border-radius: 5px;">View Resolution</a></p>
    """
    
    payload = {
        "from": settings.resend_from_email,
        "to": [user_email],
        "subject": subject,
        "html": html_content
    }
    
    try:
        response = requests.post(url, json=payload, headers=headers, timeout=10)
        if response.status_code not in [200, 201]:
            raise RuntimeError(f"Resend API status {response.status_code}: {response.text}")
        logger.info(f"Resolution email sent successfully for ticket {ticket_id}")
    except Exception as e:
        logger.error(f"Failed to send resolution email via Resend for ticket {ticket_id}: {e}")
        raise e
