#!/usr/bin/env python3
"""Validate Google ADK (Agent Development Kit) architecture and eval compliance.

Verifies (when the 'adk' profile is active):
1. DESIGN_SPEC.md exists at project root.
2. Agent package exports `root_agent` in `<pkg>/agent.py` and `<pkg>/__init__.py`
   imports `agent`.
3. tests/eval/eval_config.json and tests/eval/evalsets/*.json exist and conform to
   required ADK eval schemas.
4. No known ADK pitfalls in Python source files:
   - Module-level import of `load_web_page` (`from google.adk.tools import load_web_page`).
   - Deprecated Gemini 1.5 / 2.0 model names in agent definitions.

Supports inline suppression via '# adk-ignore: <reason>'.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SELF_PATH = Path(__file__).resolve()

IGNORE_DIRS = {
    ".git",
    ".idea",
    ".vscode",
    "node_modules",
    "__pycache__",
    ".pytest_cache",
    ".ruff_cache",
    ".mypy_cache",
    "dist",
    "build",
    ".venv",
    "venv",
    "tests",
}

WRONG_LOAD_WEB_PAGE_IMPORT = re.compile(
    r"^\s*from\s+google\.adk\.tools\s+import\s+[^\n]*\bload_web_page\b"
)
DEPRECATED_MODEL_PATTERN = re.compile(
    r"""\bmodel\s*=\s*["']gemini-(?:1\.5|2\.0)-""", re.IGNORECASE
)


def is_ignored(path: Path) -> bool:
    if path.resolve() == SELF_PATH:
        return True
    if path.name.lower().startswith("test_"):
        return True
    return any(part in IGNORE_DIRS for part in path.parts)


def has_adk_ignore(line: str) -> bool:
    return bool(re.search(r"#\s*adk-ignore\s*:", line, re.IGNORECASE))


def validate_adk_project(project_root: Path) -> list[str]:
    errors: list[str] = []

    # 1. DESIGN_SPEC.md check
    design_spec = project_root / "DESIGN_SPEC.md"
    if not design_spec.is_file():
        errors.append(
            f"Missing required 'DESIGN_SPEC.md' at {project_root} (required by standards/ADK.md)."
        )

    # 2. Agent discovery (agent.py with root_agent + __init__.py importing agent)
    agent_files = [
        p
        for p in project_root.rglob("agent.py")
        if p.is_file() and not is_ignored(p)
    ]
    if not agent_files:
        errors.append(
            f"No ADK 'agent.py' found under {project_root} (expected e.g. app/agent.py defining root_agent)."
        )
    else:
        found_root_agent = False
        for agent_file in agent_files:
            content = agent_file.read_text(encoding="utf-8", errors="ignore")
            if re.search(r"^\s*root_agent\s*=", content, re.MULTILINE):
                found_root_agent = True
                init_file = agent_file.parent / "__init__.py"
                if not init_file.is_file():
                    errors.append(
                        f"Missing '{init_file}' next to '{agent_file}' (ADK requires 'from . import agent')."
                    )
                else:
                    init_text = init_file.read_text(encoding="utf-8", errors="ignore")
                    if "agent" not in init_text:
                        errors.append(
                            f"'{init_file}' does not expose 'agent' (add 'from . import agent')."
                        )
        if not found_root_agent:
            errors.append(
                "No 'root_agent = ...' definition found in any discovered agent.py file."
            )

    # 3. Eval configuration & evalsets validation
    eval_config = project_root / "tests" / "eval" / "eval_config.json"
    if not eval_config.is_file():
        errors.append(
            f"Missing ADK evaluation config: {eval_config} (required by standards/ADK.md)."
        )
    else:
        try:
            cfg = json.loads(eval_config.read_text(encoding="utf-8"))
            if not isinstance(cfg, dict) or not isinstance(cfg.get("criteria"), dict) or not cfg["criteria"]:
                errors.append(f"'{eval_config}' must define a non-empty 'criteria' JSON object.")
        except (OSError, json.JSONDecodeError) as err:
            errors.append(f"Invalid JSON in '{eval_config}': {err}")

    evalsets_dir = project_root / "tests" / "eval" / "evalsets"
    evalset_files = sorted(evalsets_dir.glob("*.json")) if evalsets_dir.is_dir() else []
    if not evalset_files:
        errors.append(
            f"No evalset JSON files found in '{evalsets_dir}' (add at least one *.evalset.json)."
        )
    else:
        for es_file in evalset_files:
            try:
                es_data = json.loads(es_file.read_text(encoding="utf-8"))
                if not isinstance(es_data, dict):
                    errors.append(f"Evalset '{es_file}' root must be a JSON object.")
                    continue
                if not es_data.get("eval_set_id") or not isinstance(es_data.get("eval_cases"), list):
                    errors.append(
                        f"Evalset '{es_file}' must define 'eval_set_id' and an 'eval_cases' list."
                    )
            except (OSError, json.JSONDecodeError) as err:
                errors.append(f"Invalid JSON in evalset '{es_file}': {err}")

    # 4. Python source anti-pattern scan
    for py_file in sorted(project_root.rglob("*.py")):
        if not py_file.is_file() or is_ignored(py_file):
            continue
        try:
            lines = py_file.read_text(encoding="utf-8", errors="ignore").splitlines()
        except OSError:
            continue
        for idx, line in enumerate(lines, start=1):
            if has_adk_ignore(line):
                continue
            if WRONG_LOAD_WEB_PAGE_IMPORT.search(line):
                errors.append(
                    f"{py_file}:{idx}: Wrong ADK tool import (use 'from google.adk.tools.load_web_page import load_web_page')"
                )
            if DEPRECATED_MODEL_PATTERN.search(line):
                errors.append(
                    f"{py_file}:{idx}: Deprecated Gemini 1.5/2.0 model in ADK agent (prefer Gemini 3 series or add '# adk-ignore: <reason>')"
                )

    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate Google ADK project structure & evals.")
    parser.add_argument(
        "--root",
        type=Path,
        default=ROOT,
        help="Target ADK project root directory",
    )
    args = parser.parse_args()

    errors = validate_adk_project(args.root.resolve())
    if errors:
        print("\n❌ ADK VALIDATION FAILED\n", file=sys.stderr)
        for err in errors:
            print(f"  • ERROR: {err}", file=sys.stderr)
        print(f"\nTotal ADK errors: {len(errors)}", file=sys.stderr)
        return 1

    print("✅ ADK architecture, guardrails & eval config check passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
