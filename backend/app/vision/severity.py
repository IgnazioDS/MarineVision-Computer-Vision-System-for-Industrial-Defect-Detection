"""Defect severity calculation."""

from typing import Iterable

CLASS_WEIGHTS = {
    "leak": 1.0,
    "crack": 0.95,
    "safety_hazard": 0.95,
    "missing_bolt": 0.9,
    "damaged_component": 0.85,
    "corrosion": 0.7,
    "cable_disorder": 0.6,
    "surface_wear": 0.5,
}


def severity_score(
    defect_class: str, confidence: float, area_ratio: float
) -> float:
    """
    Calculate severity score for a detection.

    Args:
        defect_class: Class name of defect.
        confidence: Detection confidence 0..1.
        area_ratio: Bounding box area ratio (w*h, normalized).

    Returns:
        Severity score 0..1.
    """
    weight = CLASS_WEIGHTS.get(defect_class, 0.7)
    area_factor = 1.0 + min(area_ratio, 0.5)
    score = weight * confidence * area_factor
    return float(min(score, 1.0))


def severity_for(score: float) -> str:
    """
    Map severity score to severity level.

    Args:
        score: Severity score 0..1.

    Returns:
        Severity level: "critical", "high", "medium", or "low".
    """
    if score >= 0.75:
        return "critical"
    elif score >= 0.55:
        return "high"
    elif score >= 0.35:
        return "medium"
    else:
        return "low"


def max_severity(severities: Iterable[str]) -> str | None:
    """
    Find the maximum severity from a list.

    Args:
        severities: Iterable of severity strings.

    Returns:
        Maximum severity level or None if empty.
    """
    severity_order = {"critical": 3, "high": 2, "medium": 1, "low": 0}
    severities_list = list(severities)
    if not severities_list:
        return None
    return max(severities_list, key=lambda s: severity_order.get(s, -1))
