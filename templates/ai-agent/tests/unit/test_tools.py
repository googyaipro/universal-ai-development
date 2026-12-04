"""Unit tests for ADK template tools and PII guardrail helpers."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parents[2]
if str(APP_ROOT) not in sys.path:
    sys.path.insert(0, str(APP_ROOT))

from app.callbacks import redact_pii_text  # noqa: E402
from app.tools import get_service_status  # noqa: E402


class TestAdkTemplateHelpers(unittest.TestCase):
    """Verify deterministic tool and callback logic without network calls."""

    def test_get_service_status_operational(self) -> None:
        result = get_service_status("  Billing ")
        self.assertEqual(result["status"], "operational")
        self.assertEqual(result["service"], "billing")

    def test_get_service_status_empty(self) -> None:
        result = get_service_status("   ")
        self.assertEqual(result["status"], "error")

    def test_redact_pii_text_masks_email_and_phone(self) -> None:
        raw = "Contact user@example.com or +1 (555) 123-4567 ASAP."
        cleaned = redact_pii_text(raw)
        self.assertNotIn("user@example.com", cleaned)
        self.assertNotIn("123-4567", cleaned)
        self.assertIn("[REDACTED_EMAIL]", cleaned)
        self.assertIn("[REDACTED_PHONE]", cleaned)


if __name__ == "__main__":
    unittest.main()
