# tests/unit/test_security.py
"""
Unit tests for validation logic, queue locks, and cryptographically chained audit logging.
"""

import pytest
import os
import tempfile
import hashlib
from app.security import validate_patient_data, PatientQueueLock, AuditLogger

def test_validation_vitals_out_of_bounds() -> None:
    """Tests validation constraints for vitals boundaries."""
    # Systolic BP high limit
    bad_bp_patient = {
        "id": "PT-999",
        "name": "Test",
        "systolic_bp": 350,  # Max 300 mmHg
        "onset_time_hours": 2.0,
        "phase_shifts": [1.0] * 8,
        "amplitude_shifts": [-1.0] * 8
    }
    with pytest.raises(ValueError, match="Systolic BP.*outside physiological limits"):
        validate_patient_data(bad_bp_patient)

    # Onset time limit
    bad_onset_patient = bad_bp_patient.copy()
    bad_onset_patient["systolic_bp"] = 120
    bad_onset_patient["onset_time_hours"] = 80.0  # Max 72 hours
    with pytest.raises(ValueError, match="Onset time.*outside physiological limits"):
        validate_patient_data(bad_onset_patient)

def test_validation_corrupted_sensor_arrays() -> None:
    """Tests validation constraints for corrupted sensor logs."""
    # Wrong length phase shifts
    bad_phase_patient = {
        "id": "PT-999",
        "name": "Test",
        "systolic_bp": 120,
        "onset_time_hours": 2.0,
        "phase_shifts": [1.0] * 5,  # Needs exactly 8 elements
        "amplitude_shifts": [-1.0] * 8
    }
    with pytest.raises(ValueError, match="Phase shifts must be an array of exactly 8 elements"):
        validate_patient_data(bad_phase_patient)

    # Amplitude shift positive values
    bad_amp_patient = bad_phase_patient.copy()
    bad_amp_patient["phase_shifts"] = [1.0] * 8
    bad_amp_patient["amplitude_shifts"] = [1.5] * 8  # Needs to be negative (attenuation)
    with pytest.raises(ValueError, match="Amplitude shift.*outside standard attenuation limits"):
        validate_patient_data(bad_amp_patient)

def test_patient_queue_concurrency_locks() -> None:
    """Tests that the thread-safe patient lock prevents concurrent processing of the same ID."""
    lock_manager = PatientQueueLock()
    
    # First acquisition succeeds
    assert lock_manager.acquire("PT-001") is True
    
    # Second acquisition fails (currently locked)
    assert lock_manager.acquire("PT-001") is False
    
    # Lock on different patient ID succeeds
    assert lock_manager.acquire("PT-002") is True
    
    # Releasing lock allows subsequent acquisition
    lock_manager.release("PT-001")
    assert lock_manager.acquire("PT-001") is True
    
    # Cleanup locks
    lock_manager.release("PT-001")
    lock_manager.release("PT-002")

def test_audit_logger_cryptographic_chain() -> None:
    """
    Tests that the audit logger obfuscates patient IDs and forms
    a cryptographically linked chain of logs (tamper-evident).
    """
    with tempfile.NamedTemporaryFile(delete=False) as tmpfile:
        log_path = tmpfile.name
        
    try:
        logger = AuditLogger(log_path=log_path, salt="test_salt")
        
        # Write first log entry
        hash1 = logger.log_diagnostic_run("PT-001", "RUN_TEST_A")
        # Write second log entry
        hash2 = logger.log_diagnostic_run("PT-002", "RUN_TEST_B")
        
        # Read the file and verify hashes are chained
        with open(log_path, "r") as f:
            lines = f.readlines()
            
        assert len(lines) == 2
        
        # Parse entry 1
        line1_parts = lines[0].strip().split("|")
        # Parse entry 2
        line2_parts = lines[1].strip().split("|")
        
        # Obfuscation validation: ID must not be raw
        assert "PT-001" not in lines[0]
        assert "PT-002" not in lines[1]
        
        # Cryptographic chain verification:
        # Re-compute current hash2 using entry content of line 2 and previous hash1
        entry_content2 = f"{line2_parts[0]}|{line2_parts[1]}|{line2_parts[2]}"
        hasher = hashlib.sha256()
        hasher.update((entry_content2 + hash1).encode())
        expected_hash2 = hasher.hexdigest()
        
        assert line2_parts[3] == expected_hash2
        
    finally:
        if os.path.exists(log_path):
            os.remove(log_path)
