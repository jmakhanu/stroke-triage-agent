# app/rag_search_tool.py
"""
Local RAG search tool for the Neuro-Triage Stroke Agent.
Extracts relevant sections of the Kenyan MoH stroke triage guidelines based on classification output.
"""

import os
from typing import Dict, Any

def search_local_guidelines(stroke_type: str) -> Dict[str, Any]:
    """
    Retrieves the localized Kenyan MoH treatment guidelines matching the diagnosed stroke type.
    
    Args:
        stroke_type: The diagnosed stroke type (e.g., 'Ischemic', 'Hemorrhagic', 'Normal', or 'Indeterminate').
        
    Returns:
        A dictionary containing the parsed guideline sections and document metadata.
    """
    # Locate local_clinical_guidelines.md in project root
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    guideline_path = os.path.join(base_dir, "local_clinical_guidelines.md")
    
    if not os.path.exists(guideline_path):
        return {
            "error": f"Clinical guidelines file not found at {guideline_path}.",
            "suggested_actions": ["Verify file exists in project root."]
        }
        
    try:
        with open(guideline_path, "r", encoding="utf-8") as f:
            content = f.read()
    except Exception as e:
        return {"error": f"Failed to read clinical guidelines: {str(e)}"}
        
    # Simple markdown parser splitting by headers
    sections = content.split("## ")
    doc_ref = "MoH-ST-2026-V1.2"
    general_triage = ""
    target_protocol = ""
    transport_protocol = ""

    for section in sections:
        if "Kenyan Ministry of Health" in section:
            # Parse header block for metadata
            for line in section.split("\n"):
                if "Document Reference:" in line:
                    doc_ref = line.split("Document Reference:")[-1].strip()
        elif section.startswith("Section 1:"):
            general_triage = "## " + section.strip()
        elif section.startswith("Section 2:") and stroke_type.lower() == "ischemic":
            target_protocol = "## " + section.strip()
        elif section.startswith("Section 3:") and stroke_type.lower() == "hemorrhagic":
            target_protocol = "## " + section.strip()
        elif section.startswith("Section 4:"):
            transport_protocol = "## " + section.strip()
            
    # Default message if no matching protocol found (e.g. Normal or Indeterminate)
    if not target_protocol:
        target_protocol = f"## Section 2/3: Baseline Clinical Guidelines for {stroke_type} cases\n- Stroke signature classified as '{stroke_type}'. Maintain vitals observation.\n- Do NOT administer anticoagulants or thrombolytics until formal hospital CT confirmation is obtained."

    return {
        "document_reference": doc_ref,
        "stroke_type": stroke_type,
        "general_stabilization_guidelines": general_triage,
        "specific_treatment_guidelines": target_protocol,
        "transport_referral_guidelines": transport_protocol
    }
