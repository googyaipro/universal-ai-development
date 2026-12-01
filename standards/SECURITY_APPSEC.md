# Standard: Application Security (AppSec), Zero-Trust & Supply-Chain Defense

## 1. Excel / CSV Formula Injection (CWE-1236)
Spreadsheet applications (Excel, LibreOffice Calc, Google Sheets) interpret cells starting with `=`, `+`, `-`, `@`, `\t`, or `\r` (including after leading whitespace) as executable formulas.

- **Mandatory Sanitization**: Every cell value written to `.csv`, `.tsv`, or `.xlsx` MUST pass through a neutralization helper (`sanitize_csv_cell()`) before serialization.
- **Unsafe vs. Safe**:
  ```python
  # UNSAFE: raw user input written directly to CSV
  writer.writerow([user.name, user.comment])

  # SAFE: neutralize formula triggers before export
  def sanitize_csv_cell(value: object) -> str:
      text = "" if value is None else str(value)
      stripped = text.lstrip()
      if stripped and stripped[0] in ("=", "+", "-", "@", "\t", "\r"):
          return f"'{text}"
      return text

  writer.writerow([sanitize_csv_cell(user.name), sanitize_csv_cell(user.comment)])
  ```

---

## 2. Prototype Pollution (CWE-1321 — JavaScript / TypeScript)
- **Prohibited**: Dynamic property writes using user-controlled keys (`obj[key] = val`) without filtering `__proto__`, `constructor`, and `prototype`, or mutating `Object.prototype`.
- **Safe Patterns**:
  - Use `Map` or `Object.create(null)` for arbitrary key-value dictionaries.
  - Validate payloads with strict schemas (`Zod` / `Pydantic`) before merging objects.
  - Guard property lookups with `Object.hasOwn(obj, key)` and explicitly reject `"__proto__"`, `"constructor"`, and `"prototype"`.

---

## 3. SQL Injection (CWE-89)
- **Prohibited**: String interpolation (`f"..."`, `+`, `%`, `.format()`, JS template literals `` `...${...}` ``) inside `execute()`, `executemany()`, `query()`, or `.raw()` SQL sinks.
- **Safe Patterns**:
  - Always use parameterized queries / prepared statements (`cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))` or `$1` bindings) or typed ORM/query-builder bindings.
  - Never pass unvalidated LLM-generated SQL directly to a database connection.

---

## 4. Cross-Site Scripting (XSS — CWE-79) & Strict CSP
- **Prohibited DOM/Template Sinks**:
  - React `dangerouslySetInnerHTML`, raw `.innerHTML =`, `.outerHTML =`, `document.write()`, `eval()`, `new Function()`, `javascript:` URLs, and Jinja2 `| safe` on untrusted data.
  - If rich HTML rendering is strictly required, sanitize first with an audited allowlist sanitizer (`DOMPurify.sanitize()` / `nh3`).
- **Strict Content-Security-Policy (CSP)**:
  - Enforce `default-src 'self'`, `object-src 'none'`, `base-uri 'self'`, `frame-ancestors 'none'`, and cryptographic nonces/hashes for scripts.
  - NEVER deploy `script-src *` or `'unsafe-eval'` in production CSP headers.

---

## 5. Command Injection, Unsafe Deserialization, Path Traversal & SSRF
- **Command Injection (CWE-78)**: NEVER use `subprocess.*(..., shell=True)`, `os.system()`, or JS `child_process.exec()` with dynamic strings. Always pass argument arrays (`subprocess.run(["tool", arg], shell=False)`).
- **Unsafe Deserialization (CWE-502)**: NEVER call `pickle.loads()` / `pickle.load()` on untrusted data or `yaml.load()` without `Loader=yaml.SafeLoader` (always prefer `yaml.safe_load()` and JSON).
- **Path Traversal (CWE-22)**: Resolve file paths (`resolved = (BASE_DIR / user_path).resolve()`) and verify `resolved.is_relative_to(BASE_DIR)` before reading or writing.
- **SSRF (CWE-918)**: Validate outbound user-supplied URLs against an explicit domain allowlist, allow `https://` only, and block loopback, link-local metadata (`169.254.169.254`), and private RFC1918 IP ranges.

---

## 6. Zero-Trust Auth & Network Controls
- **CORS Hardening**: NEVER combine `allow_origins=["*"]` with `allow_credentials=True`. List explicit trusted origins.
- **JWT Verification**: NEVER set `verify_signature=False` or allow `algorithms=["none"]`. Always pin asymmetric/HMAC algorithms explicitly and enforce `exp`/`aud`/`iss` claims.
- **No Weak Secrets**: Reject placeholder signing keys (`"secret"`, `"dev"`, `"changeme"`, `"123456"`). Load cryptographically strong secrets from environment variables.
- **Authorization & Rate Limiting**: Verify resource ownership/RBAC on every endpoint (no IDOR) and apply rate limiting on authentication, LLM, and export routes.

---

## 7. Deep PII Hygiene & OWASP LLM01 Sink Isolation
- **Prompt-to-Sink Isolation**: Treat all LLM outputs as untrusted user input. NEVER pass raw model responses directly into SQL queries, shell commands, `eval()`, raw HTML, or unsanitized CSV exports.
- **PII Masking**: Never log raw `email`, `phone_number`, `authorization`, `access_token`, `refresh_token`, `iban`, `cvv`, `passport_number`, or `ssn` values. Redact PII before external LLM calls per `standards/PRIVACY.md`.

---

## 8. Supply-Chain Security, Module Verification & Compatibility
Every newly added software module or container base image MUST pass verification and compatibility gates (`scripts/validate_dependencies.py`):
1. **Explicit Version Pinning**:
   - Python `requirements*.txt`: Every package must specify a version constraint (`==`, `>=`, `~=`, etc.). Wildcards (`==*`) and unpinned VCS URLs (`git+https://...` without `@<commit-sha>` or tag, or plain `http://`) are forbidden.
   - Node `package.json`: `"*"` and `"latest"` dependency ranges are forbidden.
   - Dockerfiles: Base images in `FROM` must pin an explicit version tag (never `:latest` or untagged images, except multi-stage aliases).
2. **Duplicate & Conflict Prevention**: Prevent duplicate package entries in manifests and run `python3 -m pip check` / `npm ls` in CI to catch dependency version conflicts before merge.
3. **Deprecated / Vulnerable Modules**: Replace legacy insecure packages (`pycrypto` -> `cryptography`, deprecated `google-generativeai` -> `google-genai`, `request` -> native `fetch`/`undici`).
4. **CVE Auditing**: Run `pip-audit` (Python) and `npm audit --audit-level=high` (Node) in GitHub Actions (`security.yml`).
