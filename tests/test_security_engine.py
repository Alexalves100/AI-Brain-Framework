"""Tests for expanded SecurityEngine rules and MCP security_scan integration."""

import unittest

from framework.core.context import Context
from framework.engines.security import SecurityEngine
from framework.mcp.tools import MCPToolRegistry


class TestSecurityEngineExpanded(unittest.TestCase):
    def setUp(self):
        self.engine = SecurityEngine()
        self.registry = MCPToolRegistry()

    def _scan(self, code: str):
        ctx = Context()
        ctx.set("code", code)
        return self.engine.run(ctx).output

    def test_detects_command_injection(self):
        out = self._scan("subprocess.run(f'ls {user_dir}', shell=True)")
        types = {f["type"]: f for f in out["findings"]}
        self.assertIn("Command Injection", types)
        self.assertEqual(types["Command Injection"]["severity"], "critical")
        self.assertEqual(types["Command Injection"]["cwe"], "CWE-78")

    def test_detects_unsafe_deserialization(self):
        out = self._scan("data = pickle.loads(raw_bytes)\ncfg = yaml.load(text)")
        types = {f["type"]: f for f in out["findings"]}
        self.assertIn("Unsafe Deserialization", types)
        self.assertEqual(types["Unsafe Deserialization"]["count"], 2)
        self.assertEqual(types["Unsafe Deserialization"]["cwe"], "CWE-502")

    def test_allows_yaml_safe_loader(self):
        out = self._scan("cfg = yaml.load(text, Loader=yaml.SafeLoader)")
        types = {f["type"] for f in out["findings"]}
        self.assertNotIn("Unsafe Deserialization", types)

    def test_detects_tls_disabled_and_ssrf_metadata(self):
        out = self._scan("requests.get('http://169.254.169.254/latest/meta-data/', verify=False)")
        types = {f["type"] for f in out["findings"]}
        self.assertIn("TLS Verification Disabled", types)
        self.assertIn("SSRF Cloud Metadata", types)

    def test_detects_container_and_iam_misconfigs(self):
        cfg = 'privileged: true\n{"Effect": "Allow", "Action": "*", "Resource": "*"}'
        out = self._scan(cfg)
        types = {f["type"] for f in out["findings"]}
        self.assertIn("Privileged Container", types)
        self.assertIn("IAM Wildcard Policy", types)

    def test_mcp_security_scan_returns_cwe_and_recommendation(self):
        out = self.registry.execute_tool("security_scan", {"code": "os.system(cmd)"})
        self.assertGreaterEqual(out["total"], 1)
        finding = out["findings"][0]
        self.assertEqual(finding["type"], "Command Injection")
        self.assertTrue(finding["cwe"].startswith("CWE-"))
        self.assertTrue(len(finding["recommendation"]) > 10)


if __name__ == "__main__":
    unittest.main()
