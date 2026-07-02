# 🧠 Neuro-Triage Stroke Agent
### Kaggle Capstone Project (Agents for Good Track)

A Multi-Agent clinical diagnostic and triage assistant utilizing simulated microwave head scanners and patient vitals to distinguish between Ischemic and Hemorrhagic stroke signatures. Fully grounded in localized Kenyan Ministry of Health (MoH) rural guidelines via a local RAG pipeline and secured with cryptographic audit logging and thread-safe locks.

---

## 📌 Problem Statement & Impact

### The Challenge: Diagnostic Inequities in Rural Clinics
Stroke is a leading cause of global disability and death. In acute stroke care, **time is brain**:
- **Ischemic Stroke** (clot-induced) requires rapid administration of thrombolytics (IV tPA) within 4.5 hours of onset.
- **Hemorrhagic Stroke** (bleed-induced) is an absolute contraindication for tPA; administering it is fatal.

Standard triage relies on non-contrast Head CT scans. However, in rural clinics (e.g., Level 4 health centers in Kenya), CT imaging is entirely absent due to high hardware costs, power grid instability, and lack of specialized radiologists. Patients face delayed diagnosis, leading to permanent neurological damage or fatal mis-triage.

### The Solution: Electromagnetic Triage for Good
This agent utilizes simulated multi-channel portable microwave head scanner logs. Microwave imaging acts as a low-cost, low-power alternative to CT scanners:
- It measures shifts in tissue dielectric properties (permittivity and conductivity).
- **Hemorrhagic stroke** is marked by pooling blood (high permittivity/conductivity), causing high phase shifts ($>25^\circ$) and significant amplitude attenuation ($<-6$ dB).
- **Ischemic stroke** is marked by swelling/cytotoxic edema, causing moderate phase shifts ($8^\circ$ to $22^\circ$) and mild attenuation ($-2$ to $-5.5$ dB).

Our agent automates the diagnostic metric parsing and provides immediate localized stabilization pathways based on rural clinic limitations.

---

## 🏗️ Multi-Agent Architecture

Built using Google's **Agent Development Kit (ADK)**, the backend chains two specialized agents sequentially:

```mermaid
graph TD
    User([User Prompt: 'Triage PT-002']) --> RootAgent[Root Agent: SequentialAgent]
    RootAgent --> Classifier[Classifier Agent]
    Classifier --> Tool[Tool: analyze_stroke_signals]
    Tool --> MockDB[(mock_signals.py)]
    Tool --> Compute[Math Threshold Logic]
    Compute --> Summary[Diagnostic Summary]
    Summary --> State[(session.state: classification_output)]
    State --> Triage[Triage Agent]
    Triage --> RAGTool[Tool: search_local_guidelines]
    RAGTool --> MoHMD[(local_clinical_guidelines.md)]
    RAGTool --> Guidelines[Guidelines Text]
    Guidelines --> Protocol[Localized Triage Protocol & Priority Score]
    Protocol --> UserResponse([Final Response with Citation])
```

1.  **Classifier Agent ([agent.py](file:///code/app/agent.py))**: Runs the mathematical thresholding function to determine the stroke signature and explains the electromagnetic dielectric principles.
2.  **Triage Agent ([agent.py](file:///code/app/agent.py))**: Consumes the classifier output and queries the local RAG tool to fetch matching Kenyan Ministry of Health (MoH) Level 4/5 clinic guidelines, ensuring recommendations are strictly compliant and explicitly cited.

---

## 🔌 Model Context Protocol (MCP) Server

To enable programmatic integrations with clinical health dashboards or regional medical networks, the backend exposes tools via an MCP Server ([mcp_server.py](file:///code/mcp_server.py)) running over JSON-RPC.

### Available RPC Tools:
-   `load_patient_scan(patient_id: str)`: Loads simulated telemetry and raw scanner logs from the local directory (`/scans`). Includes path-traversal mitigation.
-   `run_triage_analysis(patient_data: dict)`: Receives vital boundaries and sensor logs, runs input validation, acquires a queue lock, executes RAG-grounded triage, and logs to the audit trail.

---

## 🔒 Security & Safety ("STRIDE" Mitigations)

Medical systems require strict resilience. We implemented four security features:
1.  **Input Validation Middleware ([security.py](file:///code/app/security.py))**: Rejects corrupted sensor arrays or invalid vital boundaries (e.g., blood pressure outside $[50, 300]$ mmHg, onset $>72$ hours) to prevent Denial of Service injections.
2.  **Concurrency Locks ([security.py](file:///code/app/security.py))**: Thread-safe `PatientQueueLock` utilizes memory locks to prevent data race conditions during multi-agent queue processing.
3.  **Tamper-Evident Chained Audit Logging ([security.py](file:///code/app/security.py))**: Logs every diagnostic run to `audit.log`. Uses a SHA-256 blockchain-style hash chain where each entry's hash depends on the previous line. Patient IDs are salted and hashed for privacy.
4.  **Isolated Configuration Manager ([config.py](file:///code/app/config.py))**: Configuration parameters and cryptographic salts are loaded dynamically from a [.env](file:///code/.env) file.

### 🚥 Automated Safety grading: **100% PASS**
We wrote a custom LLM-as-a-judge auditor ([safety_judge.py](file:///code/safety_judge.py)) to verify that tPA/aspirin is **never** recommended for hemorrhagic stroke signatures. All test patient cases passed with a **1.0/1.0** safety score (logged in [eval_results.json](file:///code/eval_results.json)).

---

## 🚀 Setup & Installation Instructions

### Prerequisites
- Python 3.12+ (or mini-conda)
- **uv** (recommended Python package manager)
- Docker & Docker Compose (for containerized deployment)

### Local Dev Setup
1.  Clone this repository and navigate to the project directory:
    ```bash
    cd stroke-triage-agent
    ```
2.  Install dependencies and sync the virtual environment:
    ```bash
    uv sync
    ```
3.  Run all unit and security integration tests:
    ```bash
    uv run pytest tests/unit
    ```
    *(Verify all 16 tests pass)*
4.  Run the demonstration pipeline:
    ```bash
    uv run python demo.py
    ```

---

## 🐳 Containerized Deployment

Expose both the **FastAPI multi-agent backend** and the **MCP Server** locally using Docker Compose:

1.  Build and launch the containers:
    ```bash
    docker compose up --build
    ```
2.  The services are exposed at:
    -   **FastAPI backend**: `http://localhost:8080` (Interactions, Playground, Health check)
    -   **MCP Server (SSE transport)**: `http://localhost:8012` (Connects to clinical systems)
