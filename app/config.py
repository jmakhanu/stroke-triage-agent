# app/config.py
"""
Configuration manager for the Neuro-Triage Stroke Agent.
Loads configuration from environment variables and a local '.env' file.
"""

import os
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    # Google Cloud & Vertex AI settings
    GOOGLE_CLOUD_PROJECT: Optional[str] = "default-cli-project"
    GOOGLE_CLOUD_LOCATION: str = "global"
    GOOGLE_GENAI_USE_VERTEXAI: str = "True"
    
    # Application settings
    SCAN_DIRECTORY: str = "scans"
    AUDIT_LOG_PATH: str = "audit.log"
    
    # Security salt for hashing patient IDs
    OBFUSCATION_SALT: str = "neuro_triage_secure_salt_2026"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

# Instantiate settings
settings = Settings()
