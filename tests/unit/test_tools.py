# tests/unit/test_tools.py
"""
Unit tests for stroke triage agent tool logic in app/tools.py.
"""

import pytest
from app.tools import analyze_stroke_signals

def test_analyze_stroke_signals_ischemic() -> None:
    """
    Test classification of Ischemic stroke patients.
    """
    # PT-001 (Ischemic)
    result = analyze_stroke_signals("PT-001")
    assert "error" not in result
    assert result["suggested_classification"] == "Ischemic"
    assert result["confidence_score"] == 0.90
    assert result["avg_phase_shift_deg"] > 8.0 and result["avg_phase_shift_deg"] < 22.0

def test_analyze_stroke_signals_hemorrhagic() -> None:
    """
    Test classification of Hemorrhagic stroke patients.
    """
    # PT-002 (Hemorrhagic)
    result = analyze_stroke_signals("PT-002")
    assert "error" not in result
    assert result["suggested_classification"] == "Hemorrhagic"
    assert result["confidence_score"] == 0.95  # BP is 195 (>= 180)
    assert result["avg_phase_shift_deg"] > 25.0

def test_analyze_stroke_signals_normal() -> None:
    """
    Test classification of Normal control patient.
    """
    # PT-004 (Normal)
    result = analyze_stroke_signals("PT-004")
    assert "error" not in result
    assert result["suggested_classification"] == "Normal"
    assert result["confidence_score"] == 0.95
    assert result["avg_phase_shift_deg"] < 5.0

def test_analyze_stroke_signals_invalid_id() -> None:
    """
    Test handling of an invalid patient ID.
    """
    result = analyze_stroke_signals("PT-999")
    assert "error" in result
    assert "not found" in result["error"]
