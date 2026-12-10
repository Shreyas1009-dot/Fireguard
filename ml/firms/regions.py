"""FIREGUARD AI - Supported Geographic Regions & Bounding Box Utilities

Defines standard geographic regions for NASA FIRMS satellite active-fire data:
- GLOBAL: Worldwide coverage (-180, -90, 180, 90)
- UNITED STATES: Contiguous US (CONUS)
- OREGON — DESCHUTES NATIONAL FOREST: High-risk regional forest zone
- CUSTOM: User-defined bounding box (west, south, east, north)
"""

from typing import Dict, List, Optional, Tuple


REGIONS: Dict[str, dict] = {
    "GLOBAL": {
        "id": "GLOBAL",
        "name": "GLOBAL",
        "label": "Global (Worldwide)",
        "bbox": "-180.0,-90.0,180.0,90.0",
        "center": [20.0, 0.0],
        "zoom": 2,
        "is_default": True,
        "description": "Worldwide active-fire thermal observations from NASA satellite sensors.",
    },
    "UNITED_STATES": {
        "id": "UNITED_STATES",
        "name": "UNITED STATES",
        "label": "United States (CONUS)",
        "bbox": "-125.0,24.0,-66.5,49.5",
        "center": [39.8283, -98.5795],
        "zoom": 4,
        "is_default": False,
        "description": "Contiguous United States active-fire coverage.",
    },
    "OREGON_DESCHUTES": {
        "id": "OREGON_DESCHUTES",
        "name": "OREGON — DESCHUTES NATIONAL FOREST",
        "label": "Oregon — Deschutes National Forest",
        "bbox": "-122.0,43.5,-121.0,44.6",
        "center": [44.05, -121.4],
        "zoom": 9,
        "is_default": False,
        "description": "Deschutes National Forest and Central Oregon Cascade range.",
    },
    "CUSTOM": {
        "id": "CUSTOM",
        "name": "CUSTOM BOUNDING BOX",
        "label": "Custom Bounding Box",
        "bbox": None,
        "center": None,
        "zoom": None,
        "is_default": False,
        "description": "User-specified bounding box coordinates (west, south, east, north).",
    },
}

DEFAULT_REGION_ID = "GLOBAL"


def get_region(region_id: str) -> Optional[dict]:
    """Retrieve region configuration by ID."""
    return REGIONS.get(region_id.upper())


def list_regions() -> List[dict]:
    """List all supported regions."""
    return list(REGIONS.values())


def parse_bbox(bbox_str: str) -> Optional[Tuple[float, float, float, float]]:
    """Parse a 'west,south,east,north' string into floats.
    
    Returns (west, south, east, north) or None if invalid.
    """
    if not bbox_str or not isinstance(bbox_str, str):
        return None
    try:
        parts = [float(p.strip()) for p in bbox_str.split(",")]
        if len(parts) != 4:
            return None
        west, south, east, north = parts
        if not (-180.0 <= west <= 180.0 and -180.0 <= east <= 180.0):
            return None
        if not (-90.0 <= south <= 90.0 and -90.0 <= north <= 90.0):
            return None
        if south > north:
            return None
        return (west, south, east, north)
    except (ValueError, TypeError):
        return None


def validate_bbox(bbox_str: str) -> bool:
    """Check if bounding box string is valid."""
    return parse_bbox(bbox_str) is not None


def resolve_bbox_for_region(
    region_id: Optional[str] = None,
    custom_bbox: Optional[str] = None
) -> Tuple[str, str]:
    """Resolve active bounding box string and canonical region ID.
    
    Returns (canonical_region_id, bbox_string).
    """
    if custom_bbox and validate_bbox(custom_bbox):
        return ("CUSTOM", custom_bbox.strip())

    reg_key = (region_id or DEFAULT_REGION_ID).upper()
    region_cfg = REGIONS.get(reg_key, REGIONS[DEFAULT_REGION_ID])

    if reg_key == "CUSTOM" and custom_bbox and validate_bbox(custom_bbox):
        return ("CUSTOM", custom_bbox.strip())

    if region_cfg["bbox"] is not None:
        return (region_cfg["id"], region_cfg["bbox"])

    # Fallback to GLOBAL
    default_cfg = REGIONS[DEFAULT_REGION_ID]
    return (default_cfg["id"], default_cfg["bbox"])

