"""FIREGUARD AI - Alert Engine Schemas

Defines Alert data model, delivery statuses, and channels.
Phase 6: Added WhatsApp channel support, delivery tracking fields, and safe status models.
"""

from dataclasses import dataclass, field
from typing import Optional
import time
import uuid


# Recipient Categories
RECIPIENT_TEST_CONTACT = "TEST CONTACT"
RECIPIENT_AUTHORITIES = "AUTHORITIES"
RECIPIENT_FIREFIGHTERS = "FIREFIGHTERS"
RECIPIENT_RESIDENTS = "RESIDENTS"

# Channels
CHANNEL_WHATSAPP = "WhatsApp"
CHANNEL_DEMO_LOG = "DEMO_LOG"

# Alert delivery statuses
ALERT_QUEUED = "QUEUED"
ALERT_SENT = "SENT"
ALERT_FAILED = "FAILED"
ALERT_DELIVERED = "DELIVERED"
ALERT_SUPPRESSED = "SUPPRESSED"


@dataclass
class Alert:
    """Represents a generated notification record."""
    alert_id: str
    incident_id: str
    recipient_type: str
    severity: str
    title: str
    message: str
    timestamp: str
    channel: str = CHANNEL_DEMO_LOG
    status: str = "RECORDED"
    delivery_status: Optional[str] = None
    provider_response: Optional[str] = None
    delivery_timestamp: Optional[str] = None
    is_demo: bool = True

    def to_dict(self) -> dict:
        """Convert alert object to standard dictionary."""
        return {
            "alert_id": self.alert_id,
            "incident_id": self.incident_id,
            "recipient_type": self.recipient_type,
            "severity": self.severity,
            "title": self.title,
            "message": self.message,
            "timestamp": self.timestamp,
            "channel": self.channel,
            "status": self.status,
            "delivery_status": self.delivery_status,
            "provider_response": self.provider_response,
            "delivery_timestamp": self.delivery_timestamp,
            "is_demo": self.is_demo
        }
