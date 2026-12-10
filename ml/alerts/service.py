"""FIREGUARD AI - Alert & Notification Engine Service

Generates and dispatches alerts based on application risk rules.
Phase 6 Finalization: Implements WHATSAPP ONLY notification flow via Twilio.

DISCLAIMER:
These alert dispatch rules are internal project application logic,
NOT official emergency service protocol.
"""

import os
import time
import uuid
from typing import List, Optional, Set, Tuple

from ml.incidents.schemas import Incident
from ml.alerts.schemas import (
    Alert, ALERT_QUEUED, ALERT_SENT, ALERT_FAILED, ALERT_DELIVERED,
    CHANNEL_WHATSAPP, CHANNEL_DEMO_LOG,
    RECIPIENT_TEST_CONTACT, RECIPIENT_AUTHORITIES, RECIPIENT_FIREFIGHTERS, RECIPIENT_RESIDENTS
)
from ml.alerts.channels import BaseAlertChannel, InMemoryLogChannel, TwilioWhatsAppProvider


class AlertService:
    """Dispatches application alerts via WhatsApp (Twilio) or local demo log channel.
    
    WHATSAPP ONLY:
    Real messages are sent ONLY to the user's configured TWILIO_WHATSAPP_TO recipient.
    Duplicate alerts are suppressed automatically.
    """

    def __init__(
        self,
        channel: Optional[BaseAlertChannel] = None,
        real_provider: Optional[BaseAlertChannel] = None,
        use_real: Optional[bool] = None,
    ):
        self.demo_channel = channel or InMemoryLogChannel()
        self.real_provider = real_provider or TwilioWhatsAppProvider()
        self._sent_alert_keys: Set[Tuple[str, str, str]] = set()

        # Auto-detect real provider configuration (only if custom channel not explicitly passed)
        if use_real is None:
            self.use_real = (
                channel is None
                and self.real_provider is not None
                and hasattr(self.real_provider, "is_configured")
                and self.real_provider.is_configured
            )
        else:
            self.use_real = use_real

    @property
    def active_channel(self) -> BaseAlertChannel:
        """Return active notification channel."""
        if self.use_real and self.real_provider and getattr(self.real_provider, "is_configured", False):
            return self.real_provider
        return self.demo_channel

    def send_whatsapp_test_message(self) -> Alert:
        """Perform ONE controlled WhatsApp connectivity test message.
        
        Delivers strictly to configured TWILIO_WHATSAPP_TO.
        """
        now_str = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        alert_id = f"alt_wa_test_{uuid.uuid4().hex[:6]}"

        test_alert = Alert(
            alert_id=alert_id,
            incident_id="inc_whatsapp_connectivity_test",
            recipient_type=RECIPIENT_TEST_CONTACT,
            severity="INFO",
            title="🔥 FIREGUARD TEST ALERT",
            message="This is a controlled WhatsApp integration test.\n\nProvider: Twilio WhatsApp\nStatus: test",
            timestamp=now_str,
            channel=CHANNEL_WHATSAPP,
            status=ALERT_QUEUED,
            is_demo=not self.use_real,
        )

        if self.use_real and self.real_provider:
            self.real_provider.send(test_alert)
        else:
            self.demo_channel.send(test_alert)

        return test_alert

    def send_whatsapp_incident_alert(self, incident: Incident) -> Alert:
        """Send a controlled WhatsApp notification for a real or test incident.
        
        Delivers strictly to configured TWILIO_WHATSAPP_TO.
        """
        now_str = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        dedup_key = (incident.incident_id, RECIPIENT_TEST_CONTACT, incident.status)
        
        if dedup_key in self._sent_alert_keys:
            # Duplicate suppressed
            alert = Alert(
                alert_id=f"alt_wa_dup_{uuid.uuid4().hex[:6]}",
                incident_id=incident.incident_id,
                recipient_type=RECIPIENT_TEST_CONTACT,
                severity=incident.severity,
                title=f"🔥 FIREGUARD ALERT [SUPPRESSED]",
                message=f"Duplicate alert suppressed for incident {incident.incident_id}.",
                timestamp=now_str,
                channel=CHANNEL_WHATSAPP,
                status="DUPLICATE_SUPPRESSED",
                delivery_status="SUPPRESSED",
                is_demo=False
            )
            return alert

        # Determine prefix & title
        is_test_inc = "test" in (incident.notes or "").lower() or "test" in (incident.source or "").lower() or "test" in incident.incident_id.lower()
        title_prefix = "🔥 FIREGUARD TEST INCIDENT" if is_test_inc else "🔥 FIREGUARD EMERGENCY ALERT"

        location_str = incident.location or "Unknown Location"
        if incident.latitude is not None and incident.longitude is not None:
            location_str += f" ({incident.latitude:.4f}, {incident.longitude:.4f})"

        msg_body = (
            f"Incident ID: {incident.incident_id}\n"
            f"Severity: {incident.severity}\n"
            f"Risk Score: {incident.risk_score}/100\n"
            f"Location: {location_str}\n"
            f"Status: {incident.status}\n"
            f"Source: {incident.source_type} ({incident.source_provider or 'System'})"
        )

        alert = Alert(
            alert_id=f"alt_wa_inc_{uuid.uuid4().hex[:6]}",
            incident_id=incident.incident_id,
            recipient_type=RECIPIENT_TEST_CONTACT,
            severity=incident.severity,
            title=title_prefix,
            message=msg_body,
            timestamp=now_str,
            channel=CHANNEL_WHATSAPP,
            status=ALERT_QUEUED,
            is_demo=not self.use_real,
        )

        if self.use_real and self.real_provider:
            self.real_provider.send(alert)
        else:
            self.demo_channel.send(alert)

        self._sent_alert_keys.add(dedup_key)
        return alert

    def process_incident_alert(self, incident: Incident) -> List[Alert]:
        """Evaluate incident and dispatch alerts.
        
        WHATSAPP ONLY mode: dispatches one alert to TWILIO_WHATSAPP_TO if configured,
        or demo alerts if in demo mode.
        """
        if self.use_real and self.real_provider:
            # WHATSAPP ONLY: Send single alert to configured test contact
            alert = self.send_whatsapp_incident_alert(incident)
            return [alert]
        else:
            # Demo Mode: Generate demo log alerts
            recipients = self._determine_recipients(incident.severity)
            generated: List[Alert] = []
            for recipient in recipients:
                dedup_key = (incident.incident_id, recipient, incident.status)
                if dedup_key in self._sent_alert_keys:
                    continue

                alert = Alert(
                    alert_id=f"alt_demo_{uuid.uuid4().hex[:6]}",
                    incident_id=incident.incident_id,
                    recipient_type=recipient,
                    severity=incident.severity,
                    title=f"[DEMO ALERT] Wildfire Threat: {incident.severity}",
                    message=(
                        f"Incident {incident.incident_id} at {incident.location or 'Unknown Location'}. "
                        f"Risk Score: {incident.risk_score}/100. Status: {incident.status}."
                    ),
                    timestamp=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                    channel=CHANNEL_DEMO_LOG,
                    status=ALERT_SENT,
                    delivery_status=ALERT_SENT,
                    is_demo=True,
                )
                self.demo_channel.send(alert)
                self._sent_alert_keys.add(dedup_key)
                generated.append(alert)
            return generated

    def _determine_recipients(self, severity: str) -> List[str]:
        if severity in ("CRITICAL", "HIGH"):
            return [RECIPIENT_AUTHORITIES, RECIPIENT_FIREFIGHTERS, RECIPIENT_RESIDENTS]
        elif severity == "MODERATE":
            return [RECIPIENT_AUTHORITIES, RECIPIENT_FIREFIGHTERS]
        else:
            return []

    def get_sent_alerts(self) -> List[Alert]:
        """Retrieve all recorded alerts from active channels."""
        alerts = []
        if isinstance(self.demo_channel, InMemoryLogChannel):
            alerts.extend(self.demo_channel.sent_alerts)
        if self.real_provider and hasattr(self.real_provider, "sent_alerts"):
            alerts.extend(self.real_provider.sent_alerts)
        # Sort newest first
        alerts.sort(key=lambda a: a.timestamp, reverse=True)
        return alerts

    def get_provider_status(self) -> dict:
        """Get notification provider status information."""
        result = {
            "demo_channel": "ACTIVE",
            "use_real": self.use_real,
            "real_provider": None,
        }
        if self.real_provider and hasattr(self.real_provider, "get_health_info"):
            result["real_provider"] = self.real_provider.get_health_info()
        return result
