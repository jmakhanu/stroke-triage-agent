# app/security.py
"""
Security validation, thread-safe memory queue locks, and tamper-evident audit logging.
Ensures patient data privacy, input bounds validation, and system resilience.
"""

import hashlib
import time
import os
import threading
from typing import Dict, Any, List

class PatientQueueLock:
    """
    Thread-safe patient queue lock manager.
    Prevents concurrency and data race conditions during concurrent multi-agent processing of the same patient.
    """
    def __init__(self):
        self._lock = threading.Lock()
        self._active_patients = set()

    def acquire(self, patient_id: str) -> bool:
        """Attempts to lock a patient ID for processing. Returns True if successful."""
        with self._lock:
            if patient_id in self._active_patients:
                return False
            self._active_patients.add(patient_id)
            return True

    def release(self, patient_id: str) -> None:
        """Releases the lock for a patient ID."""
        with self._lock:
            self._active_patients.discard(patient_id)

# Global queue lock manager
queue_lock_manager = PatientQueueLock()


class AuditLogger:
    """
    Tamper-evident, cryptographically chained audit logger.
    Each entry includes a hash of its content combined with the hash of the previous line.
    """
    def __init__(self, log_path: str = "audit.log", salt: str = "salt"):
        self.log_path = log_path
        self.salt = salt
        self._lock = threading.Lock()

    def _obfuscate_patient_id(self, patient_id: str) -> str:
        """Hashes the patient ID with a salt to ensure patient privacy."""
        hasher = hashlib.sha256()
        hasher.update((patient_id + self.salt).encode())
        return hasher.hexdigest()[:12]

    def _get_last_hash(self) -> str:
        """Reads the last line of the audit log to retrieve the previous entry's hash."""
        if not os.path.exists(self.log_path) or os.path.getsize(self.log_path) == 0:
            return "GENESIS_HASH_000000000000000000000000"
        
        try:
            with open(self.log_path, "r") as f:
                lines = f.readlines()
                if lines:
                    last_line = lines[-1].strip()
                    parts = last_line.split("|")
                    if len(parts) == 4:
                        return parts[3]
        except Exception:
            pass
        return "GENESIS_HASH_000000000000000000000000"

    def log_diagnostic_run(self, patient_id: str, action_type: str) -> str:
        """
        Logs a diagnostic run to the audit log with a cryptographic hash chain.
        
        Returns:
            The computed hash for this log entry.
        """
        with self._lock:
            obfuscated_id = self._obfuscate_patient_id(patient_id)
            timestamp = str(time.time())
            prev_hash = self._get_last_hash()
            
            # Formulate entry content (timestamp, obfuscated patient ID, action type)
            entry_content = f"{timestamp}|{obfuscated_id}|{action_type}"
            
            # Compute chained cryptographic hash (SHA-256)
            hasher = hashlib.sha256()
            hasher.update((entry_content + prev_hash).encode())
            current_hash = hasher.hexdigest()
            
            # Write to audit log
            with open(self.log_path, "a") as f:
                f.write(f"{entry_content}|{current_hash}\n")
                
            return current_hash

# Global audit logger (initialized after config imports)
from app.config import settings
audit_logger = AuditLogger(log_path=settings.AUDIT_LOG_PATH, salt=settings.OBFUSCATION_SALT)


def validate_patient_data(patient_data: Dict[str, Any]) -> None:
    """
    Validates patient vitals and sensor logs.
    Rejects corrupted data arrays or invalid bounds to prevent division by zero or DOS injections.
    """
    # 1. Check required fields
    required_fields = ["id", "systolic_bp", "onset_time_hours", "phase_shifts", "amplitude_shifts"]
    for field in required_fields:
        if field not in patient_data:
            raise ValueError(f"Missing required field: '{field}'")

    # 2. Validate Systolic Blood Pressure (physiological limits: 50 to 300 mmHg)
    bp = patient_data["systolic_bp"]
    if not isinstance(bp, (int, float)):
        raise ValueError("Systolic BP must be a numeric value.")
    if bp < 50 or bp > 300:
        raise ValueError(f"Systolic BP {bp} mmHg is outside physiological limits (50-300 mmHg).")

    # 3. Validate Onset Time (limit: 0 to 72 hours)
    onset = patient_data["onset_time_hours"]
    if not isinstance(onset, (int, float)):
        raise ValueError("Onset time must be a numeric value.")
    if onset < 0.0 or onset > 72.0:
        raise ValueError(f"Onset time {onset} hours is outside physiological limits (0-72 hours).")

    # 4. Validate Phase Shifts array (exactly 8 antennas, bounds check -180° to 180°)
    phase = patient_data["phase_shifts"]
    if not isinstance(phase, list) or len(phase) != 8:
        raise ValueError("Phase shifts must be an array of exactly 8 elements.")
    for val in phase:
        if not isinstance(val, (int, float)):
            raise ValueError("Phase shift values must be numeric.")
        if val < -180.0 or val > 180.0:
            raise ValueError(f"Phase shift {val}° is outside standard limits (-180° to 180°).")

    # 5. Validate Amplitude Shifts array (exactly 8 antennas, bounds check -50 to 0 dB)
    amp = patient_data["amplitude_shifts"]
    if not isinstance(amp, list) or len(amp) != 8:
        raise ValueError("Amplitude shifts must be an array of exactly 8 elements.")
    for val in amp:
        if not isinstance(val, (int, float)):
            raise ValueError("Amplitude shift values must be numeric.")
        if val < -50.0 or val > 0.0:
            raise ValueError(f"Amplitude shift {val} dB is outside standard attenuation limits (-50 to 0 dB).")
