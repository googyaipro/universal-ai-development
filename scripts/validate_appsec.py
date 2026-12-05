#!/usr/bin/env python3
"""Automated Application Security (AppSec & OWASP) SAST Scanner.

Detects high-risk vulnerability patterns across Python, JS/TS, HTML, and templates:
1. SQL Injection (CWE-89): interpolated strings inside SQL execution sinks.
2. XSS (CWE-79) & Weak CSP: dangerouslySetInnerHTML, innerHTML, document.write,
   javascript: URIs, Jinja | safe, unsafe-eval / wildcard script-src CSP.
3. Prototype Pollution (CWE-1321): unguarded __proto__ / constructor.prototype access.
4. Command Injection & Unsafe Deserialization (CWE-78 / CWE-502): shell=True,
   os.system, eval, Python exec, new Function, pickle.load(s), yaml.load without SafeLoader.
5. Excel / CSV Formula Injection (CWE-1236): CSV/XLSX writers without sanitization helper.
6. Zero-Trust Violations: wildcard CORS with credentials, JWT none/unverified,
   weak hardcoded secrets.

Supports inline suppression via '# appsec-ignore: <reason>' or '// appsec-ignore: <reason>'.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SELF_PATH = Path(__file__).resolve()

SCAN_EXTENSIONS = {
    ".py",
    ".ts",
    ".tsx",
    ".js",
    ".jsx",
    ".html",
    ".vue",
    ".svelte",
    ".j2",
    ".jinja",
    ".conf",
}
PY_EXTENSIONS = {".py"}
JS_EXTENSIONS = {".ts", ".tsx", ".js", ".jsx", ".vue", ".svelte"}
HTML_TEMPLATE_EXTENSIONS = {".html", ".j2", ".jinja", ".vue", ".svelte"}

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

SQL_KEYWORDS = r"(?:SELECT|INSERT|UPDATE|DELETE|DROP|ALTER|CREATE)\b"

SQLI_PATTERNS = [
    (
        re.compile(
            rf"\.(?:execute|executemany|raw|query)\s*\(\s*f[\"'][^\"']*{SQL_KEYWORDS}",
            re.IGNORECASE,
        ),
        "Potential SQL Injection (f-string inside SQL sink)",
    ),
    (
        re.compile(
            rf"\.(?:execute|executemany|raw|query)\s*\(\s*[\"'][^\"']*{SQL_KEYWORDS}[^\"']*[\"']\s*(?:\+|%|\.format\s*\()",
            re.IGNORECASE,
        ),
        "Potential SQL Injection (string concatenation/format inside SQL sink)",
    ),
    (
        re.compile(
            rf"\.(?:execute|query|raw)\s*\(\s*`[^`]*{SQL_KEYWORDS}[^`]*\$\{{",
            re.IGNORECASE,
        ),
        "Potential SQL Injection (JS template literal interpolation inside SQL sink)",
    ),
]

XSS_CSP_PATTERNS = [
    (re.compile(r"\bdangerouslySetInnerHTML\b"), "Potential XSS (dangerouslySetInnerHTML)"),
    (re.compile(r"\.(?:innerHTML|outerHTML)\s*="), "Potential XSS (direct innerHTML/outerHTML assignment)"),
    (re.compile(r"\bdocument\.write\s*\("), "Potential XSS (document.write)"),
    (re.compile(r"['\"`]javascript:"), "Potential XSS (javascript: URI scheme)"),
    (re.compile(r"\|\s*safe\b"), "Potential XSS (Jinja2 '| safe' filter bypasses autoescaping)"),
    (
        re.compile(r"Content-Security-Policy[^\n]*unsafe-eval", re.IGNORECASE),
        "Weak CSP ('unsafe-eval' weakens XSS protection)",
    ),
    (
        re.compile(r"Content-Security-Policy[^\n]*script-src[^;\n]*\*", re.IGNORECASE),
        "Weak CSP (wildcard '*' in script-src)",
    ),
]

PROTO_POLLUTION_PATTERNS = [
    (re.compile(r"\b__proto__\b"), "Potential Prototype Pollution (__proto__ reference)"),
    (
        re.compile(r"\bconstructor\s*\[\s*['\"]prototype['\"]\s*\]|\.constructor\.prototype\b"),
        "Potential Prototype Pollution (constructor.prototype access)",
    ),
]

CMDI_DESERIAL_PATTERNS_COMMON = [
    (re.compile(r"\beval\s*\("), "Unsafe dynamic code execution (eval)"),
    (re.compile(r"\bnew\s+Function\s*\("), "Unsafe dynamic code execution (new Function)"),
]

CMDI_DESERIAL_PATTERNS_PY = [
    (re.compile(r"\bshell\s*=\s*True\b"), "Command Injection risk (subprocess shell=True)"),
    (re.compile(r"\bos\.system\s*\("), "Command Injection risk (os.system)"),
    (re.compile(r"(?<!\.)\bexec\s*\("), "Unsafe dynamic code execution (Python exec)"),
    (re.compile(r"\bpickle\.loads?\s*\("), "Unsafe deserialization (pickle.load/loads)"),
    (
        re.compile(r"\byaml\.load\s*\((?![^\n]*(?:SafeLoader|BaseLoader))"),
        "Unsafe YAML deserialization (use yaml.safe_load instead of yaml.load)",
    ),
]

CMDI_DESERIAL_PATTERNS_JS = [
    (
        re.compile(r"\bchild_process[^\n]*\bexec\s*\(\s*`[^`]*\$\{"),
        "Command Injection risk (child_process.exec with interpolated template literal)",
    ),
]

ZERO_TRUST_LINE_PATTERNS = [
    (
        re.compile(r"verify_signature['\"]?\s*[:=]\s*False\b"),
        "Zero-Trust violation (JWT signature verification disabled)",
    ),
    (
        re.compile(r"algorithms\s*=\s*\[\s*['\"]none['\"]", re.IGNORECASE),
        "Zero-Trust violation (JWT 'none' algorithm allowed)",
    ),
    (
        re.compile(
            r"\b(?:SECRET_KEY|JWT_SECRET|API_SECRET)\s*=\s*['\"](?:secret|dev|test|changeme|123456|password|default)['\"]",
            re.IGNORECASE,
        ),
        "Zero-Trust violation (weak hardcoded signing secret)",
    ),
]

CSV_SINK_PATTERN = re.compile(r"\b(?:csv\.writer|csv\.DictWriter)\b|\.to_csv\s*\(|\bopenpyxl\b")
CSV_SANITIZER_HINT = re.compile(r"(?:sanitize_csv|escape_csv|safe_csv|neutralize_csv)", re.IGNORECASE)


def is_ignored(path: Path) -> bool:
    if path.resolve() == SELF_PATH:
        return True
    name = path.name.lower()
    if name.startswith("test_") or ".test." in name or ".spec." in name:
        return True
    return any(part in IGNORE_DIRS for part in path.parts)


def has_inline_suppression(line: str) -> bool:
    return bool(re.search(r"(?:#|//|<!--)\s*appsec-ignore\s*:", line, re.IGNORECASE))


def scan_file(path: Path) -> list[str]:
    violations: list[str] = []
    suffix = path.suffix.lower()
    if suffix not in SCAN_EXTENSIONS:
        return violations

    try:
        content = path.read_text(encoding="utf-8", errors="ignore")
    except OSError as err:
        return [f"Unable to read {path}: {err}"]

    lines = content.splitlines()
    has_appsec_file_ignore = any(has_inline_suppression(l) for l in lines[:5])

    for idx, line in enumerate(lines, start=1):
        if has_inline_suppression(line):
            continue

        # 1. SQL Injection
        if suffix in PY_EXTENSIONS or suffix in JS_EXTENSIONS:
            for pattern, desc in SQLI_PATTERNS:
                if pattern.search(line):
                    violations.append(f"{path}:{idx}: {desc}")

        # 2. XSS & Weak CSP
        if suffix in PY_EXTENSIONS or suffix in JS_EXTENSIONS or suffix in HTML_TEMPLATE_EXTENSIONS or suffix == ".conf":
            for pattern, desc in XSS_CSP_PATTERNS:
                if pattern.search(line):
                    if desc.startswith("Potential XSS (Jinja2") and suffix not in HTML_TEMPLATE_EXTENSIONS:
                        continue
                    violations.append(f"{path}:{idx}: {desc}")

        # 3. Prototype Pollution (JS/TS only)
        if suffix in JS_EXTENSIONS:
            for pattern, desc in PROTO_POLLUTION_PATTERNS:
                if pattern.search(line):
                    violations.append(f"{path}:{idx}: {desc}")

        # 4. Command Injection & Unsafe Deserialization
        if suffix in PY_EXTENSIONS or suffix in JS_EXTENSIONS:
            for pattern, desc in CMDI_DESERIAL_PATTERNS_COMMON:
                if pattern.search(line):
                    violations.append(f"{path}:{idx}: {desc}")
        if suffix in PY_EXTENSIONS:
            for pattern, desc in CMDI_DESERIAL_PATTERNS_PY:
                if pattern.search(line):
                    violations.append(f"{path}:{idx}: {desc}")
        if suffix in JS_EXTENSIONS:
            for pattern, desc in CMDI_DESERIAL_PATTERNS_JS:
                if pattern.search(line):
                    violations.append(f"{path}:{idx}: {desc}")

        # 5. Zero-Trust line violations
        if suffix in PY_EXTENSIONS or suffix in JS_EXTENSIONS:
            for pattern, desc in ZERO_TRUST_LINE_PATTERNS:
                if pattern.search(line):
                    violations.append(f"{path}:{idx}: {desc}")

    # 6. File-level Excel / CSV Formula Injection check
    if suffix in PY_EXTENSIONS and not has_appsec_file_ignore:
        for idx, line in enumerate(lines, start=1):
            if has_inline_suppression(line):
                continue
            if CSV_SINK_PATTERN.search(line) and not CSV_SANITIZER_HINT.search(content):
                violations.append(
                    f"{path}:{idx}: Potential Excel/CSV Formula Injection (missing sanitize_csv_cell / escape_csv helper)"
                )
                break

    # 7. File-level Zero-Trust CORS wildcard + credentials check
    if (suffix in PY_EXTENSIONS or suffix in JS_EXTENSIONS) and not has_appsec_file_ignore:
        if re.search(r"allow_origins\s*=\s*\[\s*['\"]\*['\"]\s*\]", content) and re.search(
            r"allow_credentials\s*=\s*True", content
        ):
            violations.append(
                f"{path}: Zero-Trust violation (CORS allow_origins=['*'] combined with allow_credentials=True)"
            )

    return violations


def collect_repo_files(root_dir: Path) -> list[Path]:
    """Enumerate tracked, staged, and non-ignored files in Git repos; fallback to rglob."""
    if (root_dir / ".git").exists():
        result = subprocess.run(
            ["git", "-C", str(root_dir), "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
            capture_output=True,
        )
        if result.returncode == 0:
            files: list[Path] = []
            for raw_rel in result.stdout.split(b"\x00"):
                if not raw_rel:
                    continue
                candidate = root_dir / raw_rel.decode("utf-8", errors="ignore")
                if candidate.is_file():
                    files.append(candidate)
            return files
    return [p for p in root_dir.rglob("*") if p.is_file()]


def main() -> int:
    parser = argparse.ArgumentParser(description="Scan codebase for AppSec & OWASP vulnerabilities.")
    parser.add_argument("files", nargs="*", help="Optional specific files to scan")
    args = parser.parse_args()

    files_to_scan: list[Path] = []
    if args.files:
        for item in args.files:
            p = Path(item).resolve()
            if p.is_file() and not is_ignored(p):
                files_to_scan.append(p)
    else:
        for p in collect_repo_files(ROOT):
            if not is_ignored(p):
                files_to_scan.append(p)

    all_violations: list[str] = []
    for file_path in sorted(files_to_scan):
        all_violations.extend(scan_file(file_path))

    if all_violations:
        print("\n❌ APPSEC VULNERABILITIES DETECTED:\n", file=sys.stderr)
        for v in all_violations:
            print(f"  • {v}", file=sys.stderr)
        print(f"\nTotal AppSec violations: {len(all_violations)}", file=sys.stderr)
        return 1

    print("✅ AppSec scan passed. No OWASP/Zero-Trust vulnerability patterns detected.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
