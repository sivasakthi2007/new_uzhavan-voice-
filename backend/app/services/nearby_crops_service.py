"""Privacy-preserving Nearby Crops service reusing existing Farm and Crop records."""
from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import inspect as sa_inspect, text
from sqlalchemy.orm import Session


REQUIRED_CONSENT_COLUMNS = {
    "share_cultivation_nearby",
    "share_area_nearby",
    "nearby_locality_label",
}


def has_nearby_consent_schema(db: Session) -> bool:
    """Return True only when the farmers table contains explicit opt-in consent columns."""
    if db.bind is None:
        return False
    cols = {c["name"] for c in sa_inspect(db.bind).get_columns("farmers")}
    return REQUIRED_CONSENT_COLUMNS.issubset(cols)


def is_valid_coordinate_pair(lat: Optional[float], lng: Optional[float]) -> bool:
    """Validate finite geographic coordinates and reject null-island (0, 0) placeholders."""
    if lat is None or lng is None:
        return False
    try:
        lat_f = float(lat)
        lng_f = float(lng)
    except (TypeError, ValueError):
        return False
    if not (math.isfinite(lat_f) and math.isfinite(lng_f)):
        return False
    if lat_f < -90.0 or lat_f > 90.0 or lng_f < -180.0 or lng_f > 180.0:
        return False
    if abs(lat_f) < 1e-6 and abs(lng_f) < 1e-6:
        return False
    return True


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Compute great-circle distance in kilometers, rounded to 1 decimal place."""
    r = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lam = math.radians(lon2 - lon1)
    a = math.sin(d_phi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(d_lam / 2.0) ** 2
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return round(r * c, 1)


def _format_public_crop_row(
    row: Dict[str, Any],
    viewer_lat: Optional[float],
    viewer_lng: Optional[float],
) -> Dict[str, Any]:
    distance_km = None
    if is_valid_coordinate_pair(viewer_lat, viewer_lng) and is_valid_coordinate_pair(
        row.get("latitude"), row.get("longitude")
    ):
        distance_km = haversine_km(
            float(viewer_lat),
            float(viewer_lng),
            float(row["latitude"]),
            float(row["longitude"]),
        )

    share_area = bool(row.get("share_area_nearby"))
    approx_area = round(float(row["area_acres"]), 1) if share_area and row.get("area_acres") is not None else None
    locality = (row.get("nearby_locality_label") or row.get("farm_village") or row.get("farmer_village") or "").strip()

    return {
        "crop_id": int(row["crop_id"]),
        "crop_name": row["crop_name"],
        "crop_name_ta": row.get("crop_name_ta"),
        "variety": row.get("variety"),
        "crop_stage": row.get("crop_stage"),
        "expected_harvest_date": row.get("expected_harvest_date"),
        "status": row["status"],
        "locality": locality,
        "district": row.get("farm_district") or row.get("farmer_district") or "",
        "distance_km": distance_km,
        "approximate_area_acres": approx_area,
        "farmer_display_name": row.get("tamil_name") or row.get("full_name") or "Farmer",
    }


def list_nearby_crops(
    db: Session,
    *,
    viewer_farmer_id: Optional[int] = None,
    viewer_lat: Optional[float] = None,
    viewer_lng: Optional[float] = None,
    village: Optional[str] = None,
    district: Optional[str] = None,
    crop_name: Optional[str] = None,
    max_distance_km: float = 50.0,
    limit: int = 12,
    offset: int = 0,
) -> Dict[str, Any]:
    """
    Retrieve active crops from explicitly opted-in farmers only.
    Fails closed (returns empty list) if consent columns are not yet present in DB.
    Never exposes exact coordinates, phone numbers, or private farmer records.
    """
    if not has_nearby_consent_schema(db):
        return {
            "items": [],
            "total": 0,
            "limit": limit,
            "offset": offset,
            "sharing_schema_ready": False,
        }

    # Resolve viewer's village/district for fallback when coordinates are unavailable
    effective_district = district.strip() if district else None
    effective_village = village.strip() if village else None
    if not effective_district and not is_valid_coordinate_pair(viewer_lat, viewer_lng) and viewer_farmer_id:
        viewer_row = db.execute(
            text("SELECT village, district FROM farmers WHERE id = :fid"),
            {"fid": viewer_farmer_id},
        ).mappings().first()
        if viewer_row:
            effective_district = viewer_row.get("district")
            if not effective_village:
                effective_village = viewer_row.get("village")

    where_clauses = [
        "f.share_cultivation_nearby = TRUE",
        "f.is_active = TRUE",
        "f.is_demo = FALSE",
        "c.is_demo = FALSE",
        "c.status = 'active'",
    ]
    params: Dict[str, Any] = {}
    if viewer_farmer_id is not None:
        where_clauses.append("f.id <> :viewer_farmer_id")
        params["viewer_farmer_id"] = viewer_farmer_id
    if effective_district and not is_valid_coordinate_pair(viewer_lat, viewer_lng):
        where_clauses.append("LOWER(COALESCE(fm.district, f.district)) = LOWER(:district)")
        params["district"] = effective_district
    if crop_name and crop_name.strip():
        where_clauses.append("LOWER(c.crop_name) = LOWER(:crop_name)")
        params["crop_name"] = crop_name.strip()

    sql = text(
        f"""
        SELECT
            c.id AS crop_id,
            c.crop_name,
            c.crop_name_ta,
            c.variety,
            c.crop_stage,
            c.expected_harvest_date,
            c.status,
            c.area_acres,
            fm.village AS farm_village,
            fm.district AS farm_district,
            fm.latitude,
            fm.longitude,
            f.full_name,
            f.tamil_name,
            f.village AS farmer_village,
            f.district AS farmer_district,
            f.share_area_nearby,
            f.nearby_locality_label
        FROM crops c
        JOIN farms fm ON fm.id = c.farm_id
        JOIN farmers f ON f.id = c.farmer_id
        WHERE {' AND '.join(where_clauses)}
        ORDER BY c.updated_at DESC, c.id DESC
        """
    )

    rows = [dict(r) for r in db.execute(sql, params).mappings().all()]
    formatted: List[Tuple[int, float, Dict[str, Any]]] = []
    has_viewer_coords = is_valid_coordinate_pair(viewer_lat, viewer_lng)

    for r in rows:
        item = _format_public_crop_row(r, viewer_lat, viewer_lng)
        if has_viewer_coords and item["distance_km"] is not None:
            if item["distance_km"] > max_distance_km:
                continue
            sort_bucket = 0
            sort_dist = item["distance_km"]
        elif effective_village and item["locality"].lower() == effective_village.lower():
            sort_bucket = 1
            sort_dist = 0.0
        else:
            sort_bucket = 2
            sort_dist = 999999.0
        formatted.append((sort_bucket, sort_dist, item))

    formatted.sort(key=lambda t: (t[0], t[1]))
    all_items = [t[2] for t in formatted]
    total = len(all_items)
    sliced = all_items[offset : offset + limit]
    return {
        "items": sliced,
        "total": total,
        "limit": limit,
        "offset": offset,
        "sharing_schema_ready": True,
    }


def get_nearby_crop_detail(
    db: Session,
    crop_id: int,
    *,
    viewer_lat: Optional[float] = None,
    viewer_lng: Optional[float] = None,
) -> Optional[Dict[str, Any]]:
    """Return a single opted-in crop's public details, or None if not opted in / missing."""
    if not has_nearby_consent_schema(db):
        return None
    sql = text(
        """
        SELECT
            c.id AS crop_id,
            c.crop_name,
            c.crop_name_ta,
            c.variety,
            c.crop_stage,
            c.expected_harvest_date,
            c.status,
            c.area_acres,
            fm.village AS farm_village,
            fm.district AS farm_district,
            fm.latitude,
            fm.longitude,
            f.full_name,
            f.tamil_name,
            f.village AS farmer_village,
            f.district AS farmer_district,
            f.share_area_nearby,
            f.nearby_locality_label
        FROM crops c
        JOIN farms fm ON fm.id = c.farm_id
        JOIN farmers f ON f.id = c.farmer_id
        WHERE c.id = :crop_id
          AND f.share_cultivation_nearby = TRUE
          AND f.is_active = TRUE
          AND f.is_demo = FALSE
          AND c.is_demo = FALSE
          AND c.status = 'active'
        """
    )
    row = db.execute(sql, {"crop_id": crop_id}).mappings().first()
    if not row:
        return None
    return _format_public_crop_row(dict(row), viewer_lat, viewer_lng)


def get_farmer_nearby_sharing(db: Session, farmer_id: int) -> Dict[str, Any]:
    """Read a farmer's own nearby cultivation sharing preferences."""
    if not has_nearby_consent_schema(db):
        return {
            "share_cultivation_nearby": False,
            "share_area_nearby": False,
            "nearby_locality_label": None,
            "sharing_schema_ready": False,
        }
    row = db.execute(
        text(
            "SELECT share_cultivation_nearby, share_area_nearby, nearby_locality_label "
            "FROM farmers WHERE id = :fid"
        ),
        {"fid": farmer_id},
    ).mappings().first()
    if not row:
        return {
            "share_cultivation_nearby": False,
            "share_area_nearby": False,
            "nearby_locality_label": None,
            "sharing_schema_ready": True,
        }
    return {
        "share_cultivation_nearby": bool(row["share_cultivation_nearby"]),
        "share_area_nearby": bool(row["share_area_nearby"]),
        "nearby_locality_label": row["nearby_locality_label"],
        "sharing_schema_ready": True,
    }


def update_farmer_nearby_sharing(
    db: Session,
    farmer_id: int,
    *,
    share_cultivation_nearby: bool,
    share_area_nearby: bool,
    nearby_locality_label: Optional[str],
) -> Dict[str, Any]:
    """Persist opt-in/opt-out cultivation sharing preferences for a farmer."""
    if not has_nearby_consent_schema(db):
        raise RuntimeError("Nearby sharing consent columns are not applied in the database yet.")
    clean_label = nearby_locality_label.strip() if nearby_locality_label else None
    db.execute(
        text(
            "UPDATE farmers "
            "SET share_cultivation_nearby = :sc, "
            "    share_area_nearby = :sa, "
            "    nearby_locality_label = :lbl "
            "WHERE id = :fid"
        ),
        {
            "sc": bool(share_cultivation_nearby),
            "sa": bool(share_area_nearby) if share_cultivation_nearby else False,
            "lbl": clean_label,
            "fid": farmer_id,
        },
    )
    db.commit()
    return get_farmer_nearby_sharing(db, farmer_id)
