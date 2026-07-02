# app/mock_signals.py
"""
Mock microwave signal database and patient data for the Neuro-Triage Stroke Agent.
Simulates a multi-channel microwave antenna array measuring phase and amplitude shifts.
"""

from typing import List, Dict, Any

# Pre-baked datasets of simulated microwave signal data and patient vitals
MOCK_PATIENTS: List[Dict[str, Any]] = [
    {
        "id": "PT-001",
        "name": "John Doe",
        "systolic_bp": 142,
        "onset_time_hours": 2.5,
        # Ischemic stroke: minor/moderate phase shifts, normal to slightly reduced amplitude shifts
        # Simulates localized decrease in brain tissue conductivity/permittivity (less blood flow)
        "phase_shifts": [12.4, 11.8, 14.2, 10.5, 9.8, 15.1, 13.0, 11.2],
        "amplitude_shifts": [-3.1, -2.8, -3.5, -2.5, -2.2, -3.8, -3.0, -2.7],
        "ground_truth": "Ischemic",
        "clinical_notes": "Patient presents with sudden onset left-sided weakness and facial droop. Onset within the tPA thrombolysis window."
    },
    {
        "id": "PT-002",
        "name": "Jane Smith",
        "systolic_bp": 195,
        "onset_time_hours": 1.5,
        # Hemorrhagic stroke: high phase shifts, significant amplitude attenuation
        # Simulates blood pooling in the brain (extracellular blood has high permittivity and high conductivity)
        "phase_shifts": [35.2, 38.9, 41.5, 33.1, 29.8, 42.0, 37.4, 34.6],
        "amplitude_shifts": [-8.2, -9.1, -10.5, -7.8, -7.0, -11.0, -9.4, -8.5],
        "ground_truth": "Hemorrhagic",
        "clinical_notes": "Patient presents with severe headache, vomiting, and altered consciousness. Extremely elevated blood pressure."
    },
    {
        "id": "PT-003",
        "name": "Robert Lee",
        "systolic_bp": 165,
        "onset_time_hours": 5.0,
        # Ischemic stroke: minor/moderate phase shifts
        # Simulates onset outside standard tPA window but potentially within thrombectomy window
        "phase_shifts": [13.1, 12.0, 15.0, 11.2, 10.4, 15.9, 13.8, 12.1],
        "amplitude_shifts": [-3.3, -3.0, -3.7, -2.7, -2.4, -4.0, -3.2, -2.9],
        "ground_truth": "Ischemic",
        "clinical_notes": "Patient found with right-sided hemiparesis. Onset estimated at 5 hours ago (outside standard 4.5h tPA window)."
    },
    {
        "id": "PT-004",
        "name": "Mary Johnson",
        "systolic_bp": 120,
        "onset_time_hours": 0.5,
        # Normal control: very low phase shifts, baseline amplitude attenuation
        "phase_shifts": [2.1, 1.8, 3.0, 2.5, 1.2, 2.8, 2.2, 1.9],
        "amplitude_shifts": [-1.0, -0.9, -1.2, -1.1, -0.7, -1.1, -1.0, -0.9],
        "ground_truth": "Normal",
        "clinical_notes": "Patient experienced transient dizziness, currently asymptomatic with normal neuro exam."
    },
    {
        "id": "PT-005",
        "name": "William Davis",
        "systolic_bp": 210,
        "onset_time_hours": 6.5,
        # Hemorrhagic stroke: high phase shifts, significant amplitude attenuation, late presentation
        "phase_shifts": [38.1, 36.4, 43.2, 35.8, 31.2, 40.5, 38.9, 36.0],
        "amplitude_shifts": [-9.0, -8.7, -11.2, -8.4, -7.5, -10.2, -9.8, -8.9],
        "ground_truth": "Hemorrhagic",
        "clinical_notes": "Patient presents with acute onset right hemiplegia and high BP, symptoms progressing over the last 6.5 hours."
    }
]


def get_patient_data(patient_id: str) -> Dict[str, Any]:
    """
    Retrieve mock patient data by ID.
    
    Args:
        patient_id: The unique identifier for the patient.
        
    Returns:
        A dictionary containing patient vitals and microwave signal arrays.
    """
    for patient in MOCK_PATIENTS:
        if patient["id"] == patient_id:
            return patient
    raise ValueError(f"Patient with ID {patient_id} not found.")


def get_all_patient_ids() -> List[str]:
    """
    Get a list of all mock patient IDs.
    """
    return [patient["id"] for patient in MOCK_PATIENTS]
