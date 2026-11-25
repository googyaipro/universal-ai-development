# AI Agent Template (Google GenAI SDK, ADK, MCP)

## Architecture Overview
- **SDK**: `google-genai` (Python >= 2.30.1) or `@google/genai` (TypeScript >= 2.29.1).
- **Recommended Models**: `gemini-3.8-flash` (workhorse for agentic tasks), `gemini-4-argon` (complex deep reasoning).
- **Protocols**: Model Context Protocol (MCP) clients, Tool use with strict JSON schema validation.
- **Google Workspace Access**: Official Google Workspace MCP servers or `gwscli` (direct Workspace REST API calls are prohibited for AI agents; see `standards/GOOGLE_WORKSPACE.md`).

## Getting Started
1. Consult:
   - [standards/GLOBAL.md](../../standards/GLOBAL.md)
   - [standards/PYTHON.md](../../standards/PYTHON.md)
   - [standards/GOOGLE_WORKSPACE.md](../../standards/GOOGLE_WORKSPACE.md)
2. Use environment variables for `GEMINI_API_KEY`.
3. Adhere to Two-Phase Intent and Pre-flight Reconciliation for autonomous agent side-effects.
