"""FIREGUARD AI - Phase 4.5 Alert Engine Unit Tests

Tests rule-based alert generation, recipient category mapping,
duplicate alert suppression, and demo mode verification.
"""

import unittest

from ml.incidents.schemas import Incident, STATUS_VERIFIED
from ml.alerts.schemas import (
    Alert,
    RECIPIENT_AUTHORITIES,
    RECIPIENT_FIREFIGHTERS,
    RECIPIENT_RESIDENTS
)
from ml.alerts.channels import InMemoryLogChannel
from ml.alerts.service import AlertService


class TestPhase4Alerts(unittest.TestCase):

    def setUp(self):
        self.channel = InMemoryLogChannel()
        self.service = AlertService(channel=self.channel)

    def test_01_critical_and_high_severity_alerts(self):
        """Verify CRITICAL and HIGH severities notify Authorities, Firefighters, and Residents."""
        incident = Incident(
            incident_id="inc_crit_1",
            created_at="2026-08-23T18:00:00Z",
            updated_at="2026-08-23T18:00:00Z",
            status=STATUS_VERIFIED,
            severity="CRITICAL",
            risk_score=92.0,
            fire_confidence=0.95,
            smoke_confidence=0.88,
            detection_count=4,
            location="Sector Alpha"
        )

        alerts = self.service.process_incident_alert(incident)
        self.assertEqual(len(alerts), 3)

        recipients = [a.recipient_type for a in alerts]
        self.assertIn(RECIPIENT_AUTHORITIES, recipients)
        self.assertIn(RECIPIENT_FIREFIGHTERS, recipients)
        self.assertIn(RECIPIENT_RESIDENTS, recipients)

        # All alerts must be marked as demo alerts
        for a in alerts:
            self.assertTrue(a.is_demo)
            self.assertEqual(a.incident_id, "inc_crit_1")

    def test_02_moderate_severity_alerts(self):
        """Verify MODERATE severity notifies Authorities and Firefighters only."""
        incident = Incident(
            incident_id="inc_mod_1",
            created_at="2026-08-23T18:00:00Z",
            updated_at="2026-08-23T18:00:00Z",
            status=STATUS_VERIFIED,
            severity="MODERATE",
            risk_score=45.0,
            fire_confidence=0.50,
            smoke_confidence=0.40,
            detection_count=1
        )

        alerts = self.service.process_incident_alert(incident)
        self.assertEqual(len(alerts), 2)

        recipients = [a.recipient_type for a in alerts]
        self.assertIn(RECIPIENT_AUTHORITIES, recipients)
        self.assertIn(RECIPIENT_FIREFIGHTERS, recipients)
        self.assertNotIn(RECIPIENT_RESIDENTS, recipients)

    def test_03_low_severity_no_emergency_alerts(self):
        """Verify LOW severity generates 0 emergency alerts (recorded in log only)."""
        incident = Incident(
            incident_id="inc_low_1",
            created_at="2026-08-23T18:00:00Z",
            updated_at="2026-08-23T18:00:00Z",
            status=STATUS_VERIFIED,
            severity="LOW",
            risk_score=15.0,
            fire_confidence=0.20,
            smoke_confidence=0.10,
            detection_count=0
        )

        alerts = self.service.process_incident_alert(incident)
        self.assertEqual(len(alerts), 0)

    def test_04_duplicate_alert_suppression(self):
        """Verify processing the same incident with identical status suppresses duplicate alerts."""
        incident = Incident(
            incident_id="inc_dup_1",
            created_at="2026-08-23T18:00:00Z",
            updated_at="2026-08-23T18:00:00Z",
            status=STATUS_VERIFIED,
            severity="HIGH",
            risk_score=70.0,
            fire_confidence=0.80,
            smoke_confidence=0.70,
            detection_count=2
        )

        # First pass -> 3 alerts generated
        alerts1 = self.service.process_incident_alert(incident)
        self.assertEqual(len(alerts1), 3)

        # Second pass with same status -> 0 new alerts generated
        alerts2 = self.service.process_incident_alert(incident)
        self.assertEqual(len(alerts2), 0)


if __name__ == "__main__":
    unittest.main()
