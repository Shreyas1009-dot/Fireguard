"""FIREGUARD AI - NASA FIRMS Active Fire Data Module

Provides integration with NASA FIRMS (Fire Information for Resource Management System)
for real-time satellite active fire observations.
"""

from ml.firms.schemas import SatelliteObservation, SOURCE_TYPE_SATELLITE, SOURCE_TYPE_CAMERA, SOURCE_TYPE_UPLOAD, SOURCE_TYPE_SYSTEM, SOURCE_TYPE_DEMO
from ml.firms.client import FIRMSClient
from ml.firms.repository import ObservationRepository
from ml.firms.service import FIRMSService

__all__ = [
    "SatelliteObservation",
    "SOURCE_TYPE_SATELLITE", "SOURCE_TYPE_CAMERA", "SOURCE_TYPE_UPLOAD",
    "SOURCE_TYPE_SYSTEM", "SOURCE_TYPE_DEMO",
    "FIRMSClient", "ObservationRepository", "FIRMSService"
]
