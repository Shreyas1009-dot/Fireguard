"""FIREGUARD AI - Alert Channel Adapters

Provides notification delivery channels including Twilio WhatsApp Provider and Demo Log channel.

IMPORTANT:
- WHATSAPP ONLY implementation.
- Credentials loaded from environment variables only (never logged or exposed).
- Uses configured TWILIO_WHATSAPP_TO as the ONLY test recipient.
- Handles formatting variations like 'whatsapp: +1...' -> 'whatsapp:+1...'.
"""

import logging
import os
import time
from abc import ABC, abstractmethod
from typing import List, Optional

from ml.alerts.schemas import (
    Alert, ALERT_QUEUED, ALERT_SENT, ALERT_FAILED, ALERT_DELIVERED, ALERT_SUPPRESSED,
    CHANNEL_WHATSAPP, CHANNEL_DEMO_LOG, RECIPIENT_TEST_CONTACT
)

logger = logging.getLogger(__name__)


def normalize_whatsapp_number(number_str: Optional[str]) -> str:
    """Normalize phone number string to 'whatsapp:+<E.164>' format.
    
    Handles whitespace, missing prefixes, and extra spaces.
    Examples:
        'whatsapp: +15550100001' -> 'whatsapp:+15550100001'
        '+15550199999' -> 'whatsapp:+15550199999'
    """
    if not number_str:
        return ""
    cleaned = str(number_str).strip()
    if not cleaned:
        return ""
    if cleaned.startswith("whatsapp:"):
        raw_num = cleaned[len("whatsapp:"):].strip()
        return f"whatsapp:{raw_num}"
    else:
        return f"whatsapp:{cleaned}"


class BaseAlertChannel(ABC):
    """Abstract base class for alert delivery channels."""

    @abstractmethod
    def send(self, alert: Alert) -> bool:
        """Deliver alert record."""
        pass


class InMemoryLogChannel(BaseAlertChannel):
    """Safe local in-memory log channel recording generated demo alerts."""

    def __init__(self):
        self.sent_alerts: List[Alert] = []

    def send(self, alert: Alert) -> bool:
        """Record alert in memory."""
        alert.status = "RECORDED"
        alert.delivery_status = ALERT_SENT
        self.sent_alerts.append(alert)
        return True

    def clear(self):
        """Clear recorded alerts."""
        self.sent_alerts.clear()


class ConsoleDemoChannel(BaseAlertChannel):
    """Prints demo alert details to standard output for visual inspection."""

    def send(self, alert: Alert) -> bool:
        """Print formatted demo alert to console."""
        print(f"[DEMO ALERT | {alert.severity}] -> {alert.recipient_type}: {alert.title} ({alert.message})")
        alert.status = "RECORDED"
        alert.delivery_status = ALERT_SENT
        return True


class TwilioWhatsAppProvider(BaseAlertChannel):
    """Real WhatsApp notification provider via Twilio REST API.
    
    Configuration via environment variables:
    - TWILIO_ACCOUNT_SID
    - TWILIO_AUTH_TOKEN
    - TWILIO_WHATSAPP_FROM (e.g. 'whatsapp:+14155238886')
    - TWILIO_WHATSAPP_TO   (e.g. 'whatsapp:+15550199999')
    - TWILIO_ENABLED       (e.g. 'true')
    - TWILIO_TEST_MODE     (e.g. 'true')
    
    IMPORTANT:
    - Never hardcode or log credentials.
    - Sends ONLY to configured TWILIO_WHATSAPP_TO test number.
    - Implements duplicate suppression to prevent spamming.
    """

    def __init__(self):
        self.account_sid = os.environ.get("TWILIO_ACCOUNT_SID", "").strip()
        self.auth_token = os.environ.get("TWILIO_AUTH_TOKEN", "").strip()
        self.whatsapp_from = normalize_whatsapp_number(os.environ.get("TWILIO_WHATSAPP_FROM", ""))
        self.whatsapp_to = normalize_whatsapp_number(os.environ.get("TWILIO_WHATSAPP_TO", ""))
        
        enabled_env = os.environ.get("TWILIO_ENABLED", "true").strip().lower()
        self.enabled = enabled_env in ("true", "1", "yes")

        self.is_configured = bool(
            self.enabled and self.account_sid and self.auth_token and self.whatsapp_from and self.whatsapp_to
        )

        self.sent_alerts: List[Alert] = []
        self._sent_keys = set()  # Duplicate suppression keys

        # Stats
        self.total_sent: int = 0
        self.total_failed: int = 0

    def send(self, alert: Alert) -> bool:
        """Send WhatsApp message via Twilio REST API.
        
        Delivers ONLY to configured TWILIO_WHATSAPP_TO recipient.
        """
        if not self.is_configured:
            alert.status = "NOT_CONFIGURED"
            alert.delivery_status = ALERT_FAILED
            alert.provider_response = "Twilio WhatsApp credentials or recipient not configured"
            self.sent_alerts.append(alert)
            return False

        # Duplicate suppression
        dedup_key = f"{alert.incident_id}:{alert.recipient_type}:{alert.severity}:{alert.title}"
        if dedup_key in self._sent_keys:
            alert.status = "DUPLICATE_SUPPRESSED"
            alert.delivery_status = ALERT_SUPPRESSED
            alert.provider_response = "Duplicate alert suppressed"
            self.sent_alerts.append(alert)
            return True  # Handled safely

        try:
            from twilio.rest import Client
            client = Client(self.account_sid, self.auth_token)

            whatsapp_body = f"{alert.title}\n\n{alert.message}"

            message = client.messages.create(
                body=whatsapp_body,
                from_=self.whatsapp_from,
                to=self.whatsapp_to
            )

            # Determine initial delivery status from Twilio response
            raw_status = (message.status or "sent").lower()
            if raw_status == "delivered":
                alert.delivery_status = ALERT_DELIVERED
                alert.status = "DELIVERED"
            elif raw_status in ("failed", "undelivered"):
                alert.delivery_status = ALERT_FAILED
                alert.status = "FAILED"
            else:
                alert.delivery_status = ALERT_SENT
                alert.status = "SENT"

            alert.channel = CHANNEL_WHATSAPP
            alert.provider_response = f"SID: {message.sid} (status: {message.status})"
            alert.delivery_timestamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
            alert.is_demo = False

            self._sent_keys.add(dedup_key)
            self.total_sent += 1
            logger.info("Twilio WhatsApp message sent successfully for incident %s", alert.incident_id)

        except ImportError:
            alert.status = "PROVIDER_ERROR"
            alert.delivery_status = ALERT_FAILED
            alert.provider_response = "twilio Python package not installed"
            self.total_failed += 1
            logger.error("Twilio package not installed")
            self.sent_alerts.append(alert)
            return False

        except Exception as e:
            alert.status = "FAILED"
            alert.delivery_status = ALERT_FAILED
            err_msg = str(e)
            # Remove any accidental credential references in exception string
            if self.auth_token and self.auth_token in err_msg:
                err_msg = err_msg.replace(self.auth_token, "***")
            if self.account_sid and self.account_sid in err_msg:
                err_msg = err_msg.replace(self.account_sid, "***")
            
            alert.provider_response = f"Twilio API Error: {err_msg}"
            self.total_failed += 1
            logger.error("Twilio WhatsApp delivery error: %s", type(e).__name__)
            self.sent_alerts.append(alert)
            return False

        self.sent_alerts.append(alert)
        return True

    def get_health_info(self) -> dict:
        """Return provider health status without exposing credentials."""
        return {
            "provider": "TWILIO_WHATSAPP",
            "is_configured": self.is_configured,
            "status": "CONFIGURED" if self.is_configured else "NOT_CONFIGURED",
            "channel": "WhatsApp",
            "has_from_number": bool(self.whatsapp_from),
            "has_to_number": bool(self.whatsapp_to),
            "total_sent": self.total_sent,
            "total_failed": self.total_failed,
        }


# Alias for backward compatibility
TwilioProvider = TwilioWhatsAppProvider
