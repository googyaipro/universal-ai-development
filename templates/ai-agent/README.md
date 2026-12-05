# ADK AI Agent Blueprint (Google Agent Development Kit)

Production-ready Google ADK agent blueprint integrated with the **Universal AI Development Standard** (`DESIGN_SPEC.md`, Privacy-by-Design PII guardrails, AppSec gates, and `adk eval` evaluation harness).

## Architecture Overview
- **Framework**: Google ADK (`google-adk>=2.16.0`) + Google GenAI SDK (`google-genai>=3.7.0`).
- **Default Model**: `gemini-3-flash-preview` (preserved across modifications unless explicitly requested).
- **Guardrails**: `before_model_pii_guardrail` masks emails & phones prior to LLM inference (`app/callbacks.py`).
- **Workspace Integrations**: Use `MCPToolset` (Google Workspace MCP servers) or `gwscli` per `standards/GOOGLE_WORKSPACE.md`.

## Quick Start (Local)
```bash
cp .env.example .env
# Set GOOGLE_API_KEY (or GOOGLE_GENAI_USE_VERTEXAI=TRUE + GCP settings)

make install
make playground   # Launches interactive ADK Web UI (adk web .)
```

## Testing & Evaluation
```bash
# 1. Deterministic unit tests
make test

# 2. Behavioral agent evaluation (tool trajectory + grounded response)
make eval

# 3. Full framework quality, AppSec & ADK gates
make validate
```

## Deployment Targets (Requires Explicit Human Approval)

### 1. Docker / Cloud Run / Zero-Trust VPS
```bash
docker build -t adk-agent:v1 .
docker run --rm -p 8080:8080 --env-file .env adk-agent:v1
```
Or deploy to Cloud Run:
```bash
adk deploy cloud_run --project=YOUR_GCP_PROJECT --region=us-central1 ./app
```

### 2. Vertex AI Agent Engine
```bash
adk deploy agent_engine --project=YOUR_GCP_PROJECT --region=us-central1 ./app
```
