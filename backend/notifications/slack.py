import httpx
import logging
from backend.config.settings import settings

logger = logging.getLogger("NotificationsSlack")

async def send_slack_alert_async(ticket_id: str, title: str, confidence: float, reason: str) -> None:
    if not settings.slack_enabled:
        logger.info("Slack notifications are disabled in configuration. Skipping.")
        return

    if not settings.slack_webhook_url:
        logger.warning("Slack is enabled, but SLACK_WEBHOOK_URL is not configured. Skipping.")
        return

    logger.info(f"Sending Slack webhook alert for escalated ticket: {ticket_id}")
    
    review_url = f"{settings.frontend_base_url.rstrip('/')}/Human_Review?ticket_id={ticket_id}"
    
    # Slack block kit formatting
    payload = {
        "text": f"🚨 Escalate Ticket {ticket_id} for Human Review",
        "blocks": [
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"🚨 *Ticket Escalation for Human Review* \n\n*Ticket ID:* `{ticket_id}`\n*Title:* {title}"
                }
            },
            {
                "type": "section",
                "fields": [
                    {
                        "type": "mrkdwn",
                        "text": f"*AI Confidence Score:*\n{confidence:.2f}"
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*Escalation Reason:*\n{reason}"
                    }
                ]
            },
            {
                "type": "actions",
                "elements": [
                    {
                        "type": "button",
                        "text": {
                            "type": "plain_text",
                            "text": "Review Ticket Console"
                        },
                        "url": review_url,
                        "style": "primary"
                    }
                ]
            }
        ]
    }
    
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(settings.slack_webhook_url, json=payload, timeout=10)
            if response.status_code not in [200, 201]:
                raise RuntimeError(f"Slack webhook returned status {response.status_code}: {response.text}")
            logger.info(f"Slack webhook alert successfully delivered for ticket {ticket_id}")
    except Exception as e:
        logger.error(f"Failed to post Slack webhook alert for ticket {ticket_id}: {e}")
        # Re-raise so calling tools can catch and handle it without crashing main workflow execution
        raise e
