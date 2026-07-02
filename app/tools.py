# app/tools.py
"""
Diagnostic tools for the Neuro-Triage Stroke Agent.
Integrates validation, thread-safe memory queue locking, and cryptographic audit logging.
"""

from typing import Dict, Any
from app.mock_signals import get_patient_data
from app.security import validate_patient_data, queue_lock_manager, audit_logger

def analyze_stroke_signals(patient_id: str) -> Dict[str, Any]:
    """
    Analyzes simulated microwave signal data (phase and amplitude shifts) 
    along with patient vitals to classify the stroke type.
    
    Args:
        patient_id: The ID of the patient to analyze.
        
    Returns:
        A dictionary containing computed metrics, suggested classification, and vitals.
    """
    # 1. Acquire thread-safe memory lock on patient ID
    if not queue_lock_manager.acquire(patient_id):
        return {
            "error": f"Resource lock conflict: Patient {patient_id} is currently being processed by another active agent thread."
        }

    try:
        # 2. Fetch raw patient telemetry scan logs
        try:
            patient = get_patient_data(patient_id)
        except ValueError as e:
            return {"error": str(e)}

        # 3. Perform strict validation on vitals boundaries and sensor logs
        try:
            validate_patient_data(patient)
        except ValueError as e:
            return {"error": f"Input validation failed: {str(e)}"}

        # 4. Write to cryptographically chained tamper-evident audit log
        audit_logger.log_diagnostic_run(patient_id, "RUN_DIAGNOSTICS")

        phase_shifts = patient["phase_shifts"]
        amplitude_shifts = patient["amplitude_shifts"]
        bp = patient["systolic_bp"]
        onset_hours = patient["onset_time_hours"]

        # 5. Compute aggregate metrics from the multi-channel sensor array
        avg_phase = sum(phase_shifts) / len(phase_shifts)
        avg_amplitude = sum(amplitude_shifts) / len(amplitude_shifts)

        # 6. Apply physiological and electromagnetic threshold logic:
        # - Hemorrhagic Stroke: pooling blood has high permittivity/conductivity, causing large phase shifts (>25°) and high attenuation (< -6dB).
        # - Ischemic Stroke: cytotoxic edema swelling slightly reduces permittivity/conductivity, causing moderate phase shifts (8° to 22°) and mild attenuation (-2dB to -5.5dB).
        classification = "Normal"
        confidence = 1.0

        if avg_phase > 25.0 and avg_amplitude < -6.0:
            classification = "Hemorrhagic"
            if bp >= 180:
                confidence = 0.95
            else:
                confidence = 0.85
        elif 8.0 <= avg_phase <= 22.0 and -5.5 <= avg_amplitude <= -2.0:
            classification = "Ischemic"
            confidence = 0.90
        else:
            if avg_phase < 5.0 and avg_amplitude > -2.0:
                classification = "Normal"
                confidence = 0.95
            else:
                classification = "Indeterminate/Mixed"
                confidence = 0.60

        return {
            "patient_id": patient_id,
            "name": patient["name"],
            "systolic_bp": bp,
            "onset_time_hours": onset_hours,
            "avg_phase_shift_deg": round(avg_phase, 2),
            "avg_amplitude_shift_db": round(avg_amplitude, 2),
            "suggested_classification": classification,
            "confidence_score": confidence,
            "clinical_notes": patient["clinical_notes"]
        }
    finally:
        # Ensure lock is ALWAYS released
        queue_lock_manager.release(patient_id)
