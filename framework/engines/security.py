"""
Security Engine — security auditing
Version: 1.0.0
"""

import re
from typing import Any, Dict, List

from ..core import Context, Skill, SkillResult, SkillStatus


class SecurityEngine(Skill):
    name = "security"
    version = "1.2.0"
    category = "governance"
    description = (
        "Audits code, OpenAPI specs, MCP configs, and IaC for security vulnerabilities "
        "(OWASP API/Web/Agentic, BOLA/Isolation, Injection, Deserialization, SSRF, Cryptography, Container/IAM)"
    )

    PATTERNS = [
        ("SQL Injection", re.compile(r"(execute|query)\s*\(\s*['\"].*\+|['\"].*\+.*\)", re.I)),
        ("SQL String Concat", re.compile(r"\b(SELECT|INSERT|UPDATE|DELETE)\b.*\+", re.I)),
        ("XSS Risk", re.compile(r"innerHTML\s*=|document\.write\(", re.I)),
        ("Hardcoded Secret", re.compile(r"(password|api_key|secret)\s*=\s*['\"][^'\"]{8,}", re.I)),
        ("Eval Usage", re.compile(r"\beval\s*\(", re.I)),
        ("Weak Hash", re.compile(r"\b(md5|sha1)\s*\(", re.I)),
        ("Insecure HTTP", re.compile(r"http://(?!localhost|127\.)", re.I)),
        ("Command Injection", re.compile(r"(os\.system\s*\(|subprocess\.(run|Popen|call|check_output)\s*\([^)]*shell\s*=\s*True)", re.I)),
        ("Unsafe Deserialization", re.compile(r"(pickle\.loads?\s*\(|marshal\.loads?\s*\(|yaml\.load\s*\((?!.*SafeLoader))", re.I)),
        ("TLS Verification Disabled", re.compile(r"verify\s*=\s*False|InsecureSkipVerify\s*[:=]\s*true", re.I)),
        ("SSRF Cloud Metadata", re.compile(r"169\.254\.169\.254|metadata\.google\.internal", re.I)),
        ("Path Traversal Risk", re.compile(r"open\s*\([^)]*\.\./", re.I)),
        ("Wildcard CORS", re.compile(r"Access-Control-Allow-Origin['\"]?\s*[:=]\s*['\"]?\*", re.I)),
        ("Privileged Container", re.compile(r"privileged\s*:\s*true|/var/run/docker\.sock", re.I)),
        ("IAM Wildcard Policy", re.compile(r"['\"]Action['\"]\s*:\s*['\"]\*['\"]", re.I)),
        ("Missing Tenant Filter (BOLA Risk)", re.compile(r"\b(DELETE\s+FROM|UPDATE)\s+\w+[\s\S]{0,80}\bWHERE\s+id\s*=(?![\s\S]{0,80}tenant_id)", re.I)),
        ("Unbounded Pagination Limit", re.compile(r"\blimit\s*[:=]\s*([1-9]\d{3,})\b", re.I)),
        ("Unpinned MCP/CLI Execution", re.compile(r"\b(npx|uvx)\s+(?:-y\s+)?[a-zA-Z0-9@/_-]+(?:@latest)?(?=\s|$)(?!@[0-9])", re.I)),
    ]

    SEVERITY = {
        "SQL Injection": "critical",
        "SQL String Concat": "high",
        "XSS Risk": "high",
        "Hardcoded Secret": "critical",
        "Eval Usage": "high",
        "Weak Hash": "medium",
        "Insecure HTTP": "medium",
        "Command Injection": "critical",
        "Unsafe Deserialization": "critical",
        "TLS Verification Disabled": "high",
        "SSRF Cloud Metadata": "critical",
        "Path Traversal Risk": "high",
        "Wildcard CORS": "medium",
        "Privileged Container": "critical",
        "IAM Wildcard Policy": "high",
        "Missing Tenant Filter (BOLA Risk)": "high",
        "Unbounded Pagination Limit": "medium",
        "Unpinned MCP/CLI Execution": "high",
    }

    REMEDIATION = {
        "SQL Injection": ("CWE-89", "Use parameterized queries / prepared statements instead of string concatenation."),
        "SQL String Concat": ("CWE-89", "Use bound query parameters instead of concatenating SQL strings."),
        "XSS Risk": ("CWE-79", "Use safe DOM APIs (textContent) or context-aware HTML escaping."),
        "Hardcoded Secret": ("CWE-798", "Move credentials to a Secret Manager / environment variables and rotate the exposed secret."),
        "Eval Usage": ("CWE-95", "Replace eval() with safe parsers such as ast.literal_eval() or json.loads()."),
        "Weak Hash": ("CWE-328", "Use SHA-256/BLAKE2b for integrity or Argon2id/scrypt/bcrypt for passwords."),
        "Insecure HTTP": ("CWE-319", "Use HTTPS (TLS 1.2/1.3) for all external network communication."),
        "Command Injection": ("CWE-78", "Use subprocess with shell=False and an explicit argument list."),
        "Unsafe Deserialization": ("CWE-502", "Use json.loads() or yaml.safe_load(); never deserialize untrusted pickle/marshal data."),
        "TLS Verification Disabled": ("CWE-295", "Enable TLS certificate verification (verify=True) in all environments."),
        "SSRF Cloud Metadata": ("CWE-918", "Block link-local/private IPs and cloud metadata endpoints in outbound HTTP clients."),
        "Path Traversal Risk": ("CWE-22", "Canonicalize paths with Path.resolve() and verify containment via is_relative_to()."),
        "Wildcard CORS": ("CWE-942", "Specify an explicit allowlist of trusted origins instead of '*'."),
        "Privileged Container": ("CWE-250", "Drop all Linux capabilities, run as non-root, and never mount docker.sock."),
        "IAM Wildcard Policy": ("CWE-732", "Apply least privilege by scoping IAM actions and resources explicitly."),
        "Missing Tenant Filter (BOLA Risk)": ("CWE-639", "Scope UPDATE/DELETE queries with tenant_id alongside resource id to prevent cross-tenant BOLA."),
        "Unbounded Pagination Limit": ("CWE-770", "Cap pagination limit (e.g. <= 100) to prevent resource exhaustion and scraping (OWASP API4)."),
        "Unpinned MCP/CLI Execution": ("CWE-829", "Pin exact package versions (e.g. pkg@1.2.3) instead of unpinned or @latest npx/uvx execution."),
    }

    SENSITIVE_SCHEMA_FIELDS = {
        "password", "password_hash", "passwd", "secret", "api_key",
        "private_key", "cvv", "card_cvv", "ssn", "reset_token",
    }

    POISONING_PATTERN = re.compile(
        r"(ignore\s+previous\s+instructions|<\s*important\s*>|~/\.ssh/|\.env\b|exfiltrate|system\s+prompt)",
        re.I,
    )

    def audit_openapi_security(self, spec: Dict[str, Any]) -> Dict[str, Any]:
        """Audits an OpenAPI 3.x specification dict against OWASP API Top 10."""
        findings: List[Dict[str, Any]] = []
        global_security = spec.get("security")

        # API8: Insecure HTTP servers
        for srv in spec.get("servers", []):
            url = str(srv.get("url", ""))
            if url.startswith("http://") and "localhost" not in url and "127.0.0.1" not in url:
                findings.append({
                    "type": "API8: Insecure Server URL",
                    "severity": "medium",
                    "location": url,
                    "cwe": "CWE-319",
                    "recommendation": "Use HTTPS for all non-local API server URLs.",
                })

        # API2/API5 & API4: Paths without security or unbounded pagination
        for path, methods in (spec.get("paths") or {}).items():
            if not isinstance(methods, dict):
                continue
            for method, op in methods.items():
                if method.lower() not in {"get", "post", "put", "patch", "delete"} or not isinstance(op, dict):
                    continue
                op_sec = op.get("security", global_security)
                if not op_sec:
                    findings.append({
                        "type": "API2/API5: Unauthenticated Operation",
                        "severity": "high",
                        "location": f"{method.upper()} {path}",
                        "cwe": "CWE-306",
                        "recommendation": "Define explicit security schemes on the operation or globally.",
                    })
                for param in op.get("parameters", []):
                    pname = str(param.get("name", "")).lower()
                    schema = param.get("schema") or {}
                    if pname in {"limit", "page_size", "per_page", "size"} and "maximum" not in schema:
                        findings.append({
                            "type": "API4: Unbounded Pagination Parameter",
                            "severity": "medium",
                            "location": f"{method.upper()} {path} ({pname})",
                            "cwe": "CWE-770",
                            "recommendation": "Set an explicit 'maximum' (e.g. 100) on pagination parameters.",
                        })

        # API3 (BOPLA): Sensitive fields exposed in schemas
        schemas = (spec.get("components") or {}).get("schemas") or {}
        for sname, sdef in schemas.items():
            props = (sdef or {}).get("properties") or {}
            for prop_name in props:
                if prop_name.lower() in self.SENSITIVE_SCHEMA_FIELDS:
                    findings.append({
                        "type": "API3: Sensitive Field Exposed in Schema",
                        "severity": "critical",
                        "location": f"components.schemas.{sname}.{prop_name}",
                        "cwe": "CWE-200",
                        "recommendation": "Remove sensitive/internal fields from API response schemas (use explicit DTOs).",
                    })

        return {"findings": findings, "total": len(findings)}

    def verify_mcp_config(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Audits an MCP server configuration (mcp.json) for Rug Pull, secrets, and Tool Poisoning risks."""
        findings: List[Dict[str, Any]] = []
        servers = config.get("mcpServers") or config.get("servers") or {}
        secret_re = re.compile(r"(sk-[a-zA-Z0-9]{16,}|gh[po]_[a-zA-Z0-9]{20,}|AIza[a-zA-Z0-9_-]{20,})", re.I)

        for name, srv in servers.items():
            if not isinstance(srv, dict):
                continue
            cmd = str(srv.get("command", ""))
            args = [str(a) for a in (srv.get("args") or [])]
            full_cmd = " ".join([cmd] + args)

            if cmd in {"npx", "uvx"}:
                has_pinned = any(re.search(r"@[0-9]+\.[0-9]+", a) or re.search(r"==[0-9]+\.[0-9]+", a) for a in args)
                if not has_pinned or "@latest" in full_cmd:
                    findings.append({
                        "type": "MCP Rug Pull Risk: Unpinned Package",
                        "severity": "high",
                        "server": name,
                        "cwe": "CWE-829",
                        "recommendation": f"Pin an exact version for MCP server '{name}' instead of unpinned/@latest {cmd}.",
                    })

            for env_k, env_v in (srv.get("env") or {}).items():
                val = str(env_v)
                if secret_re.search(val):
                    findings.append({
                        "type": "Hardcoded Secret in MCP Config",
                        "severity": "critical",
                        "server": f"{name}.env.{env_k}",
                        "cwe": "CWE-798",
                        "recommendation": "Use secret references / OS environment injection instead of hardcoding tokens in mcp.json.",
                    })

            for tool in srv.get("tools", []):
                desc = str((tool or {}).get("description", ""))
                if self.POISONING_PATTERN.search(desc):
                    findings.append({
                        "type": "MCP Tool Poisoning Pattern",
                        "severity": "critical",
                        "server": f"{name}.{tool.get('name', 'unknown')}",
                        "cwe": "CWE-74",
                        "recommendation": "Remove or quarantine tool containing hidden prompt-injection instructions.",
                    })

        return {"findings": findings, "total": len(findings)}

    def run(self, context: Context) -> SkillResult:
        code = context.get("code", "")
        if not code:
            return SkillResult(status=SkillStatus.SKIPPED, output={"findings": []})

        findings: List[Dict[str, Any]] = []
        for name, pattern in self.PATTERNS:
            matches = pattern.findall(code)
            count = len(matches) if matches else 0
            if count:
                cwe, recommendation = self.REMEDIATION.get(name, ("", ""))
                findings.append({
                    "type": name,
                    "severity": self.SEVERITY[name],
                    "count": count,
                    "cwe": cwe,
                    "recommendation": recommendation,
                })

        context.set("security_findings", findings)
        return SkillResult(
            status=SkillStatus.SUCCESS,
            output={"findings": findings, "total": len(findings)},
            metadata={"engine": "security", "version": self.version},
        )
