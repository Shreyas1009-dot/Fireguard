"""FIREGUARD AI - System Health Service

Aggregates health status from all FIREGUARD subsystems.
Each component reports its own status independently.
'SYSTEM ONLINE' does NOT imply all external services are functioning.
"""

import os
import time
from typing import Any, Dict, Optional


class SystemHealthService:
    """Aggregates per-component health status."""

    def __init__(self):
        self._component_status: Dict[str, Dict[str, Any]] = {}

    def update_component(self, component: str, status: str, details: Optional[Dict] = None):
        """Update a component's health status."""
        self._component_status[component] = {
            "status": status,
            "last_checked": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "details": details or {},
        }

    def get_health(
        self,
        firms_client=None,
        source_registry=None,
        alert_service=None,
    ) -> Dict[str, Any]:
        """Compile complete system health report."""
        health = {
            "fireguard_app": {
                "status": "OPERATIONAL",
                "version": "6.0.0",
            },
            "nasa_firms": self._get_firms_health(firms_client),
            "yolo_model": self._get_model_health(),
            "camera_sources": self._get_camera_health(source_registry),
            "notification_provider": self._get_notification_health(alert_service),
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }

        # Merge any manually updated component statuses
        for comp, status in self._component_status.items():
            if comp not in health:
                health[comp] = status

        return health

    def _get_firms_health(self, client) -> dict:
        if client is None:
            return {"status": "NOT_INITIALIZED"}
        if hasattr(client, 'get_health_info'):
            return client.get_health_info()
        if hasattr(client, 'is_configured'):
            return {
                "status": "CONNECTED" if client.is_configured else "NOT_CONFIGURED",
                "is_configured": client.is_configured,
            }
        return {"status": "UNKNOWN"}

    def _get_model_health(self) -> dict:
        model_path = "ml/models/yolo26n_dfire_best.pt"
        exists = os.path.exists(model_path)
        return {
            "status": "READY" if exists else "NOT_AVAILABLE",
            "model": "YOLO26n",
            "checkpoint": model_path,
            "checkpoint_exists": exists,
            "classes": ["fire", "smoke"],
            "input_resolution": "640x640",
        }

    def _get_camera_health(self, registry) -> dict:
        if registry is None:
            return {"status": "NOT_INITIALIZED", "sources_total": 0, "sources_online": 0}
        try:
            all_sources = registry.list_all()
            online = sum(1 for s in all_sources if s.status == "ONLINE")
            return {
                "status": "ONLINE" if online > 0 else ("OFFLINE" if all_sources else "NO_SOURCES"),
                "sources_total": len(all_sources),
                "sources_online": online,
            }
        except Exception:
            return {"status": "ERROR", "sources_total": 0, "sources_online": 0}

    def _get_notification_health(self, service) -> dict:
        if service is None:
            return {"status": "NOT_INITIALIZED"}
        if hasattr(service, 'get_provider_status'):
            return service.get_provider_status()
        return {"status": "UNKNOWN"}
