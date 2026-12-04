# Standard: Google ADK (Agent Development Kit) Engineering

## 1. Spec-Driven Lifecycle (`DESIGN_SPEC.md`)
Every ADK agent project MUST maintain `DESIGN_SPEC.md` at the repository root as its primary contract covering:
- Target capabilities, core user journeys, and out-of-scope actions.
- Declared tools, external integrations, and safety/privacy guardrails.
- Mandatory evaluation criteria and passing thresholds.

---

## 2. Standard ADK Project Layout
All ADK projects MUST follow the canonical directory structure so `adk web`, `adk eval`, `adk api_server`, and `adk deploy` discover `root_agent` automatically:
```text
project_root/
├── DESIGN_SPEC.md
├── app/
│   ├── __init__.py          # Must import agent (`from . import agent`)
│   ├── agent.py             # Must export `root_agent`
│   ├── tools.py             # Strongly-typed FunctionTools with clear docstrings
│   └── callbacks.py         # PII redaction & AppSec guardrails
├── tests/
│   ├── eval/
│   │   ├── eval_config.json
│   │   └── evalsets/*.evalset.json
│   └── unit/
├── requirements.txt
├── Dockerfile
└── Makefile
```

---

## 3. Agent Design, Orchestration & Model Preservation
- **Primitives**: Use `Agent` (`LlmAgent`) for reasoning units, `SequentialAgent` / `ParallelAgent` / `LoopAgent` for deterministic workflows, and `sub_agents` or `AgentTool` for modular delegation (always set `description` on delegated agents).
- **State Discipline**: Use explicit `session.state` key prefixes (`user:`, `app:`, `temp:`) and `output_key` for structured inter-agent handoffs.
- **Model Preservation**:
  - NEVER change an existing agent's `model` unless explicitly requested by the user.
  - Use Gemini 3 series (`gemini-3-flash-preview`, `gemini-3-pro-preview`) for newly created agents; avoid deprecated `gemini-1.5-*` or `gemini-2.0-*` models.
  - If a model returns `404`, check `GOOGLE_CLOUD_LOCATION` (e.g., `global` vs. `us-central1`) before altering model identifiers.
- **Built-in Tool Import Precision**:
  - Always import tool instances rather than parent modules:
    ```python
    # CORRECT
    from google.adk.tools.load_web_page import load_web_page
    # WRONG (imports module, breaks tool registration)
    from google.adk.tools import load_web_page
    ```

---

## 4. Security, Privacy & Workspace Integration
- **Guardrail Callbacks**: Attach `before_model_callback` / `before_tool_callback` to sanitize PII (`standards/PRIVACY.md`) before LLM inference and validate tool inputs (`standards/SECURITY_APPSEC.md`).
- **Google Workspace Gateway**: Connect agents to Gmail, Drive, Docs, Sheets, Slides, Calendar, Chat, or Tasks strictly via `MCPToolset` (Google Workspace MCP servers) or `gwscli` per `standards/GOOGLE_WORKSPACE.md` — never wrap direct Workspace REST APIs as agent tools.
- **OWASP LLM01 Sink Isolation**: Treat all model outputs as untrusted data before passing them to SQL, shell, HTML, or CSV sinks.

---

## 5. Mandatory Behavioral Evaluation (`adk eval`)
Unit tests (`pytest` / `unittest`) validate deterministic helper code, **NOT** agent reasoning or tool-calling quality. Every ADK project MUST include:
- `tests/eval/eval_config.json` defining `criteria` (e.g., `tool_trajectory_avg_score`, `response_match_score`, `final_response_match_v2`, `hallucinations_v1`, `safety_v1`).
- At least one evalset in `tests/eval/evalsets/*.evalset.json` tested via `adk eval ./app ...` or `make eval`.

---

## 6. Deployment & Human Approval Gate
- **Local Playground**: `adk web .` (or `make playground`).
- **Production Targets**:
  - **Containerized (Cloud Run / Zero-Trust VPS)**: Multi-stage non-root `Dockerfile` serving `adk api_server --host 0.0.0.0 --port 8080 .`.
  - **Managed Runtime**: Vertex AI Agent Engine (`adk deploy agent_engine ...`).
- **Mandatory Gate**: NEVER execute production deployments (`adk deploy`, `gcloud run deploy`, or VPS rollouts) without explicit human approval.
