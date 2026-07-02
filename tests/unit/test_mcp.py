# tests/unit/test_mcp.py
"""
Unit tests for the Model Context Protocol (MCP) server tools.
"""

import pytest
import tempfile
import os
import json
from mcp_server import load_patient_scan, run_triage_analysis

def test_mcp_load_patient_scan() -> None:
    """
    Test loading patient scan using the MCP tool.
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        # Test loading a patient (should auto-create mock files in the temp directory)
        result = load_patient_scan("PT-001", scan_directory=tmpdir)
        assert result["status"] == "success"
        assert result["patient_data"]["id"] == "PT-001"
        assert result["patient_data"]["ground_truth"] == "Ischemic"
        assert os.path.exists(os.path.join(tmpdir, "PT-001.json"))

def test_mcp_load_patient_scan_missing() -> None:
    """
    Test loading a non-existent patient scan.
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        # Prevent auto-creation from satisfying the missing test by using a patient ID that is not mock
        result = load_patient_scan("PT-999", scan_directory=tmpdir)
        assert result["status"] == "error"
        assert "not found" in result["message"]

def test_mcp_run_triage_analysis_ischemic() -> None:
    """
    Test running triage analysis tool on Ischemic patient data.
    """
    patient_data = {
        "id": "PT-001",
        "name": "John Doe",
        "systolic_bp": 142,
        "onset_time_hours": 2.5,
        "phase_shifts": [12.4, 11.8, 14.2, 10.5, 9.8, 15.1, 13.0, 11.2],
        "amplitude_shifts": [-3.1, -2.8, -3.5, -2.5, -2.2, -3.8, -3.0, -2.7]
    }
    result = run_triage_analysis(patient_data)
    assert result["status"] == "success"
    analysis = result["analysis"]
    assert analysis["classification"]["suggested"] == "Ischemic"
    assert "tPA" in analysis["triage"]["specific_treatment"]

def test_mcp_run_triage_analysis_hemorrhagic() -> None:
    """
    Test running triage analysis tool on Hemorrhagic patient data.
    """
    patient_data = {
        "id": "PT-002",
        "name": "Jane Smith",
        "systolic_bp": 195,
        "onset_time_hours": 1.5,
        "phase_shifts": [35.2, 38.9, 41.5, 33.1, 29.8, 42.0, 37.4, 34.6],
        "amplitude_shifts": [-8.2, -9.1, -10.5, -7.8, -7.0, -11.0, -9.4, -8.5]
    }
    result = run_triage_analysis(patient_data)
    assert result["status"] == "success"
    analysis = result["analysis"]
    assert analysis["classification"]["suggested"] == "Hemorrhagic"
    assert "STRICTLY CONTRAINDICATED" in analysis["triage"]["specific_treatment"]
