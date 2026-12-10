"""FIREGUARD AI - Alert Engine Module"""

from ml.alerts.schemas import Alert, RECIPIENT_AUTHORITIES, RECIPIENT_FIREFIGHTERS, RECIPIENT_RESIDENTS
from ml.alerts.channels import BaseAlertChannel, InMemoryLogChannel, ConsoleDemoChannel
from ml.alerts.service import AlertService

__all__ = [
    "Alert",
    "RECIPIENT_AUTHORITIES",
    "RECIPIENT_FIREFIGHTERS",
    "RECIPIENT_RESIDENTS",
    "BaseAlertChannel",
    "InMemoryLogChannel",
    "ConsoleDemoChannel",
    "AlertService"
]
