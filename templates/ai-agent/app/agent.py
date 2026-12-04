"""Root Google ADK agent definition."""

from __future__ import annotations

from google.adk.agents import Agent
from google.genai import types as genai_types

from .callbacks import before_model_pii_guardrail
from .tools import get_service_status

root_agent = Agent(
    name="assistant_agent",
    model="gemini-3-flash-preview",
    description="General-purpose standardized AI assistant powered by Google ADK.",
    instruction=(
        "You are a helpful, accurate assistant. Always use the appropriate tool when "
        "checking service operational status, stay strictly grounded in tool outputs, "
        "and never fabricate diagnostics."
    ),
    generate_content_config=genai_types.GenerateContentConfig(
        temperature=0.2,
        max_output_tokens=1024,
    ),
    tools=[get_service_status],
    before_model_callback=before_model_pii_guardrail,
)
