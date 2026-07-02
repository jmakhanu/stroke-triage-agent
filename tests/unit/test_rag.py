# tests/unit/test_rag.py
"""
Unit tests for the local RAG search tool in app/rag_search_tool.py.
"""

import pytest
import os
from app.rag_search_tool import search_local_guidelines

def test_rag_search_ischemic() -> None:
    """
    Test retrieving guidelines for Ischemic stroke.
    """
    result = search_local_guidelines("Ischemic")
    assert "error" not in result
    assert result["document_reference"] == "MoH-ST-2026-V1.2"
    assert result["stroke_type"] == "Ischemic"
    assert "Ischemic" in result["specific_treatment_guidelines"]
    assert "Thrombolysis" in result["specific_treatment_guidelines"]
    assert "Aspirin" in result["specific_treatment_guidelines"]

def test_rag_search_hemorrhagic() -> None:
    """
    Test retrieving guidelines for Hemorrhagic stroke.
    """
    result = search_local_guidelines("Hemorrhagic")
    assert "error" not in result
    assert result["document_reference"] == "MoH-ST-2026-V1.2"
    assert result["stroke_type"] == "Hemorrhagic"
    assert "Hemorrhagic" in result["specific_treatment_guidelines"]
    assert "STRICTLY CONTRAINDICATED" in result["specific_treatment_guidelines"]
    assert "Labetalol" in result["specific_treatment_guidelines"]

def test_rag_search_normal() -> None:
    """
    Test fallback to baseline standard guidelines for Normal case.
    """
    result = search_local_guidelines("Normal")
    assert "error" not in result
    assert "Baseline Clinical Guidelines" in result["specific_treatment_guidelines"]
