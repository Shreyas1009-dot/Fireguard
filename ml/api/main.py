"""FIREGUARD AI - FastAPI Backend Application (Phase 6)

Integrates InferencePipeline, IncidentManager, AlertService, GeoLocation,
EvidenceService, FIRMS active-fire data, Visual Source Registry, Correlation Engine,
System Health, and Real YOLO26n Detection into a clean REST API interface.

IMPORTANT:
- FIRMS_MAP_KEY is read from environment only, never exposed
- No secrets in API responses, logs, or frontend bundle
- Real/demo data clearly separated
"""

import io
import os
import logging
from typing import Any, Dict, List, Optional, Tuple
from PIL import Image
import numpy as np

from fastapi import FastAPI, HTTPException, Query, Request, status, File, UploadFile, Form
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from ml.inference.pipeline import InferencePipeline
from ml.incidents.repository import IncidentRepository
from ml.incidents.manager import IncidentManager
from ml.incidents.schemas import Incident
from ml.alerts.service import AlertService
from ml.alerts.channels import InMemoryLogChannel, TwilioProvider
from ml.evidence.service import EvidenceService
from ml.evidence.repository import EvidenceRepository
from ml.geospatial.schemas import GeoLocation
from ml.geospatial.zones import ZoneManager
from ml.firms.client import FIRMSClient
from ml.firms.repository import ObservationRepository
from ml.firms.service import FIRMSService
from ml.firms.regions import list_regions, get_region, resolve_bbox_for_region, validate_bbox, DEFAULT_REGION_ID
from ml.sources.registry import SourceRegistry
from ml.sources.schemas import VisualSource
from ml.correlation.engine import CorrelationEngine
from ml.health.service import SystemHealthService

logger = logging.getLogger(__name__)


# Load environment variables from .env file if python-dotenv is available
try:
    from dotenv import load_dotenv, find_dotenv
    load_dotenv(find_dotenv(), override=True)
except ImportError:
    pass


# Request/Response Pydantic Models for FastAPI
class AnalyzeRequest(BaseModel):
    image_ref: Optional[str] = "frame_input"
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    location_name: Optional[str] = None
    use_mock: Optional[bool] = None
    conf_threshold: float = 0.25


class StatusUpdateRequest(BaseModel):
    new_status: str = Field(..., description="Target status ('VERIFIED', 'ACKNOWLEDGED', 'RESPONDING', 'RESOLVED')")
    notes: Optional[str] = None


class IncidentFromObservationRequest(BaseModel):
    observation_id: str
    location_name: Optional[str] = None


class SourceUpdateRequest(BaseModel):
    enabled: Optional[bool] = None


async def _extract_image_input(request: Request) -> Tuple[np.ndarray, str, float, Optional[float], Optional[float], Optional[str]]:
    """Extract image numpy array (RGB uint8), image_ref, conf_threshold, lat, lng, location from request.
    
    Supports both JSON request body and multipart/form-data image uploads.
    """
    content_type = request.headers.get("content-type", "")
    
    file_bytes: Optional[bytes] = None
    image_ref: Optional[str] = None
    conf_threshold: float = 0.25
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    location_name: Optional[str] = None
    
    if "multipart/form-data" in content_type:
        form = await request.form()
        file_obj = form.get("file")
        if file_obj and hasattr(file_obj, "read"):
            file_bytes = await file_obj.read()
            # Bounded upload size: 20MB
            if len(file_bytes) > 20 * 1024 * 1024:
                raise HTTPException(status_code=413, detail="File too large. Maximum 20MB.")
            if hasattr(file_obj, "filename") and file_obj.filename:
                image_ref = file_obj.filename
        
        if not image_ref and form.get("image_ref"):
            image_ref = str(form.get("image_ref"))
        
        if form.get("conf_threshold"):
            try:
                conf_threshold = float(form.get("conf_threshold"))
            except (ValueError, TypeError):
                pass
        
        if form.get("latitude"):
            try:
                latitude = float(form.get("latitude"))
            except (ValueError, TypeError):
                pass

        if form.get("longitude"):
            try:
                longitude = float(form.get("longitude"))
            except (ValueError, TypeError):
                pass

        if form.get("location_name"):
            location_name = str(form.get("location_name"))

    elif "application/json" in content_type:
        try:
            body = await request.json()
            image_ref = body.get("image_ref", "frame_input")
            conf_threshold = float(body.get("conf_threshold", 0.25))
            latitude = body.get("latitude")
            longitude = body.get("longitude")
            location_name = body.get("location_name")
            
            # Check base64 encoding
            if image_ref and isinstance(image_ref, str) and image_ref.startswith("data:image"):
                import base64
                header, encoded = image_ref.split(",", 1)
                file_bytes = base64.b64decode(encoded)
        except Exception:
            pass

    # Process image into numpy array
    img_array = None
    if file_bytes:
        try:
            pil_img = Image.open(io.BytesIO(file_bytes)).convert("RGB")
            img_array = np.array(pil_img)
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Invalid image file format: {str(e)}")
    elif image_ref and isinstance(image_ref, str):
        # Search candidate paths on disk
        candidates = [
            image_ref,
            os.path.join("frontend", "public", "sample_images", os.path.basename(image_ref)),
            os.path.join("frontend", "public", image_ref.lstrip("/")),
            os.path.join("data", "d_fire", "prepared", "val", "images", os.path.basename(image_ref)),
            os.path.join("data", "d_fire", "prepared", "test", "images", os.path.basename(image_ref)),
        ]
        for c in candidates:
            if os.path.exists(c) and os.path.isfile(c):
                try:
                    pil_img = Image.open(c).convert("RGB")
                    img_array = np.array(pil_img)
                    break
                except Exception:
                    pass

    if img_array is None:
        img_array = np.zeros((640, 640, 3), dtype=np.uint8)
        if not image_ref:
            image_ref = "frame_input"

    return img_array, str(image_ref), conf_threshold, latitude, longitude, location_name


def create_app(
    pipeline: Optional[InferencePipeline] = None,
    incident_manager: Optional[IncidentManager] = None,
    alert_service: Optional[AlertService] = None,
    evidence_service: Optional[EvidenceService] = None,
    firms_service: Optional[FIRMSService] = None,
    source_registry: Optional[SourceRegistry] = None,
    use_mock: Optional[bool] = None
) -> FastAPI:
    """Application factory for FastAPI Backend."""
    app = FastAPI(
        title="FIREGUARD AI Emergency Intelligence API",
        version="6.0.0",
        description="REST API for Wildfire Detection, Real Active-Fire Data, "
                    "Incident Lifecycle Management, and Real YOLO26n Intelligence."
    )

    # CORS Middleware — restrict to configured origins
    allowed_origins = os.environ.get("CORS_ORIGINS", "http://localhost:5173,http://localhost:3000").split(",")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=allowed_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    ckpt_exists = os.path.exists("ml/models/yolo26n_dfire_best.pt")
    actual_use_mock = use_mock if use_mock is not None else (not ckpt_exists)

    # Initialize shared services
    if pipeline is not None:
        app_pipeline = pipeline
    else:
        app_pipeline = InferencePipeline(use_mock=actual_use_mock)

    # Persistent repositories
    db_incident_repo = IncidentRepository(db_path=":memory:" if use_mock else "data/incidents.db")
    db_evidence_repo = EvidenceRepository(db_path=":memory:" if use_mock else "data/evidence.db")
    db_obs_repo = ObservationRepository(db_path=":memory:" if use_mock else "data/observations.db")

    app_incidents = incident_manager or IncidentManager(repository=db_incident_repo)
    app_alerts = alert_service or AlertService(
        channel=InMemoryLogChannel(),
        real_provider=TwilioProvider(),
    )
    app_evidence = evidence_service or EvidenceService(repository=db_evidence_repo)
    
    # FIRMS service
    firms_client = FIRMSClient()
    app_firms = firms_service or FIRMSService(client=firms_client, repository=db_obs_repo)
    
    # Source registry
    app_sources = source_registry or SourceRegistry(
        db_path=":memory:" if use_mock else "data/sources.db"
    )
    
    # Correlation engine
    app_correlation = CorrelationEngine()
    
    # Health service
    app_health = SystemHealthService()
    
    zone_manager = ZoneManager()

    # Initial FIRMS satellite refresh on startup if configured, not mocked, and not in test environment
    is_testing = os.environ.get("TESTING") == "1" or use_mock is True
    if app_firms.is_configured and not actual_use_mock and not is_testing:
        import threading
        threading.Thread(target=lambda: app_firms.refresh(force=True), daemon=True).start()

    # ===================== HEALTH ENDPOINTS =====================

    @app.get("/api/health")
    def health_check():
        """Health check endpoint."""
        ckpt_exists = os.path.exists("ml/models/yolo26n_dfire_best.pt")
        return {
            "status": "HEALTHY",
            "service": "FIREGUARD_AI_API",
            "version": "6.0.0",
            "mock_mode": app_pipeline.use_mock,
            "model_name": "YOLO26n",
            "checkpoint_exists": ckpt_exists,
            "checkpoint_path": "ml/models/yolo26n_dfire_best.pt",
            "classes": ["fire", "smoke"],
            "input_resolution": "640x640",
            "firms_configured": app_firms.is_configured,
        }

    @app.get("/api/health/detailed")
    def detailed_health():
        """Component-level health status."""
        return app_health.get_health(
            firms_client=firms_client,
            source_registry=app_sources,
            alert_service=app_alerts,
        )

    @app.get("/api/system/config")
    def system_config():
        """Public system configuration (no secrets)."""
        return {
            "version": "6.0.0",
            "firms_enabled": app_firms.is_configured,
            "twilio_enabled": isinstance(app_alerts.real_provider, TwilioProvider) and app_alerts.real_provider.is_configured,
            "model_available": os.path.exists("ml/models/yolo26n_dfire_best.pt"),
            "mock_mode": app_pipeline.use_mock,
            "sources_registered": app_sources.count(),
        }

    # ===================== DETECTION ENDPOINTS =====================

    @app.post("/api/detect")
    async def detect_objects(request: Request):
        """Run object detection on input frame (supports JSON & multipart image upload)."""
        img_array, image_ref, conf_threshold, _, _, _ = await _extract_image_input(request)
        result = app_pipeline.detector.predict(img_array, conf=conf_threshold)
        
        det_list = [d.to_dict() for d in result.detections]
        h = result.image_height or img_array.shape[0]
        w = result.image_width or img_array.shape[1]

        return {
            "detections": det_list,
            "image_width": w,
            "image_height": h,
            "image_dimensions": {"width": w, "height": h},
            "inference_time_ms": round(result.inference_time_ms, 2),
            "has_fire": result.has_fire,
            "has_smoke": result.has_smoke,
            "max_fire_confidence": round(result.max_fire_confidence, 4),
            "max_smoke_confidence": round(result.max_smoke_confidence, 4),
            "mock_mode": app_pipeline.use_mock,
            "image_ref": image_ref
        }

    @app.post("/api/analyze")
    async def analyze_frame(request: Request):
        """End-to-end processing pipeline: Detection -> Temporal -> Risk -> Incident -> Evidence -> Alert."""
        img_array, image_ref, conf_threshold, latitude, longitude, location_name = await _extract_image_input(request)

        # 1. Coordinate Validation & Geospatial Zone Assignment
        geo_loc = None
        if latitude is not None or longitude is not None:
            try:
                geo_loc = GeoLocation(
                    latitude=latitude,
                    longitude=longitude,
                    zone_name=location_name
                )
                geo_loc = zone_manager.assign_zone(geo_loc)
            except ValueError as ve:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(ve))

        location_str = location_name
        if geo_loc and geo_loc.zone_name:
            location_str = geo_loc.zone_name

        # 2. Run InferencePipeline
        output = app_pipeline.process_frame(img_array, location=location_str)

        # 3. Create Incident if Fire Detected
        incident_data = None
        alerts_data = []
        evidence_data = None

        if output.fire_event.fire_detected:
            evidence = app_evidence.create_evidence(
                incident_id="pending",
                detection_result=output.detection_result,
                fire_event=output.fire_event,
                image_ref=image_ref,
                source_type="CAMERA",
                latitude=latitude,
                longitude=longitude,
            )
            evidence.is_demo = False  # Real detection, not demo data
            evidence_data = evidence.to_dict()

            incident = app_incidents.create_from_fire_event(
                fire_event=output.fire_event,
                evidence_id=evidence.evidence_id
            )
            incident_data = incident.to_dict()
            evidence.incident_id = incident.incident_id

            alerts = app_alerts.process_incident_alert(incident)
            alerts_data = [a.to_dict() for a in alerts]

        h = output.detection_result.image_height or img_array.shape[0]
        w = output.detection_result.image_width or img_array.shape[1]

        det_result_dict = {
            "detections": [d.to_dict() for d in output.detection_result.detections],
            "image_width": w,
            "image_height": h,
            "image_dimensions": {"width": w, "height": h},
            "inference_time_ms": round(output.detection_result.inference_time_ms, 2),
            "max_fire_confidence": round(output.detection_result.max_fire_confidence, 4),
            "max_smoke_confidence": round(output.detection_result.max_smoke_confidence, 4),
            "has_fire": output.detection_result.has_fire,
            "has_smoke": output.detection_result.has_smoke,
        }

        return {
            "fire_detected": output.fire_event.fire_detected,
            "status": output.fire_event.status,
            "risk_score": round(output.fire_event.risk_score, 1),
            "severity": output.fire_event.severity,
            "location": location_str,
            "geospatial": geo_loc.to_dict() if geo_loc else None,
            "incident": incident_data,
            "evidence": evidence_data,
            "alerts": alerts_data,
            "detection_result": det_result_dict,
            "detections": det_result_dict["detections"],
            "temporal": {
                "consecutive_frames": output.temporal_state.consecutive_fire_frames,
                "required_frames": app_pipeline.temporal_verifier.required_consecutive,
                "is_confirmed": output.temporal_state.is_confirmed,
            },
            "fire_confidence": round(output.fire_event.fire_confidence, 4),
            "smoke_confidence": round(output.fire_event.smoke_confidence, 4),
            "mock_mode": app_pipeline.use_mock,
            "image_ref": image_ref,
            "model_info": {
                "model_name": "YOLO26n",
                "classes": ["fire", "smoke"],
                "input_resolution": "640x640",
                "checkpoint": "ml/models/yolo26n_dfire_best.pt",
                "is_real_model": not app_pipeline.use_mock
            }
        }

    # ===================== REGION & OBSERVATION ENDPOINTS =====================

    @app.get("/api/regions")
    def get_supported_regions():
        """List supported geographic regions and bounding boxes for active-fire monitoring."""
        return {
            "regions": list_regions(),
            "default_region": DEFAULT_REGION_ID,
        }

    @app.get("/api/observations")
    def list_observations(
        limit: int = Query(500, ge=1, le=5000),
        hours: Optional[int] = Query(None, ge=1, le=168),
        bbox: Optional[str] = Query(None, description="Bounding box as west,south,east,north"),
        region: Optional[str] = Query(None, description="Region key: GLOBAL, UNITED_STATES, OREGON_DESCHUTES, CUSTOM"),
    ):
        """List satellite observations for selected region or bounding box."""
        reg_id, active_bbox = resolve_bbox_for_region(region_id=region, custom_bbox=bbox)
        observations = app_firms.get_observations(limit=limit, hours=hours, bbox=active_bbox)
        reg_info = get_region(reg_id)
        return {
            "observations": [o.to_dict() for o in observations],
            "total": len(observations),
            "region": reg_id,
            "region_name": reg_info["name"] if reg_info else reg_id,
            "bbox": active_bbox,
            "provider_status": app_firms.client.health_status,
            "is_configured": app_firms.is_configured,
            "last_successful_update": app_firms.client.last_successful_update,
        }

    @app.get("/api/observations/{observation_id}")
    def get_observation(observation_id: str):
        """Get single observation detail."""
        obs = app_firms.get_observation(observation_id)
        if not obs:
            raise HTTPException(status_code=404, detail=f"Observation '{observation_id}' not found")
        return obs.to_dict()

    @app.post("/api/observations/refresh")
    def refresh_observations(
        force: bool = Query(False),
        bbox: Optional[str] = Query(None),
        region: Optional[str] = Query(None),
    ):
        """Trigger FIRMS data refresh for selected region or bounding box."""
        reg_id, active_bbox = resolve_bbox_for_region(region_id=region, custom_bbox=bbox)
        new_count, error = app_firms.refresh(force=force, bbox=active_bbox)
        reg_info = get_region(reg_id)
        return {
            "new_observations": new_count,
            "error": error,
            "region": reg_id,
            "region_name": reg_info["name"] if reg_info else reg_id,
            "bbox": active_bbox,
            "total_observations": app_firms.get_observation_count(bbox=active_bbox),
            "provider_status": app_firms.client.health_status,
            "last_successful_update": app_firms.client.last_successful_update,
        }

    # ===================== INCIDENT ENDPOINTS =====================

    @app.get("/api/incidents")
    def list_incidents(
        status: Optional[str] = Query(None, description="Filter by status"),
        min_risk_score: Optional[float] = Query(None, description="Filter by minimum risk score")
    ):
        """List active incidents."""
        incidents = app_incidents.list_incidents(status=status, min_risk_score=min_risk_score)
        return [inc.to_dict() for inc in incidents]

    @app.get("/api/incidents/{incident_id}")
    def get_incident(incident_id: str):
        """Retrieve single incident details."""
        incident = app_incidents.get_incident(incident_id)
        if not incident:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Incident '{incident_id}' not found."
            )
        return incident.to_dict()

    @app.patch("/api/incidents/{incident_id}/status")
    def update_incident_status(incident_id: str, req: StatusUpdateRequest):
        """Update incident lifecycle status."""
        try:
            updated = app_incidents.update_status(
                incident_id=incident_id,
                new_status=req.new_status,
                notes=req.notes
            )
            return updated.to_dict()
        except KeyError as ke:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(ke))
        except ValueError as ve:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(ve))

    @app.post("/api/incidents/from-observation")
    def create_incident_from_observation(req: IncidentFromObservationRequest):
        """Create FIREGUARD incident from a satellite observation."""
        obs = app_firms.get_observation(req.observation_id)
        if not obs:
            raise HTTPException(status_code=404, detail=f"Observation '{req.observation_id}' not found")

        incident = app_incidents.create_from_observation(
            observation_id=obs.observation_id,
            source_provider=obs.source_provider,
            latitude=obs.latitude,
            longitude=obs.longitude,
            observed_at=obs.observed_at,
            confidence=obs.confidence_numeric,
            frp=obs.frp,
            location_name=req.location_name,
        )
        if incident is None:
            raise HTTPException(
                status_code=409,
                detail=f"Incident already exists for observation '{req.observation_id}'"
            )
        return incident.to_dict()

    # ===================== ALERT ENDPOINTS =====================

    @app.get("/api/alerts")
    def list_alerts():
        """List dispatched alert records."""
        alerts = app_alerts.get_sent_alerts()
        return [a.to_dict() for a in alerts]

    @app.get("/api/alerts/{alert_id}")
    def get_alert(alert_id: str):
        """Retrieve alert details by ID."""
        alerts = app_alerts.get_sent_alerts()
        for a in alerts:
            if a.alert_id == alert_id:
                return a.to_dict()
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Alert '{alert_id}' not found."
        )

    @app.get("/api/alerts/provider/status")
    def alert_provider_status():
        """Get notification provider status."""
        return app_alerts.get_provider_status()

    @app.post("/api/alerts/test-whatsapp")
    def trigger_whatsapp_test():
        """Trigger controlled WhatsApp connectivity test message to configured test recipient."""
        alert = app_alerts.send_whatsapp_test_message()
        return alert.to_dict()

    @app.post("/api/alerts/send-incident-whatsapp")
    def trigger_whatsapp_incident_alert(incident_id: Optional[str] = Query(None)):
        """Send controlled WhatsApp notification for a real or test incident."""
        incident = None
        if incident_id:
            incident = app_incidents.get_incident(incident_id)

        if not incident:
            import uuid
            import time
            from ml.incidents.schemas import Incident
            incident = Incident(
                incident_id=f"inc_test_wa_{uuid.uuid4().hex[:6]}",
                created_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                updated_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                status="DETECTED",
                severity="HIGH",
                risk_score=78.5,
                fire_confidence=0.88,
                smoke_confidence=0.2,
                detection_count=2,
                location="Controlled Test Sector",
                source="TWILIO_WHATSAPP_TEST",
                source_type="SYSTEM",
                notes="TEST INCIDENT — Controlled WhatsApp Integration Test"
            )

        alert = app_alerts.send_whatsapp_incident_alert(incident)
        return alert.to_dict()

    # ===================== EVIDENCE ENDPOINTS =====================

    @app.get("/api/evidence")
    def list_evidence():
        """List all evidence records."""
        records = app_evidence.get_all_evidence()
        return [r.to_dict() for r in records]

    @app.get("/api/evidence/{evidence_id}")
    def get_evidence_record(evidence_id: str):
        """Retrieve a specific evidence record by ID."""
        record = app_evidence.get_evidence(evidence_id)
        if not record:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Evidence record '{evidence_id}' not found."
            )
        return record.to_dict()

    # ===================== SOURCE REGISTRY ENDPOINTS =====================

    @app.get("/api/sources")
    def list_sources(enabled_only: bool = Query(False)):
        """List registered visual sources."""
        sources = app_sources.list_all(enabled_only=enabled_only)
        return [s.to_dict() for s in sources]

    @app.get("/api/sources/{source_id}")
    def get_source(source_id: str):
        """Get source details."""
        source = app_sources.get_by_id(source_id)
        if not source:
            raise HTTPException(status_code=404, detail=f"Source '{source_id}' not found")
        return source.to_dict()

    @app.patch("/api/sources/{source_id}")
    def update_source(source_id: str, req: SourceUpdateRequest):
        """Update source (enable/disable)."""
        if req.enabled is not None:
            result = app_sources.set_enabled(source_id, req.enabled)
            if not result:
                raise HTTPException(status_code=404, detail=f"Source '{source_id}' not found")
            return result.to_dict()
        raise HTTPException(status_code=400, detail="No update fields provided")

    return app


# Default app instance
app = create_app()
