"""
Security Engine — security auditing
Version: 1.0.0
"""

import re
from typing import Any, Dict, List

from ..core import Context, Skill, SkillResult, SkillStatus


class SecurityEngine(Skill):
    name = "security"
    version = "1.1.0"
    category = "governance"
    description = (
        "Audits code and IaC/config for security vulnerabilities "
        "(OWASP API/Web, Injection, Deserialization, SSRF, Cryptography, Container/IAM)"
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
    }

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
