"""ADK safety and Privacy-by-Design guardrail callbacks."""

from __future__ import annotations

import re
from typing import Any

EMAIL_PATTERN = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
PHONE_PATTERN = re.compile(r"\+?\d[\d\s\-().]{7,}\d")


def redact_pii_text(text: str) -> str:
    """Mask direct PII (emails and phone numbers) before external LLM calls."""
    redacted = EMAIL_PATTERN.sub("[REDACTED_EMAIL]", text)
    redacted = PHONE_PATTERN.sub("[REDACTED_PHONE]", redacted)
    return redacted


def before_model_pii_guardrail(
    callback_context: Any,
    llm_request: Any,
) -> None:
    """ADK before_model_callback that redacts direct PII from outgoing LLM contents."""
    del callback_context  # unused context reference
    contents = getattr(llm_request, "contents", None)
    if not contents:
        return
    for content in contents:
        parts = getattr(content, "parts", None) or []
        for part in parts:
            text = getattr(part, "text", None)
            if isinstance(text, str) and text:
                part.text = redact_pii_text(text)
