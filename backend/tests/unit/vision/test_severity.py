"""Tests for severity calculation."""

import pytest

from app.vision.severity import (
    CLASS_WEIGHTS,
    max_severity,
    severity_for,
    severity_score,
)


def test_class_weights():
    """Test CLASS_WEIGHTS dict."""
    assert CLASS_WEIGHTS["leak"] == 1.0
    assert CLASS_WEIGHTS["crack"] == 0.95
    assert CLASS_WEIGHTS["corrosion"] == 0.7


def test_severity_score_leak():
    """Test severity score for leak (highest weight)."""
    score = severity_score("leak", 1.0, 0.0)
    # 1.0 * 1.0 * (1.0 + min(0, 0.5)) = 1.0
    assert score == 1.0


def test_severity_score_with_area():
    """Test severity score with area ratio."""
    score = severity_score("corrosion", 0.8, 0.3)
    # 0.7 * 0.8 * (1.0 + 0.3) = 0.7 * 0.8 * 1.3 = 0.728
    expected = 0.7 * 0.8 * 1.3
    assert abs(score - expected) < 0.01


def test_severity_score_capped_at_1():
    """Test severity score is capped at 1.0."""
    score = severity_score("leak", 1.0, 1.0)
    # 1.0 * 1.0 * (1.0 + min(1.0, 0.5)) = 1.0 * 1.0 * 1.5 = 1.5, capped to 1.0
    assert score == 1.0


def test_severity_score_unknown_class():
    """Test severity score for unknown class uses default weight."""
    score = severity_score("unknown_defect", 0.8, 0.0)
    # 0.7 (default) * 0.8 * 1.0 = 0.56
    expected = 0.7 * 0.8 * 1.0
    assert abs(score - expected) < 0.01


def test_severity_for_critical():
    """Test severity_for critical threshold."""
    assert severity_for(0.75) == "critical"
    assert severity_for(0.9) == "critical"


def test_severity_for_high():
    """Test severity_for high threshold."""
    assert severity_for(0.55) == "high"
    assert severity_for(0.74) == "high"


def test_severity_for_medium():
    """Test severity_for medium threshold."""
    assert severity_for(0.35) == "medium"
    assert severity_for(0.54) == "medium"


def test_severity_for_low():
    """Test severity_for low threshold."""
    assert severity_for(0.34) == "low"
    assert severity_for(0.0) == "low"


def test_max_severity_critical():
    """Test max_severity with critical."""
    result = max_severity(["low", "medium", "critical"])
    assert result == "critical"


def test_max_severity_high():
    """Test max_severity without critical."""
    result = max_severity(["low", "medium", "high"])
    assert result == "high"


def test_max_severity_empty():
    """Test max_severity with empty list."""
    result = max_severity([])
    assert result is None


def test_max_severity_single():
    """Test max_severity with single item."""
    result = max_severity(["medium"])
    assert result == "medium"
