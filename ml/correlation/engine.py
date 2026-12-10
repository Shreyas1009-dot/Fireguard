"""FIREGUARD AI - Source Correlation Engine

Deterministic, inspectable rules for cross-source evidence correlation.
Matches satellite observations, visual detections, and temporal persistence
to produce corroborated incidents.

Thresholds are documented and configurable, not opaque.
"""

import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple


@dataclass
class CorrelationResult:
    """Result of cross-source correlation analysis."""
    is_corroborated: bool = False
    sources_matched: List[str] = field(default_factory=list)
    satellite_match: bool = False
    visual_match: bool = False
    temporal_match: bool = False
    spatial_distance_km: Optional[float] = None
    temporal_gap_seconds: Optional[float] = None
    explanation: str = ""

    def to_dict(self) -> dict:
        return {
            "is_corroborated": self.is_corroborated,
            "sources_matched": self.sources_matched,
            "satellite_match": self.satellite_match,
            "visual_match": self.visual_match,
            "temporal_match": self.temporal_match,
            "spatial_distance_km": round(self.spatial_distance_km, 2) if self.spatial_distance_km else None,
            "temporal_gap_seconds": round(self.temporal_gap_seconds, 1) if self.temporal_gap_seconds else None,
            "explanation": self.explanation,
        }


class CorrelationEngine:
    """Deterministic cross-source correlation with inspectable rules.
    
    Correlation Thresholds:
    - Spatial: Two observations within spatial_threshold_km are considered co-located.
      Default: 5.0 km
    - Temporal: Two observations within temporal_threshold_seconds are considered concurrent.
      Default: 1800 seconds (30 minutes)
    - Corroboration requires at least 2 matching sources.
    """

    def __init__(
        self,
        spatial_threshold_km: float = 5.0,
        temporal_threshold_seconds: float = 1800.0
    ):
        self.spatial_threshold_km = spatial_threshold_km
        self.temporal_threshold_seconds = temporal_threshold_seconds

    def correlate(
        self,
        satellite_lat: Optional[float] = None,
        satellite_lon: Optional[float] = None,
        satellite_time: Optional[str] = None,
        visual_lat: Optional[float] = None,
        visual_lon: Optional[float] = None,
        visual_time: Optional[str] = None,
        temporal_confirmed: bool = False,
    ) -> CorrelationResult:
        """Evaluate cross-source correlation.
        
        Returns CorrelationResult with detailed explanation.
        Does NOT claim mathematical certainty.
        """
        result = CorrelationResult()
        sources = []
        explanations = []

        # Check satellite evidence
        has_satellite = satellite_lat is not None and satellite_lon is not None
        if has_satellite:
            result.satellite_match = True
            sources.append("SATELLITE")
            explanations.append("Satellite thermal anomaly detected")

        # Check visual evidence
        has_visual = visual_lat is not None and visual_lon is not None
        if has_visual:
            result.visual_match = True
            sources.append("CAMERA")
            explanations.append("Visual detection confirmed")

        # Check temporal persistence
        if temporal_confirmed:
            result.temporal_match = True
            sources.append("TEMPORAL")
            explanations.append("Temporal persistence verified (3+ consecutive frames)")

        # Spatial correlation
        if has_satellite and has_visual:
            dist = self._haversine(satellite_lat, satellite_lon, visual_lat, visual_lon)
            result.spatial_distance_km = dist
            if dist <= self.spatial_threshold_km:
                explanations.append(
                    f"Spatial match: satellite and visual {dist:.1f}km apart "
                    f"(threshold: {self.spatial_threshold_km}km)"
                )
            else:
                explanations.append(
                    f"Spatial mismatch: satellite and visual {dist:.1f}km apart "
                    f"(exceeds {self.spatial_threshold_km}km threshold)"
                )

        # Temporal correlation
        if satellite_time and visual_time:
            gap = self._time_gap_seconds(satellite_time, visual_time)
            if gap is not None:
                result.temporal_gap_seconds = gap
                if gap <= self.temporal_threshold_seconds:
                    explanations.append(
                        f"Temporal match: {gap:.0f}s gap "
                        f"(threshold: {self.temporal_threshold_seconds:.0f}s)"
                    )
                else:
                    explanations.append(
                        f"Temporal mismatch: {gap:.0f}s gap "
                        f"(exceeds {self.temporal_threshold_seconds:.0f}s threshold)"
                    )

        result.sources_matched = sources
        
        # Corroboration requires 2+ distinct sources
        result.is_corroborated = len(sources) >= 2
        if result.is_corroborated:
            explanations.append(f"CORROBORATED: {len(sources)} sources confirm detection")
        else:
            explanations.append(f"NOT CORROBORATED: Only {len(sources)} source(s)")

        result.explanation = "; ".join(explanations)
        return result

    def find_nearby_observation(
        self,
        target_lat: float,
        target_lon: float,
        observations: list,
        time_str: Optional[str] = None,
    ) -> Optional[dict]:
        """Find the closest observation within spatial and temporal thresholds.
        
        Args:
            target_lat, target_lon: Target coordinates
            observations: List of observation dicts with latitude, longitude, observed_at
            time_str: Optional reference time for temporal matching
            
        Returns:
            Matching observation dict or None
        """
        best = None
        best_dist = float('inf')

        for obs in observations:
            obs_lat = obs.get("latitude")
            obs_lon = obs.get("longitude")
            if obs_lat is None or obs_lon is None:
                continue

            dist = self._haversine(target_lat, target_lon, obs_lat, obs_lon)
            if dist > self.spatial_threshold_km:
                continue

            if time_str and obs.get("observed_at"):
                gap = self._time_gap_seconds(time_str, obs["observed_at"])
                if gap is not None and gap > self.temporal_threshold_seconds:
                    continue

            if dist < best_dist:
                best_dist = dist
                best = obs

        return best

    @staticmethod
    def _haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """Haversine distance in kilometers."""
        r = 6371.0
        phi1, phi2 = math.radians(lat1), math.radians(lat2)
        dphi = math.radians(lat2 - lat1)
        dlambda = math.radians(lon2 - lon1)
        a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
        return round(r * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a)), 3)

    @staticmethod
    def _time_gap_seconds(time1: str, time2: str) -> Optional[float]:
        """Calculate absolute time gap in seconds between two ISO timestamps."""
        import time as time_mod
        try:
            t1 = time_mod.mktime(time_mod.strptime(time1[:19], "%Y-%m-%dT%H:%M:%S"))
            t2 = time_mod.mktime(time_mod.strptime(time2[:19], "%Y-%m-%dT%H:%M:%S"))
            return abs(t1 - t2)
        except (ValueError, TypeError):
            return None
