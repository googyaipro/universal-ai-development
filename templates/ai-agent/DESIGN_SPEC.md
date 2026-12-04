# Design Specification: ADK AI Agent

## 1. Goal & Scope
Describe the business objective, target users, and primary workflows of this Google ADK agent.

## 2. Core Capabilities & Tools
- `get_service_status(service_name: str)`: Checks operational status of a requested platform service.
- *(Add domain-specific FunctionTools or `MCPToolset` integrations here. For Google Workspace, use official Workspace MCP servers or `gwscli` per `standards/GOOGLE_WORKSPACE.md`.)*

## 3. Guardrails & Constraints
- **PII Protection**: `before_model_pii_guardrail` masks emails and phone numbers before LLM inference (`standards/PRIVACY.md`).
- **AppSec**: Treat all LLM outputs as untrusted data before SQL, shell, HTML, or CSV sinks (`standards/SECURITY_APPSEC.md`).
- **Human-in-the-Loop**: Require explicit user confirmation before executing destructive or external mutating actions.

## 4. Evaluation Criteria & Thresholds
- `tool_trajectory_avg_score >= 1.0` (`IN_ORDER`)
- `response_match_score >= 0.7`
- Evalsets stored in `tests/eval/evalsets/*.evalset.json` and configured via `tests/eval/eval_config.json`.

## 5. Deployment Targets
- **Local Playground**: `make playground` (`adk web .`)
- **Containerized (Cloud Run / Zero-Trust VPS)**: Multi-stage non-root `Dockerfile` (`adk api_server`)
- **Managed Google Cloud**: Vertex AI Agent Engine (`adk deploy agent_engine`)
