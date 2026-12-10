"""FIREGUARD AI - Visual Source Module

Camera/video source registry and ingestion architecture.
"""

from ml.sources.schemas import VisualSource, SOURCE_STATUS_ONLINE, SOURCE_STATUS_OFFLINE, SOURCE_STATUS_STALE, SOURCE_STATUS_UNKNOWN
from ml.sources.registry import SourceRegistry

__all__ = [
    "VisualSource", "SOURCE_STATUS_ONLINE", "SOURCE_STATUS_OFFLINE",
    "SOURCE_STATUS_STALE", "SOURCE_STATUS_UNKNOWN", "SourceRegistry"
]
