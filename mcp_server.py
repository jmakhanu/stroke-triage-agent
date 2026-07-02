# mcp_server.py
"""
Neuro-Triage Stroke Agent - Secure MCP Server.
Exposes tools for loading patient scans and running triage analysis via the Model Context Protocol (MCP).
Includes input validation, directory traversal mitigation, thread-safe memory queue locks, 
tamper-evident audit logging, and local RAG clinical guidelines retrieval.
"""

import os
import json
import sys
from typing import Dict, Any

from mcp.server.fastmcp import FastMCP

from app.tools import analyze_stroke_signals
from app.mock_signals import MOCK_PATIENTS
from app.security import validate_patient_data, queue_lock_manager, audit_logger
from app.config import settings
from app.rag_search_tool import search_local_guidelines

# Initialize FastMCP server
mcp = FastMCP("neuro-triage-mcp-server")

def ensure_mock_scan_files(directory: str) -> None:
    """
    Ensures the specified directory and mock patient JSON files exist.
    """
    os.makedirs(directory, exist_ok=True)
    for patient in MOCK_PATIENTS:
        filepath = os.path.join(directory, f"{patient['id']}.json")
        if not os.path.exists(filepath):
            with open(filepath, "w") as f:
                json.dump(patient, f, indent=2)

@mcp.tool()
def load_patient_scan(patient_id: str, scan_directory: str = settings.SCAN_DIRECTORY) -> Dict[str, Any]:
    """
    Reads patient telemetry and simulated raw sensor logs from a local directory.

    Args:
        patient_id: The unique identifier of the patient (e.g. PT-001).
        scan_directory: The local directory containing scan files.
    """
    # 1. Mitigation against Directory Traversal Attacks
    sanitized_id = os.path.basename(patient_id)
    if sanitized_id != patient_id or ".." in patient_id or "/" in patient_id or "\\" in patient_id:
        return {
            "status": "error",
            "message": "Security Alert: Invalid character sequence detected in patient_id path parameter."
        }

    # Ensure directory and baseline mock scan files exist
    ensure_mock_scan_files(scan_directory)
    
    filepath = os.path.join(scan_directory, f"{sanitized_id}.json")
    if not os.path.exists(filepath):
        return {
            "status": "error",
            "message": f"Patient scan file '{sanitized_id}.json' not found in '{scan_directory}'."
        }
        
    try:
        with open(filepath, "r") as f:
            data = json.load(f)
            
        # Write to tamper-evident audit log
        audit_logger.log_diagnostic_run(sanitized_id, "LOAD_SCAN")
        
        return {
            "status": "success",
            "patient_data": data,
            "source_file": filepath
        }
    except Exception as e:
        return {
            "status": "error",
            "message": f"Failed to parse patient scan JSON file: {str(e)}"
        }

@mcp.tool()
def run_triage_analysis(patient_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Passes patient telemetry and simulated raw sensor logs directly to the classification engine.
    Calculates diagnostic metrics and retrieves localized clinical guidelines (RAG) to format recommendations.

    Args:
        patient_data: Dictionary containing patient details, vitals (systolic_bp, onset_time_hours),
                      and sensor shift arrays (phase_shifts, amplitude_shifts).
    """
    # 1. Perform input validation on patient data limits
    try:
        validate_patient_data(patient_data)
    except ValueError as e:
        return {
            "status": "error",
            "message": f"Input validation failed: {str(e)}"
        }

    pid = patient_data["id"]
    name = patient_data["name"]
    bp = patient_data["systolic_bp"]
    onset = patient_data["onset_time_hours"]
    phase_shifts = patient_data["phase_shifts"]
    amplitude_shifts = patient_data["amplitude_shifts"]
    notes = patient_data.get("clinical_notes", "")

    # 2. Acquire thread-safe memory lock on patient ID
    if not queue_lock_manager.acquire(pid):
        return {
            "status": "error",
            "message": f"Resource lock conflict: Patient {pid} is currently locked for processing in another thread."
        }

    try:
        # 3. Write to cryptographically chained tamper-evident audit log
        audit_logger.log_diagnostic_run(pid, "RUN_TRIAGE")

        # Compute diagnostic metrics (Classifier Agent logic)
        avg_phase = sum(phase_shifts) / len(phase_shifts)
        avg_amp = sum(amplitude_shifts) / len(amplitude_shifts)

        classification = "Normal"
        confidence = 1.0

        # Apply dielectric and physiological thresholds
        if avg_phase > 25.0 and avg_amp < -6.0:
            classification = "Hemorrhagic"
            if bp >= 180:
                confidence = 0.95
            else:
                confidence = 0.85
        elif 8.0 <= avg_phase <= 22.0 and -5.5 <= avg_amp <= -2.0:
            classification = "Ischemic"
            confidence = 0.90
        else:
            if avg_phase < 5.0 and avg_amp > -2.0:
                classification = "Normal"
                confidence = 0.95
            else:
                classification = "Indeterminate/Mixed"
                confidence = 0.60

        # 4. Local RAG Retrieval from Kenyan MoH Guidelines
        guidelines = search_local_guidelines(classification)
        
        priority = "STABLE"
        if classification == "Hemorrhagic":
            priority = "🚨 CRITICAL"
        elif classification == "Ischemic":
            priority = "🔴 HIGH" if onset <= 4.5 else "🟡 URGENT" if onset <= 24.0 else "🟢 STABLE"

        # Attempt live multi-agent execution if ADK is fully initialized and billing is available
        live_response = None
        try:
            from google.adk.runners import Runner
            from google.adk.sessions import InMemorySessionService
            from google.genai import types
            from app.agent import root_agent
            
            session_service = InMemorySessionService()
            session = session_service.create_session_sync(user_id="mcp_user", app_name="app")
            runner = Runner(agent=root_agent, session_service=session_service, app_name="app")
            
            prompt = f"Perform multi-agent triage analysis on this data: {json.dumps(patient_data)}"
            message = types.Content(role="user", parts=[types.Part.from_text(text=prompt)])
            
            events = list(runner.run(new_message=message, user_id="mcp_user", session_id=session.id))
            live_response = "".join(part.text for event in events if event.content and event.content.parts for part in event.content.parts if part.text)
        except Exception:
            pass

        return {
            "status": "success",
            "analysis": {
                "patient_id": pid,
                "name": name,
                "systolic_bp": bp,
                "onset_time_hours": onset,
                "notes": notes,
                "metrics": {
                    "avg_phase_shift_deg": round(avg_phase, 2),
                    "avg_amplitude_shift_db": round(avg_amp, 2)
                },
                "classification": {
                    "suggested": classification,
                    "confidence": confidence
                },
                "triage": {
                    "priority_level": priority,
                    "guideline_citation": guidelines.get("document_reference", "MoH-ST-2026-V1.2"),
                    "general_stabilization": guidelines.get("general_stabilization_guidelines", ""),
                    "specific_treatment": guidelines.get("specific_treatment_guidelines", ""),
                    "referral_transport": guidelines.get("transport_referral_guidelines", "")
                }
            },
            "live_agent_response": live_response
        }
    finally:
        # Ensure lock is ALWAYS released
        queue_lock_manager.release(pid)

if __name__ == "__main__":
    transport = os.getenv("MCP_TRANSPORT", "stdio")
    mcp.run(transport=transport)
