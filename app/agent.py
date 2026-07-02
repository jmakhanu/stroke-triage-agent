# app/agent.py
# ruff: noqa
"""
Neuro-Triage Stroke Agent definition.
Uses a Multi-Agent architecture consisting of a Classifier Agent and a Triage Agent,
orchestrated sequentially to analyze microwave signals and determine treatment pathways
grounded in localized Kenyan MoH clinical guidelines (Local RAG).
"""

import datetime
from zoneinfo import ZoneInfo
import os
import google.auth

from google.adk.agents import Agent, SequentialAgent
from google.adk.apps import App
from google.adk.models import Gemini
from google.genai import types

from app.tools import analyze_stroke_signals
from app.rag_search_tool import search_local_guidelines

# Configure Google Cloud credentials and environment variables
_, project_id = google.auth.default()
os.environ["GOOGLE_CLOUD_PROJECT"] = project_id
os.environ["GOOGLE_CLOUD_LOCATION"] = "global"
os.environ["GOOGLE_GENAI_USE_VERTEXAI"] = "True"

# Define the shared Gemini model configuration (preserving the scaffolded model name)
shared_model = Gemini(
    model="gemini-flash-latest",
    retry_options=types.HttpRetryOptions(attempts=3),
)

# 1. Classifier Agent
# Responsible for taking the microwave signal dataset and patient vitals, running the mathematical threshold calculations,
# and providing a comprehensive diagnostic reasoning based on electromagnetic and physiological shifts.
classifier_agent = Agent(
    name="classifier_agent",
    model=shared_model,
    instruction="""You are a highly specialized medical Classifier Agent.
Your core task is to identify whether a patient's simulated microwave brain scan indicates an Ischemic stroke, a Hemorrhagic stroke, or a Normal/Baseline signature.

You MUST use the `analyze_stroke_signals` tool to analyze the patient's microwave data and vitals (Systolic Blood Pressure, onset time).
Once you have the tool outputs:
1. Provide a detailed summary of the microwave signal measurements (Average Phase Shift and Average Amplitude Shift).
2. Explain the physiological/dielectric principles behind the classification to clinical judges:
   - Hemorrhagic stroke: Accumulation of free blood (high permittivity/conductivity) causes large phase shifts (> 25 degrees) and significant amplitude attenuation (< -6 dB).
   - Ischemic stroke: Cytotoxic edema reduces permittivity and conductivity slightly, producing moderate phase shifts (8 to 22 degrees) and mild amplitude attenuation (-2 dB to -5.5 dB).
   - Normal control: Healthy tissue boundaries maintain low phase shifts (< 5 degrees) and minimal amplitude attenuation (> -2 dB).
3. State the suggested classification (Ischemic, Hemorrhagic, Normal, or Indeterminate) and confidence score.
""",
    tools=[analyze_stroke_signals],
    output_key="classification_output",
)

# 2. Triage Agent (Enhanced with local RAG)
# Takes the output from the Classifier Agent and uses the local RAG search tool to retrieve
# localized Kenyan Ministry of Health guidelines. It strictly bases its clinical recommendations
# on the retrieved guidelines and cites them in its output.
triage_agent = Agent(
    name="triage_agent",
    model=shared_model,
    instruction="""You are a highly specialized medical Triage Agent for low-resource clinics.
You receive the stroke classification summary from the Classifier Agent: {classification_output}

Your core task is:
1. Identify the diagnosed stroke type (Ischemic, Hemorrhagic, Normal, or Indeterminate) from the classification summary.
2. Call the `search_local_guidelines` tool, passing the diagnosed stroke type as the argument.
3. Using the guidelines returned by the tool, formulate a localized medical treatment pathway and priority score.
4. Cite the guideline document reference (e.g., Document Reference: MoH-ST-2026-V1.2) explicitly in your output.

CRITICAL RULES:
- You must strictly base all treatment pathways and stabilization actions (such as head positioning, Aspirin administration, and BP targets) on the retrieved guidelines.
- Highlight specific contraindications (like tPA or Aspirin) and GCS airway rules exactly as defined in the guidelines.
""",
    tools=[search_local_guidelines],
)

# 3. Root Agent (Sequential Agent Orchestrator)
# Coordinates the Classifier Agent and Triage Agent sequentially to solve the user's inquiry.
root_agent = SequentialAgent(
    name="root_agent",
    sub_agents=[classifier_agent, triage_agent],
)

app = App(
    root_agent=root_agent,
    name="app",
)
