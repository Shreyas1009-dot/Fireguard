"""FIREGUARD AI - Phase 6 Alert & WhatsApp Notification Tests

Unit tests covering TwilioWhatsAppProvider, duplicate suppression, secret redaction,
and notification status tracking.

IMPORTANT: Unit tests use mocks and MUST NOT send real WhatsApp messages.
"""

import os
import unittest
from unittest.mock import patch, MagicMock

from ml.alerts.service import AlertService
from ml.alerts.channels import (
    InMemoryLogChannel, TwilioWhatsAppProvider, normalize_whatsapp_number
)
from ml.alerts.schemas import (
    Alert, ALERT_SENT, ALERT_FAILED, ALERT_DELIVERED, ALERT_SUPPRESSED,
    CHANNEL_WHATSAPP, CHANNEL_DEMO_LOG, RECIPIENT_TEST_CONTACT
)
from ml.incidents.schemas import Incident


class TestWhatsAppNumberNormalization(unittest.TestCase):

    def test_normalize_number_formats(self):
        self.assertEqual(normalize_whatsapp_number("whatsapp: +15550100001"), "whatsapp:+15550100001")
        self.assertEqual(normalize_whatsapp_number("whatsapp:+15550199999"), "whatsapp:+15550199999")
        self.assertEqual(normalize_whatsapp_number("+15550199999"), "whatsapp:+15550199999")
        self.assertEqual(normalize_whatsapp_number(""), "")


class TestTwilioWhatsAppProvider(unittest.TestCase):

    def test_unconfigured_provider(self):
        with patch.dict(os.environ, {"TWILIO_ACCOUNT_SID": "", "TWILIO_AUTH_TOKEN": ""}, clear=True):
            provider = TwilioWhatsAppProvider()
            self.assertFalse(provider.is_configured)
            info = provider.get_health_info()
            self.assertEqual(info["status"], "NOT_CONFIGURED")

    def test_configured_provider_env(self):
        env_vars = {
            "TWILIO_ACCOUNT_SID": "AC12345",
            "TWILIO_AUTH_TOKEN": "secret_token_123",
            "TWILIO_WHATSAPP_FROM": "whatsapp:+15550100001",
            "TWILIO_WHATSAPP_TO": "whatsapp:+15550199999",
            "TWILIO_ENABLED": "true"
        }
        with patch.dict(os.environ, env_vars):
            provider = TwilioWhatsAppProvider()
            self.assertTrue(provider.is_configured)
            self.assertEqual(provider.whatsapp_from, "whatsapp:+15550100001")
            self.assertEqual(provider.whatsapp_to, "whatsapp:+15550199999")

    def test_health_no_secrets_exposed(self):
        env_vars = {
            "TWILIO_ACCOUNT_SID": "AC12345_SECRET",
            "TWILIO_AUTH_TOKEN": "SUPER_SECRET_TOKEN",
            "TWILIO_WHATSAPP_FROM": "whatsapp:+15550100001",
            "TWILIO_WHATSAPP_TO": "whatsapp:+15550199999",
        }
        with patch.dict(os.environ, env_vars):
            provider = TwilioWhatsAppProvider()
            info = provider.get_health_info()
            info_str = str(info)
            self.assertNotIn("SUPER_SECRET_TOKEN", info_str)
            self.assertNotIn("AC12345_SECRET", info_str)

    @patch("twilio.rest.Client")
    def test_successful_mocked_whatsapp_send(self, mock_twilio_client):
        # Mock Twilio client message creation
        mock_msg = MagicMock()
        mock_msg.sid = "SM1234567890abcdef"
        mock_msg.status = "sent"
        
        mock_instance = mock_twilio_client.return_value
        mock_instance.messages.create.return_value = mock_msg

        env_vars = {
            "TWILIO_ACCOUNT_SID": "ACtest",
            "TWILIO_AUTH_TOKEN": "authtest",
            "TWILIO_WHATSAPP_FROM": "whatsapp:+15550100001",
            "TWILIO_WHATSAPP_TO": "whatsapp:+15550199999",
            "TWILIO_ENABLED": "true"
        }
        with patch.dict(os.environ, env_vars):
            provider = TwilioWhatsAppProvider()
            alert = Alert(
                alert_id="alt_test_1",
                incident_id="inc_test_1",
                recipient_type=RECIPIENT_TEST_CONTACT,
                severity="HIGH",
                title="Test Title",
                message="Test Message",
                timestamp="2026-08-25T12:00:00Z"
            )

            success = provider.send(alert)
            self.assertTrue(success)
            self.assertEqual(alert.status, "SENT")
            self.assertEqual(alert.channel, CHANNEL_WHATSAPP)
            self.assertIn("SM1234567890abcdef", alert.provider_response)
            self.assertFalse(alert.is_demo)

    @patch("twilio.rest.Client")
    def test_whatsapp_duplicate_suppression(self, mock_twilio_client):
        mock_msg = MagicMock()
        mock_msg.sid = "SM_dup_test"
        mock_msg.status = "sent"
        mock_twilio_client.return_value.messages.create.return_value = mock_msg

        env_vars = {
            "TWILIO_ACCOUNT_SID": "ACtest",
            "TWILIO_AUTH_TOKEN": "authtest",
            "TWILIO_WHATSAPP_FROM": "whatsapp:+15550100001",
            "TWILIO_WHATSAPP_TO": "whatsapp:+15550199999",
            "TWILIO_ENABLED": "true"
        }
        with patch.dict(os.environ, env_vars):
            provider = TwilioWhatsAppProvider()
            alert1 = Alert(
                alert_id="alt_dup_1", incident_id="inc_dup", recipient_type=RECIPIENT_TEST_CONTACT,
                severity="HIGH", title="Dup Title", message="Dup Msg", timestamp="2026-08-25T12:00:00Z"
            )
            alert2 = Alert(
                alert_id="alt_dup_2", incident_id="inc_dup", recipient_type=RECIPIENT_TEST_CONTACT,
                severity="HIGH", title="Dup Title", message="Dup Msg", timestamp="2026-08-25T12:01:00Z"
            )

            res1 = provider.send(alert1)
            res2 = provider.send(alert2)

            self.assertTrue(res1)
            self.assertTrue(res2)
            self.assertEqual(alert1.status, "SENT")
            self.assertEqual(alert2.status, "DUPLICATE_SUPPRESSED")
            # Verify Twilio API was called only ONCE
            self.assertEqual(mock_twilio_client.return_value.messages.create.call_count, 1)

    @patch("twilio.rest.Client")
    def test_provider_failure_handling(self, mock_twilio_client):
        mock_twilio_client.return_value.messages.create.side_effect = Exception("Twilio API Error")

        env_vars = {
            "TWILIO_ACCOUNT_SID": "ACtest",
            "TWILIO_AUTH_TOKEN": "authtest",
            "TWILIO_WHATSAPP_FROM": "whatsapp:+15550100001",
            "TWILIO_WHATSAPP_TO": "whatsapp:+15550199999",
            "TWILIO_ENABLED": "true"
        }
        with patch.dict(os.environ, env_vars):
            provider = TwilioWhatsAppProvider()
            alert = Alert(
                alert_id="alt_fail_1", incident_id="inc_fail", recipient_type=RECIPIENT_TEST_CONTACT,
                severity="HIGH", title="Fail Title", message="Fail Msg", timestamp="2026-08-25T12:00:00Z"
            )

            success = provider.send(alert)
            self.assertFalse(success)
            self.assertEqual(alert.status, "FAILED")
            self.assertEqual(alert.delivery_status, ALERT_FAILED)


class TestAlertServiceWhatsApp(unittest.TestCase):

    def test_send_whatsapp_test_message_demo_mode(self):
        service = AlertService(use_real=False)
        alert = service.send_whatsapp_test_message()
        self.assertEqual(alert.recipient_type, RECIPIENT_TEST_CONTACT)
        self.assertIn("WhatsApp", alert.channel)
        self.assertTrue(alert.is_demo)

    @patch("twilio.rest.Client")
    def test_send_whatsapp_test_message_real_mode(self, mock_twilio_client):
        mock_msg = MagicMock()
        mock_msg.sid = "SM_test_msg"
        mock_msg.status = "sent"
        mock_twilio_client.return_value.messages.create.return_value = mock_msg

        env_vars = {
            "TWILIO_ACCOUNT_SID": "ACtest",
            "TWILIO_AUTH_TOKEN": "authtest",
            "TWILIO_WHATSAPP_FROM": "whatsapp:+15550100001",
            "TWILIO_WHATSAPP_TO": "whatsapp:+15550199999",
            "TWILIO_ENABLED": "true"
        }
        with patch.dict(os.environ, env_vars):
            provider = TwilioWhatsAppProvider()
            service = AlertService(real_provider=provider, use_real=True)
            alert = service.send_whatsapp_test_message()

            self.assertEqual(alert.recipient_type, RECIPIENT_TEST_CONTACT)
            self.assertEqual(alert.status, "SENT")
            self.assertFalse(alert.is_demo)


if __name__ == "__main__":
    unittest.main()
