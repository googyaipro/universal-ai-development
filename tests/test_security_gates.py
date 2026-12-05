#!/usr/bin/env python3
"""Automated unit tests for AppSec SAST, PII log scanning, and dependency gates."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import validate_adk  # noqa: E402
import validate_appsec  # noqa: E402
import validate_dependencies  # noqa: E402
import validate_privacy  # noqa: E402


class TestAppSecScanner(unittest.TestCase):
    """Verify positive and negative detection across OWASP & Zero-Trust rules."""

    def _scan_snippet(self, filename: str, content: str) -> list[str]:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / filename
            target.write_text(content, encoding="utf-8")
            return validate_appsec.scan_file(target)

    def test_csv_formula_injection_detected_and_sanitized_passes(self) -> None:
        unsafe = (
            "import csv\n"
            "def export(rows, f):\n"
            "    writer = csv.writer(f)\n"
            "    writer.writerows(rows)\n"
        )
        self.assertTrue(
            any("CSV Formula Injection" in v for v in self._scan_snippet("export.py", unsafe))
        )

        safe = (
            "import csv\n"
            "def sanitize_csv_cell(val):\n"
            "    return val\n"
            "def export(rows, f):\n"
            "    writer = csv.writer(f)\n"
            "    writer.writerows([[sanitize_csv_cell(c) for c in r] for r in rows])\n"
        )
        self.assertEqual(self._scan_snippet("export.py", safe), [])

    def test_prototype_pollution_detected_and_safe_object_passes(self) -> None:
        unsafe = 'const bad = payload["__proto__"];\n'
        self.assertTrue(
            any("Prototype Pollution" in v for v in self._scan_snippet("merge.ts", unsafe))
        )

        safe = "if (Object.hasOwn(payload, key)) { targetMap.set(key, payload[key]); }\n"
        self.assertEqual(self._scan_snippet("merge.ts", safe), [])

    def test_sql_injection_detected_and_parameterized_passes(self) -> None:
        unsafe = 'cursor.execute(f"SELECT * FROM users WHERE id = {uid}")\n'
        self.assertTrue(any("SQL Injection" in v for v in self._scan_snippet("repo.py", unsafe)))

        safe = 'cursor.execute("SELECT * FROM users WHERE id = ?", (uid,))\n'
        self.assertEqual(self._scan_snippet("repo.py", safe), [])

    def test_xss_and_weak_csp_detected_and_suppression_works(self) -> None:
        unsafe_react = '<div dangerouslySetInnerHTML={{ __html: html }} />\n'
        self.assertTrue(any("XSS" in v for v in self._scan_snippet("view.tsx", unsafe_react)))

        unsafe_dom = "el.innerHTML = userInput;\n"
        self.assertTrue(any("XSS" in v for v in self._scan_snippet("dom.js", unsafe_dom)))

        weak_csp = "Content-Security-Policy: default-src 'self'; script-src 'self' 'unsafe-eval'\n"
        self.assertTrue(any("Weak CSP" in v for v in self._scan_snippet("nginx.conf", weak_csp)))

        suppressed = "el.innerHTML = trustedStaticHtml; // appsec-ignore: static sanitized svg\n"
        self.assertEqual(self._scan_snippet("dom.js", suppressed), [])

    def test_command_injection_and_unsafe_deserialization(self) -> None:
        cmdi = 'subprocess.run(cmd, shell=True)\n'
        self.assertTrue(any("Command Injection" in v for v in self._scan_snippet("runner.py", cmdi)))

        unsafe_yaml = "data = yaml.load(raw_text)\n"
        self.assertTrue(any("YAML" in v for v in self._scan_snippet("cfg.py", unsafe_yaml)))

        safe_yaml = "data = yaml.safe_load(raw_text)\n"
        self.assertEqual(self._scan_snippet("cfg.py", safe_yaml), [])

        unsafe_pickle = "obj = pickle.loads(payload)\n"
        self.assertTrue(any("pickle" in v for v in self._scan_snippet("cache.py", unsafe_pickle)))

    def test_zero_trust_cors_jwt_and_weak_secret(self) -> None:
        cors_bad = (
            "app.add_middleware(\n"
            "    CORSMiddleware,\n"
            '    allow_origins=["*"],\n'
            "    allow_credentials=True,\n"
            ")\n"
        )
        self.assertTrue(any("CORS" in v for v in self._scan_snippet("main.py", cors_bad)))

        jwt_bad = 'jwt.decode(tok, key, algorithms=["none"])\n'
        self.assertTrue(any("JWT" in v for v in self._scan_snippet("auth.py", jwt_bad)))

        secret_bad = 'SECRET_KEY = "dev"\n'
        self.assertTrue(any("weak hardcoded" in v for v in self._scan_snippet("settings.py", secret_bad)))


class TestPrivacyLogScanner(unittest.TestCase):
    """Verify enhanced PII & token leak detection in logging calls."""

    def test_pii_and_token_logging_detected_and_masked_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            app_file = tmp_dir / "service.py"
            app_file.write_text(
                'logger.info(f"header={authorization}")\n'
                'print(user.email)\n',
                encoding="utf-8",
            )
            violations = validate_privacy.scan_pii_logs(tmp_dir)
            self.assertEqual(len(violations), 2)

            app_file.write_text(
                'logger.info(f"email={mask_email(user.email)}")\n'
                'logger.info("user authenticated id=%s", user_id)\n',
                encoding="utf-8",
            )
            self.assertEqual(validate_privacy.scan_pii_logs(tmp_dir), [])


class TestDependencyCompatibilityGate(unittest.TestCase):
    """Verify pinning, duplicate conflict, deprecated module, and Docker tag checks."""

    def test_python_requirements_validation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            req = Path(tmp) / "requirements.txt"
            req.write_text(
                "fastapi\n"
                "pycrypto==2.6.1\n"
                "pydantic>=2.10.0\n"
                "Pydantic==2.9.0\n",
                encoding="utf-8",
            )
            violations = validate_dependencies.scan_requirements(req)
            joined = "\n".join(violations)
            self.assertIn("Unpinned Python dependency 'fastapi'", joined)
            self.assertIn("Deprecated/insecure package 'pycrypto'", joined)
            self.assertIn("Duplicate package declaration 'Pydantic'", joined)

            req.write_text(
                "fastapi>=0.115.0\n"
                "pydantic>=2.10.0\n"
                "google-genai>=3.6.1\n",
                encoding="utf-8",
            )
            self.assertEqual(validate_dependencies.scan_requirements(req), [])

    def test_package_json_validation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pkg = Path(tmp) / "package.json"
            pkg.write_text(
                json.dumps(
                    {
                        "name": "sample",
                        "dependencies": {"react": "latest", "request": "^2.88.0"},
                        "devDependencies": {"eslint": "*"},
                    }
                ),
                encoding="utf-8",
            )
            violations = validate_dependencies.scan_package_json(pkg)
            self.assertEqual(len(violations), 3)

            pkg.write_text(
                json.dumps({"name": "sample", "dependencies": {"react": "^19.0.0"}}),
                encoding="utf-8",
            )
            self.assertEqual(validate_dependencies.scan_package_json(pkg), [])

    def test_dockerfile_pinning_and_multistage_aliases(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            df = Path(tmp) / "Dockerfile"
            df.write_text(
                "FROM python:latest AS builder\n"
                "FROM node\n",
                encoding="utf-8",
            )
            violations = validate_dependencies.scan_dockerfile(df)
            self.assertEqual(len(violations), 2)

            df.write_text(
                "FROM python:3.12-slim-bookworm AS builder\n"
                "FROM builder AS runtime\n"
                "USER appuser\n",
                encoding="utf-8",
            )
            self.assertEqual(validate_dependencies.scan_dockerfile(df), [])

    def test_cli_exit_codes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            (tmp_dir / "requirements.txt").write_text("google-generativeai>=0.8.0\n", encoding="utf-8")
            res = subprocess.run(
                [sys.executable, str(SCRIPTS_DIR / "validate_dependencies.py"), "--root", str(tmp_dir)],
                capture_output=True,
                text=True,
            )
            self.assertEqual(res.returncode, 1)
            self.assertIn("google-generativeai", res.stderr)


class TestAdkValidationGate(unittest.TestCase):
    """Verify Google ADK project structure, eval schema, and anti-pattern checks."""

    def test_template_ai_agent_passes_adk_validation(self) -> None:
        adk_template = ROOT / "templates" / "ai-agent"
        self.assertEqual(validate_adk.validate_adk_project(adk_template), [])

    def test_missing_design_spec_and_bad_imports_fail(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            app_dir = tmp_dir / "app"
            app_dir.mkdir(parents=True)
            (app_dir / "__init__.py").write_text("from . import agent\n", encoding="utf-8")
            (app_dir / "agent.py").write_text(
                "from google.adk.tools import load_web_page\n"
                "from google.adk.agents import Agent\n"
                'root_agent = Agent(name="a", model="gemini-1.5-flash")\n',
                encoding="utf-8",
            )
            eval_dir = tmp_dir / "tests" / "eval" / "evalsets"
            eval_dir.mkdir(parents=True)
            (tmp_dir / "tests" / "eval" / "eval_config.json").write_text(
                json.dumps({"criteria": {"tool_trajectory_avg_score": 1.0}}),
                encoding="utf-8",
            )
            (eval_dir / "smoke.evalset.json").write_text(
                json.dumps({"eval_set_id": "s", "eval_cases": []}),
                encoding="utf-8",
            )

            errors = validate_adk.validate_adk_project(tmp_dir)
            joined = "\n".join(errors)
            self.assertIn("DESIGN_SPEC.md", joined)
            self.assertIn("Wrong ADK tool import", joined)
            self.assertIn("Deprecated Gemini 1.5/2.0 model", joined)


class TestGitignoreAwareSecurityScan(unittest.TestCase):
    """Verify security_check.py ignores gitignored local .env but catches force-staged .env."""

    def test_gitignored_env_allowed_and_force_staged_env_blocked(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            subprocess.run(["git", "init", "-q", str(tmp_dir)], check=True)
            (tmp_dir / ".gitignore").write_text(".env\n.adk/\n", encoding="utf-8")
            (tmp_dir / ".env").write_text("LOCAL_TEST_KEY=safe_local_only\n", encoding="utf-8")

            res_clean = subprocess.run(
                [sys.executable, str(SCRIPTS_DIR / "security_check.py"), "--root", str(tmp_dir)],
                capture_output=True,
                text=True,
            )
            self.assertEqual(res_clean.returncode, 0, res_clean.stderr)

            subprocess.run(["git", "-C", str(tmp_dir), "add", "-f", ".env"], check=True)
            res_staged = subprocess.run(
                [sys.executable, str(SCRIPTS_DIR / "security_check.py"), "--root", str(tmp_dir)],
                capture_output=True,
                text=True,
            )
            self.assertEqual(res_staged.returncode, 1)
            self.assertIn("Forbidden environment file '.env'", res_staged.stderr)


if __name__ == "__main__":
    unittest.main()
