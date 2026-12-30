"""
MCP Tools Registry and Schemas for AI-Brain-Framework
Version: 1.0.0
"""

from typing import Any, Callable, Dict, List
import json

from ..analyzers.code_smells import CodeSmellDetector
from ..analyzers.complexity_analyzer import ComplexityAnalyzer
from ..core.context import Context
from ..engines.clean_code import CleanCodeEngine
from ..engines.fullstack_ui import FullstackUIEngine
from ..engines.prompt_shield import PromptShieldEngine
from ..engines.security import SecurityEngine
from ..engines.token_economy import TokenEconomyEngine
from ..patchers.code_patcher import SurgicalCodePatcher
from ..scanners.ast_scanner import ASTScanner


class MCPToolRegistry:
    """Registry of tools exposed to MCP clients."""

    def __init__(self):
        self.ast_scanner = ASTScanner()
        self.code_smell_detector = CodeSmellDetector()
        self.clean_code_engine = CleanCodeEngine()
        self.security_engine = SecurityEngine()
        self.token_economy_engine = TokenEconomyEngine()
        self.complexity_analyzer = ComplexityAnalyzer()
        self.prompt_shield_engine = PromptShieldEngine()
        self.code_patcher = SurgicalCodePatcher()
        self.fullstack_ui_engine = FullstackUIEngine()




    def get_tool_definitions(self) -> List[Dict[str, Any]]:
        """Returns the MCP tools specification array."""
        return [
            {
                "name": "clean_code_audit",
                "description": "Audits Python code against Senior Clean Code and SOLID standards. Returns score (0-100), detected smells (deep nesting, missing types, long functions), and self-healing refactoring plan.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "code": {
                            "type": "string",
                            "description": "The Python source code to audit",
                        },
                        "file_path": {
                            "type": "string",
                            "description": "Optional file path for reporting",
                        },
                    },
                    "required": ["code"],
                },
            },
            {
                "name": "get_symbols_overview",
                "description": "Generates a compact structural AST skeleton (.pyi style) of classes, methods, and type signatures. Replaces bodies with '...' saving 75%+ of tokens while preserving contracts.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "code": {
                            "type": "string",
                            "description": "The Python source code to summarize into an AST skeleton",
                        },
                        "file_path": {
                            "type": "string",
                            "description": "Optional file path label",
                        },
                    },
                    "required": ["code"],
                },
            },
            {
                "name": "get_symbol_body",
                "description": "Surgically extracts the 100% complete source code of a specific class (e.g. 'AuthService') or method (e.g. 'AuthService.login') without modifying or truncating anything.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "code": {
                            "type": "string",
                            "description": "The source code containing the target symbol",
                        },
                        "symbol_name": {
                            "type": "string",
                            "description": "Name of class, method, or function (e.g. 'MyClass' or 'MyClass.my_method')",
                        },
                    },
                    "required": ["code", "symbol_name"],
                },
            },
            {
                "name": "security_scan",
                "description": "Audits source code and IaC/config against security vulnerabilities (SQLi, XSS, Command Injection, Unsafe Deserialization, SSRF/Metadata, Path Traversal, TLS verify=False, Wildcard CORS, Privileged Containers, IAM Wildcards, Hardcoded Secrets, Weak Hash) with CWE IDs and remediation guidance.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "code": {
                            "type": "string",
                            "description": "The source code to scan for security vulnerabilities",
                        },
                    },
                    "required": ["code"],
                },
            },
            {
                "name": "compress_tokens",
                "description": "Compresses verbose text or code to minimize token usage using AST skeletons or filler removal.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "text": {
                            "type": "string",
                            "description": "Text or code to compress",
                        },
                        "mode": {
                            "type": "string",
                            "enum": ["auto", "ast_skeleton", "minify", "conversational"],
                            "description": "Compression strategy mode",
                        },
                    },
                    "required": ["text"],
                },
            },
            {
                "name": "analyze_complexity",
                "description": "Calculates cyclomatic and cognitive complexity metrics of source code.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "code": {
                            "type": "string",
                            "description": "Source code to analyze",
                        },
                    },
                    "required": ["code"],
                },
            },
            {
                "name": "list_symbols",
                "description": "Lists all classes, methods, and functions in a file with line ranges and signatures.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "code": {
                            "type": "string",
                            "description": "Source code to index",
                        },
                    },
                    "required": ["code"],
                },
            },
            {
                "name": "prompt_shield_scan",
                "description": "Scans and sanitizes user prompts against Prompt Injection, Jailbreak, persona subversion, and PII/LGPD secrets (CPF, credit cards, API keys).",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "prompt": {
                            "type": "string",
                            "description": "The user prompt to scan and sanitize",
                        },
                        "action": {
                            "type": "string",
                            "enum": ["enforce", "mask", "audit"],
                            "description": "Action policy: enforce (blocks on high risk), mask (anonymizes PII), audit (inspects only)",
                        },
                    },
                    "required": ["prompt"],
                },
            },
            {
                "name": "apply_surgical_patch",
                "description": "Surgically applies code modifications using AST replacement, Search/Replace fuzzy blocks, or Unified Diffs with automatic syntax validation and rollback.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "code": {
                            "type": "string",
                            "description": "Source code string to patch (if in-memory)",
                        },
                        "file_path": {
                            "type": "string",
                            "description": "Target file path on disk (if patching physical file)",
                        },
                        "patch_data": {
                            "type": "string",
                            "description": "The patch content: SEARCH/REPLACE blocks, Unified Diff, or replacement code",
                        },
                        "strategy": {
                            "type": "string",
                            "enum": ["auto", "ast_node", "search_replace", "unified_diff"],
                            "description": "Patch strategy to use. Default is 'auto'.",
                        },
                        "symbol_name": {
                            "type": "string",
                            "description": "Target class/function/method symbol path (e.g. 'AuthService.login') when using ast_node strategy",
                        },
                        "dry_run": {
                            "type": "boolean",
                            "description": "If true, simulates the patch and returns diff without modifying disk",
                        },
                    },
                    "required": ["patch_data"],
                },
            },
            {
                "name": "frontend_component_scaffold",
                "description": "Scaffolds high-end, accessible UI components (Button, Card, Input) in React/Next.js TSX + Tailwind, Vanilla HTML5/CSS, or Vue with full interaction states.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "component_type": {
                            "type": "string",
                            "enum": ["button", "card", "input"],
                            "description": "Component type to scaffold",
                        },
                        "stack": {
                            "type": "string",
                            "enum": ["react_tailwind", "vanilla", "vue"],
                            "description": "Target frontend framework stack",
                        },
                        "label": {
                            "type": "string",
                            "description": "Component label / text",
                        },
                        "title": {
                            "type": "string",
                            "description": "Card or modal title",
                        },
                        "subtitle": {
                            "type": "string",
                            "description": "Card subtitle",
                        },
                        "variant": {
                            "type": "string",
                            "description": "Visual variant (primary, secondary, destructive, outline, ghost)",
                        },
                    },
                    "required": ["component_type"],
                },
            },
            {
                "name": "frontend_a11y_audit",
                "description": "Audits HTML/TSX/CSS code for WCAG 2.1 AA accessibility, Z-index stacking context, and AI design clichés (e.g. purple on dark, untracked large text).",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "code": {
                            "type": "string",
                            "description": "The HTML, JSX, TSX, or CSS code to audit",
                        },
                        "filename": {
                            "type": "string",
                            "description": "Optional filename for context",
                        },
                    },
                    "required": ["code"],
                },
            },
            {
                "name": "generate_typed_api_client",
                "description": "Translates backend schema models into TypeScript interfaces, typed Fetch API client functions, and accessible React form components.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "schema_name": {
                            "type": "string",
                            "description": "Name of the model/interface (e.g. 'UserProfile')",
                        },
                        "properties": {
                            "type": "object",
                            "description": "Dictionary of field definitions with types",
                        },
                        "required_fields": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "List of mandatory field names",
                        },
                    },
                    "required": ["schema_name", "properties"],
                },
            },
            {
                "name": "audit_openapi_security",
                "description": "Audits an OpenAPI 3.x specification (JSON object or string) against OWASP API Top 10 (unauthenticated routes, unbounded pagination, exposed sensitive fields, insecure HTTP servers).",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "spec": {
                            "description": "OpenAPI 3.x specification as a JSON object or JSON string",
                        },
                    },
                    "required": ["spec"],
                },
            },
            {
                "name": "verify_mcp_config",
                "description": "Audits an MCP server configuration (mcp.json object or string) for Rug Pull risks (unpinned npx/uvx), hardcoded secrets in env, and Tool Poisoning patterns.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "config": {
                            "description": "MCP configuration (mcpServers) as a JSON object or JSON string",
                        },
                    },
                    "required": ["config"],
                },
            },
        ]

    def execute_tool(self, name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Executes a registered MCP tool by name."""
        handlers: Dict[str, Callable[[Dict[str, Any]], Dict[str, Any]]] = {
            "clean_code_audit": self._handle_clean_code_audit,
            "get_symbols_overview": self._handle_get_symbols_overview,
            "get_symbol_body": self._handle_get_symbol_body,
            "security_scan": self._handle_security_scan,
            "compress_tokens": self._handle_compress_tokens,
            "analyze_complexity": self._handle_analyze_complexity,
            "list_symbols": self._handle_list_symbols,
            "prompt_shield_scan": self._handle_prompt_shield_scan,
            "apply_surgical_patch": self._handle_apply_surgical_patch,
            "frontend_component_scaffold": self._handle_frontend_component_scaffold,
            "frontend_a11y_audit": self._handle_frontend_a11y_audit,
            "generate_typed_api_client": self._handle_generate_typed_api_client,
            "audit_openapi_security": self._handle_audit_openapi_security,
            "verify_mcp_config": self._handle_verify_mcp_config,
        }



        handler = handlers.get(name)
        if not handler:
            raise ValueError(f"Unknown tool: '{name}'")

        return handler(arguments)


    def _handle_clean_code_audit(self, args: Dict[str, Any]) -> Dict[str, Any]:
        code = args.get("code", "")
        file_path = args.get("file_path", "")
        ctx = Context()
        ctx.set("code", code)
        ctx.set("file_path", file_path)
        res = self.clean_code_engine.run(ctx)
        return res.output

    def _handle_get_symbols_overview(self, args: Dict[str, Any]) -> Dict[str, Any]:
        code = args.get("code", "")
        file_path = args.get("file_path", "")
        skeleton = self.ast_scanner.get_symbols_overview(code, file_path=file_path)
        orig_len = len(code)
        comp_len = len(skeleton)
        saved = max(0, orig_len - comp_len)
        return {
            "skeleton": skeleton,
            "original_chars": orig_len,
            "compressed_chars": comp_len,
            "saved_chars": saved,
            "savings_ratio": round(saved / orig_len, 3) if orig_len else 0.0,
        }

    def _handle_get_symbol_body(self, args: Dict[str, Any]) -> Dict[str, Any]:
        code = args.get("code", "")
        symbol_name = args.get("symbol_name", "")
        body = self.ast_scanner.get_symbol_body(code, symbol_name)
        if body is None:
            return {"found": False, "symbol": symbol_name, "body": None}
        return {"found": True, "symbol": symbol_name, "body": body}

    def _handle_security_scan(self, args: Dict[str, Any]) -> Dict[str, Any]:
        code = args.get("code", "")
        ctx = Context()
        ctx.set("code", code)
        res = self.security_engine.run(ctx)
        return res.output

    def _handle_compress_tokens(self, args: Dict[str, Any]) -> Dict[str, Any]:
        text = args.get("text", "")
        mode = args.get("mode", "auto")
        ctx = Context()
        ctx.set("text", text)
        ctx.set("mode", mode)
        res = self.token_economy_engine.run(ctx)
        return res.output

    def _handle_analyze_complexity(self, args: Dict[str, Any]) -> Dict[str, Any]:
        code = args.get("code", "")
        cyc = self.complexity_analyzer.cyclomatic_complexity(code)
        cog = self.complexity_analyzer.cognitive_complexity(code)
        lines = code.splitlines()
        non_blank = [line for line in lines if line.strip()]
        return {
            "total_lines": len(lines),
            "code_lines": len(non_blank),
            "cyclomatic_complexity": cyc,
            "cognitive_complexity": cog,
        }

    def _handle_list_symbols(self, args: Dict[str, Any]) -> Dict[str, Any]:
        code = args.get("code", "")
        symbols = self.ast_scanner.list_symbols(code)
        return {"symbols": symbols, "total_symbols": len(symbols)}

    def _handle_prompt_shield_scan(self, args: Dict[str, Any]) -> Dict[str, Any]:
        prompt = args.get("prompt", "")
        action = args.get("action", "enforce")
        ctx = Context()
        ctx.set("prompt", prompt)
        ctx.set("action", action)
        res = self.prompt_shield_engine.run(ctx)
        return res.output

    def _handle_apply_surgical_patch(self, args: Dict[str, Any]) -> Dict[str, Any]:
        file_path = args.get("file_path")
        code = args.get("code")
        patch_data = args.get("patch_data", "")
        strategy = args.get("strategy", "auto")
        symbol_name = args.get("symbol_name")
        dry_run = bool(args.get("dry_run", False))

        if file_path:
            res = self.code_patcher.patch_file(
                file_path=file_path,
                patch_data=patch_data,
                strategy=strategy,
                symbol_name=symbol_name,
                dry_run=dry_run,
            )
        elif code is not None:
            res = self.code_patcher.patch_string(
                source_code=code,
                patch_data=patch_data,
                strategy=strategy,
                symbol_name=symbol_name,
            )
        else:
            return {
                "success": False,
                "error": "Either 'file_path' or 'code' must be provided.",
            }

        return res.to_dict()

    def _handle_frontend_component_scaffold(self, args: Dict[str, Any]) -> Dict[str, Any]:
        ctx = Context()
        ctx.set("action", "component")
        ctx.set("component_type", args.get("component_type", "button"))
        ctx.set("stack", args.get("stack", "react_tailwind"))
        ctx.set("label", args.get("label", "Continuar"))
        ctx.set("title", args.get("title", "Visão Geral"))
        ctx.set("subtitle", args.get("subtitle", "Métricas em tempo real"))
        ctx.set("variant", args.get("variant", "primary"))
        res = self.fullstack_ui_engine.run(ctx)
        return res.output

    def _handle_frontend_a11y_audit(self, args: Dict[str, Any]) -> Dict[str, Any]:
        code = args.get("code", "")
        filename = args.get("filename", "component.tsx")
        ctx = Context()
        ctx.set("action", "audit")
        ctx.set("code", code)
        ctx.set("filename", filename)
        res = self.fullstack_ui_engine.run(ctx)
        return res.output

    def _handle_generate_typed_api_client(self, args: Dict[str, Any]) -> Dict[str, Any]:
        schema_name = args.get("schema_name", "Model")
        properties = args.get("properties", {})
        required_fields = args.get("required_fields", [])
        ctx = Context()
        ctx.set("action", "api_client")
        ctx.set("schema_name", schema_name)
        ctx.set("properties", properties)
        ctx.set("required_fields", required_fields)
        res = self.fullstack_ui_engine.run(ctx)
        return res.output

    def _handle_audit_openapi_security(self, args: Dict[str, Any]) -> Dict[str, Any]:
        spec = args.get("spec", {})
        if isinstance(spec, str):
            spec = json.loads(spec)
        return self.security_engine.audit_openapi_security(spec)

    def _handle_verify_mcp_config(self, args: Dict[str, Any]) -> Dict[str, Any]:
        config = args.get("config", {})
        if isinstance(config, str):
            config = json.loads(config)
        return self.security_engine.verify_mcp_config(config)



