#!/usr/bin/env python3
"""Validate Software Modules, Version Pinning & Dependency Compatibility.

Verifies:
1. Python requirements*.txt files: explicit version constraints, no wildcard pins,
   pinned VCS commits, no duplicate/conflicting declarations, no deprecated/insecure
   packages (e.g. pycrypto, google-generativeai).
2. Node package.json files: no floating '*' or 'latest' versions, no deprecated
   high-risk packages (e.g. request, node-uuid, event-stream).
3. Dockerfiles: explicit version tags on base FROM images (no ':latest' or untagged
   base images; preserves multi-stage stage aliases and 'scratch').
4. Optional '--check-env' flag runs 'python3 -m pip check' to verify active environment
   compatibility.

Supports inline suppression via '# dep-ignore: <reason>'.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import urllib.error
import urllib.request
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
}

DEPRECATED_PYTHON_PACKAGES = {
    "pycrypto": "Deprecated/unmaintained with known CVEs — use 'cryptography'",
    "google-generativeai": "Deprecated legacy SDK — migrate to 'google-genai'",
}

DEPRECATED_NODE_PACKAGES = {
    "request": "Deprecated HTTP client — use native 'fetch' or 'undici'",
    "node-uuid": "Deprecated — use 'uuid'",
    "event-stream": "Historically compromised supply-chain package — avoid",
}

VERSION_CONSTRAINT_PATTERN = re.compile(r"(?:==|>=|<=|~=|!=|<|>)")
REQ_NAME_PATTERN = re.compile(r"^([A-Za-z0-9][A-Za-z0-9._-]*)")


def is_ignored(path: Path) -> bool:
    if path.resolve() == SELF_PATH:
        return True
    return any(part in IGNORE_DIRS for part in path.parts)


def has_dep_ignore(line: str) -> bool:
    return bool(re.search(r"#\s*dep-ignore\s*:", line, re.IGNORECASE))


def normalize_pkg_name(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def scan_requirements(path: Path) -> list[str]:
    violations: list[str] = []
    try:
        lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
    except OSError as err:
        return [f"Unable to read {path}: {err}"]

    seen_packages: dict[str, int] = {}

    for idx, raw_line in enumerate(lines, start=1):
        if has_dep_ignore(raw_line):
            continue
        line = raw_line.split("#", 1)[0].strip()
        if not line or line.startswith(("-r ", "--requirement ", "-c ", "--constraint ", "-e ", "--")):
            continue

        # Handle VCS dependencies (git+https://..., etc.)
        if "://" in line or line.startswith("git+"):
            if line.startswith("http://") or "git+http://" in line:
                violations.append(f"{path}:{idx}: Insecure non-TLS dependency URL '{line}'")
            if "@" not in line.split("://", 1)[-1]:
                violations.append(
                    f"{path}:{idx}: Unpinned VCS dependency '{line}' (pin to @<commit-sha> or tag)"
                )
            continue

        # Strip environment markers (`; python_version ...`) and extras (`[standard]`)
        spec = line.split(";", 1)[0].strip()
        match = REQ_NAME_PATTERN.match(spec)
        if not match:
            continue

        raw_name = match.group(1)
        norm_name = normalize_pkg_name(raw_name)

        if norm_name in DEPRECATED_PYTHON_PACKAGES:
            violations.append(
                f"{path}:{idx}: Deprecated/insecure package '{raw_name}' ({DEPRECATED_PYTHON_PACKAGES[norm_name]})"
            )

        if norm_name in seen_packages:
            violations.append(
                f"{path}:{idx}: Duplicate package declaration '{raw_name}' (already declared on line {seen_packages[norm_name]}) — potential version conflict"
            )
        else:
            seen_packages[norm_name] = idx

        if not VERSION_CONSTRAINT_PATTERN.search(spec):
            violations.append(
                f"{path}:{idx}: Unpinned Python dependency '{raw_name}' (specify explicit version constraint like '>=x.y.z' or '==x.y.z')"
            )
        elif re.search(r"==\s*\*", spec):
            violations.append(f"{path}:{idx}: Wildcard version pin '==*' is forbidden for '{raw_name}'")

    return violations


def scan_package_json(path: Path) -> list[str]:
    violations: list[str] = []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as err:
        return [f"Unable to parse {path}: {err}"]

    if not isinstance(data, dict):
        return [f"{path}: package.json root must be a JSON object"]

    for section in ("dependencies", "devDependencies", "peerDependencies"):
        deps = data.get(section)
        if not isinstance(deps, dict):
            continue
        for pkg, ver in deps.items():
            if pkg in DEPRECATED_NODE_PACKAGES:
                violations.append(
                    f"{path}: Deprecated/high-risk npm package '{pkg}' in {section} ({DEPRECATED_NODE_PACKAGES[pkg]})"
                )
            if isinstance(ver, str):
                cleaned = ver.strip().lower()
                if cleaned in ("*", "latest", ""):
                    violations.append(
                        f"{path}: Floating version '{ver}' for '{pkg}' in {section} is forbidden"
                    )

    return violations


def scan_dockerfile(path: Path) -> list[str]:
    violations: list[str] = []
    try:
        lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
    except OSError as err:
        return [f"Unable to read {path}: {err}"]

    stage_aliases: set[str] = set()
    for idx, line in enumerate(lines, start=1):
        if has_dep_ignore(line):
            continue
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        from_match = re.match(
            r"^FROM\s+(?:--platform=\S+\s+)?([^\s]+)(?:\s+AS\s+([^\s]+))?",
            stripped,
            re.IGNORECASE,
        )
        if not from_match:
            continue

        image = from_match.group(1)
        alias = from_match.group(2)

        if image.lower() == "scratch" or image in stage_aliases or image.startswith("$"):
            if alias:
                stage_aliases.add(alias)
            continue

        if "@sha256:" not in image:
            # Split registry port if present (e.g. localhost:5000/repo:tag)
            last_segment = image.rsplit("/", 1)[-1]
            if ":" not in last_segment:
                violations.append(
                    f"{path}:{idx}: Untagged Docker base image '{image}' (pin an explicit version tag)"
                )
            elif last_segment.endswith(":latest"):
                violations.append(
                    f"{path}:{idx}: Docker base image '{image}' uses ':latest' (pin an explicit version tag)"
                )

        if alias:
            stage_aliases.add(alias)

    return violations


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Validate software modules, dependency pinning, and compatibility."
    )
    parser.add_argument("files", nargs="*", help="Optional specific manifest files to scan")
    parser.add_argument(
        "--root",
        type=Path,
        default=None,
        help="Optional root directory to scan (defaults to repository root)",
    )
    parser.add_argument(
        "--check-env",
        action="store_true",
        help="Run 'python3 -m pip check' to verify active Python environment compatibility",
    )
    parser.add_argument(
        "--check-latest",
        action="store_true",
        help="Query PyPI JSON API to audit declared Python packages against latest releases",
    )
    args = parser.parse_args()

    scan_root = args.root.resolve() if args.root else ROOT
    candidates: list[Path] = []
    if args.files:
        for item in args.files:
            p = Path(item).resolve()
            if p.is_file() and not is_ignored(p):
                candidates.append(p)
    else:
        for p in scan_root.rglob("*"):
            if p.is_file() and not is_ignored(p):
                candidates.append(p)

    violations: list[str] = []
    checked_count = 0

    for path in sorted(candidates):
        name = path.name.lower()
        if name.startswith("requirements") and name.endswith(".txt"):
            checked_count += 1
            violations.extend(scan_requirements(path))
        elif name == "package.json":
            checked_count += 1
            violations.extend(scan_package_json(path))
        elif "dockerfile" in name:
            checked_count += 1
            violations.extend(scan_dockerfile(path))

    if args.check_env:
        result = subprocess.run(
            [sys.executable, "-m", "pip", "check"],
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            violations.append(
                f"Active Python environment dependency conflict ('pip check' failed):\n{result.stdout.strip()} {result.stderr.strip()}".strip()
            )

    if violations:
        print("\n❌ DEPENDENCY & MODULE COMPATIBILITY FAILED:\n", file=sys.stderr)
        for v in violations:
            print(f"  • {v}", file=sys.stderr)
        print(f"\nTotal dependency violations: {len(violations)}", file=sys.stderr)
        return 1

    print(
        f"✅ Dependency & module compatibility check passed ({checked_count} manifest/Docker file(s) checked)."
    )

    if args.check_latest:
        req_files = [
            p
            for p in sorted(candidates)
            if p.name.lower().startswith("requirements") and p.name.lower().endswith(".txt")
        ]
        check_latest_pypi(req_files)

    return 0


def check_latest_pypi(req_files: list[Path]) -> None:
    """Query PyPI JSON API for declared Python requirements and flag major version lag."""
    declared: dict[str, list[str]] = {}
    for req_path in req_files:
        for raw_line in req_path.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = raw_line.split("#", 1)[0].strip()
            if not line or line.startswith(("-", "git+")) or "://" in line:
                continue
            spec = line.split(";", 1)[0].strip()
            match = REQ_NAME_PATTERN.match(spec)
            if match:
                norm = normalize_pkg_name(match.group(1))
                declared.setdefault(norm, [])
                if spec not in declared[norm]:
                    declared[norm].append(spec)

    if not declared:
        print("ℹ️  No Python packages found for --check-latest.")
        return

    print("\n▶ Auditing declared Python packages against PyPI (https://pypi.org):")
    for pkg in sorted(declared):
        specs = ", ".join(declared[pkg])
        url = f"https://pypi.org/pypi/{pkg}/json"
        try:
            with urllib.request.urlopen(url, timeout=8) as resp:
                info = json.loads(resp.read().decode("utf-8"))["info"]
            latest = str(info.get("version", "unknown"))
            req_py = info.get("requires_python") or "any"
            latest_major_match = re.match(r"^(\d+)", latest)
            latest_major = int(latest_major_match.group(1)) if latest_major_match else None

            warn = ""
            if latest_major is not None:
                ver_nums = re.findall(r"(?:==|>=|~=)\s*(\d+)\.", specs)
                if ver_nums and all(int(m) < latest_major for m in ver_nums):
                    warn = f" ⚠️ major version lag (latest major: {latest_major}.x)"

            print(f"  • {pkg}: declared=[{specs}] | latest={latest} | requires_python={req_py}{warn}")
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as err:
            print(f"  • {pkg}: declared=[{specs}] | PyPI lookup failed ({err})")


if __name__ == "__main__":
    sys.exit(main())
