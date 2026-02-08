#!/usr/bin/env python3
"""Generate typed HTTP client code from OpenAPI specifications."""

import json
import sys
from pathlib import Path

try:
    import yaml
    HAS_YAML = True
except ImportError:
    HAS_YAML = False


def load_spec(path: Path) -> dict:
    content = path.read_text()
    if path.suffix in (".yaml", ".yml"):
        if not HAS_YAML:
            print("Error: PyYAML is required for YAML specs. Install with: pip install pyyaml", file=sys.stderr)
            sys.exit(2)
        return yaml.safe_load(content)
    else:
        return json.loads(content)


def resolve_ref(spec: dict, ref: str) -> dict:
    parts = ref.lstrip("#/").split("/")
    current = spec
    for part in parts:
        current = current.get(part, {})
    return current


def schema_to_ts_type(schema: dict, spec: dict) -> str:
    if "$ref" in schema:
        ref_name = schema["$ref"].split("/")[-1]
        return ref_name
    t = schema.get("type", "any")
    if t == "string":
        return "string"
    if t == "integer" or t == "number":
        return "number"
    if t == "boolean":
        return "boolean"
    if t == "array":
        items = schema.get("items", {})
        return f"{schema_to_ts_type(items, spec)}[]"
    if t == "object":
        return "Record<string, unknown>"
    return "unknown"


def schema_to_py_type(schema: dict, spec: dict) -> str:
    if "$ref" in schema:
        ref_name = schema["$ref"].split("/")[-1]
        return ref_name
    t = schema.get("type", "Any")
    if t == "string":
        return "str"
    if t == "integer":
        return "int"
    if t == "number":
        return "float"
    if t == "boolean":
        return "bool"
    if t == "array":
        items = schema.get("items", {})
        return f"list[{schema_to_py_type(items, spec)}]"
    if t == "object":
        return "dict[str, Any]"
    return "Any"


def generate_ts(spec: dict) -> str:
    lines = []
    title = spec.get("info", {}).get("title", "API")
    lines.append(f"// Generated client for {title}")
    lines.append(f"// OpenAPI version: {spec.get('openapi', 'unknown')}")
    lines.append("")

    # Config interface
    lines.append("export interface ClientConfig {")
    lines.append("  baseUrl: string;")
    lines.append("  timeout?: number;")
    lines.append("  retries?: number;")
    lines.append("  headers?: Record<string, string>;")
    lines.append("}")
    lines.append("")

    # Generate interfaces from schemas
    schemas = spec.get("components", {}).get("schemas", {})
    for name, schema in schemas.items():
        lines.append(f"export interface {name} {{")
        props = schema.get("properties", {})
        required = set(schema.get("required", []))
        for pname, pschema in props.items():
            ts_type = schema_to_ts_type(pschema, spec)
            optional = "" if pname in required else "?"
            lines.append(f"  {pname}{optional}: {ts_type};")
        lines.append("}")
        lines.append("")

    # Helper function
    lines.append("async function request<T>(config: ClientConfig, method: string, path: string, params?: Record<string, string>, body?: unknown): Promise<T> {")
    lines.append("  const url = new URL(path, config.baseUrl);")
    lines.append("  if (params) Object.entries(params).forEach(([k, v]) => url.searchParams.set(k, v));")
    lines.append("  const headers = { 'Content-Type': 'application/json', ...config.headers };")
    lines.append("  const retries = config.retries ?? 3;")
    lines.append("  for (let attempt = 0; attempt <= retries; attempt++) {")
    lines.append("    try {")
    lines.append("      const controller = new AbortController();")
    lines.append("      const timeoutId = setTimeout(() => controller.abort(), config.timeout ?? 30000);")
    lines.append("      const res = await fetch(url.toString(), { method, headers, body: body ? JSON.stringify(body) : undefined, signal: controller.signal });")
    lines.append("      clearTimeout(timeoutId);")
    lines.append("      if (!res.ok) throw new Error(`HTTP ${res.status}`);")
    lines.append("      return await res.json() as T;")
    lines.append("    } catch (e) {")
    lines.append("      if (attempt === retries) throw e;")
    lines.append("      await new Promise(r => setTimeout(r, 1000 * Math.pow(2, attempt)));")
    lines.append("    }")
    lines.append("  }")
    lines.append("  throw new Error('unreachable');")
    lines.append("}")
    lines.append("")

    # Generate functions for each operation
    paths = spec.get("paths", {})
    for path_str, methods in paths.items():
        for method, op in methods.items():
            if method in ("parameters", "summary", "description"):
                continue
            op_id = op.get("operationId", f"{method}_{path_str.replace('/', '_')}")
            summary = op.get("summary", "")
            params = op.get("parameters", [])

            # Determine return type
            resp_200 = op.get("responses", {}).get("200", {})
            content = resp_200.get("content", {}).get("application/json", {})
            resp_schema = content.get("schema", {})
            return_type = schema_to_ts_type(resp_schema, spec) if resp_schema else "void"

            # Build param list
            fn_params = ["config: ClientConfig"]
            query_params = []
            for p in params:
                p_name = p.get("name", "param")
                p_schema = p.get("schema", {})
                p_type = schema_to_ts_type(p_schema, spec)
                p_required = p.get("required", False)
                optional = "" if p_required else "?"
                fn_params.append(f"{p_name}{optional}: {p_type}")
                if p.get("in") == "query":
                    query_params.append(p_name)

            lines.append(f"/** {summary} */")
            lines.append(f"export async function {op_id}({', '.join(fn_params)}): Promise<{return_type}> {{")
            if query_params:
                pairs = ", ".join(f"...(typeof {q} !== 'undefined' ? {{ {q}: String({q}) }} : {{}})" for q in query_params)
                lines.append(f"  const params = {{ {pairs} }};")
                lines.append(f"  return request<{return_type}>(config, '{method.upper()}', '{path_str}', params);")
            else:
                lines.append(f"  return request<{return_type}>(config, '{method.upper()}', '{path_str}');")
            lines.append("}")
            lines.append("")

    return "\n".join(lines)


def generate_py(spec: dict) -> str:
    lines = []
    title = spec.get("info", {}).get("title", "API")
    lines.append(f'"""Generated client for {title}."""')
    lines.append("")
    lines.append("from __future__ import annotations")
    lines.append("import time")
    lines.append("import urllib.request")
    lines.append("import urllib.parse")
    lines.append("import json")
    lines.append("from dataclasses import dataclass, field")
    lines.append("from typing import Any")
    lines.append("")

    # Config
    lines.append("@dataclass")
    lines.append("class ClientConfig:")
    lines.append("    base_url: str")
    lines.append("    timeout: int = 30")
    lines.append("    retries: int = 3")
    lines.append("    headers: dict[str, str] = field(default_factory=dict)")
    lines.append("")

    # Schemas as dataclasses
    schemas = spec.get("components", {}).get("schemas", {})
    for name, schema in schemas.items():
        lines.append("@dataclass")
        lines.append(f"class {name}:")
        props = schema.get("properties", {})
        required = set(schema.get("required", []))
        req_props = [(k, v) for k, v in props.items() if k in required]
        opt_props = [(k, v) for k, v in props.items() if k not in required]
        for pname, pschema in req_props:
            py_type = schema_to_py_type(pschema, spec)
            lines.append(f"    {pname}: {py_type}")
        for pname, pschema in opt_props:
            py_type = schema_to_py_type(pschema, spec)
            lines.append(f"    {pname}: {py_type} | None = None")
        if not props:
            lines.append("    pass")
        lines.append("")

    # Helper
    lines.append("def _request(config: ClientConfig, method: str, path: str, params: dict | None = None, body: Any = None) -> Any:")
    lines.append("    url = config.base_url.rstrip('/') + path")
    lines.append("    if params:")
    lines.append("        url += '?' + urllib.parse.urlencode({k: v for k, v in params.items() if v is not None})")
    lines.append("    for attempt in range(config.retries + 1):")
    lines.append("        try:")
    lines.append("            data = json.dumps(body).encode() if body else None")
    lines.append("            headers = {'Content-Type': 'application/json', **config.headers}")
    lines.append("            req = urllib.request.Request(url, data=data, headers=headers, method=method)")
    lines.append("            resp = urllib.request.urlopen(req, timeout=config.timeout)")
    lines.append("            return json.loads(resp.read())")
    lines.append("        except Exception:")
    lines.append("            if attempt == config.retries:")
    lines.append("                raise")
    lines.append("            time.sleep(2 ** attempt)")
    lines.append("")

    # Operations
    paths = spec.get("paths", {})
    for path_str, methods in paths.items():
        for method, op in methods.items():
            if method in ("parameters", "summary", "description"):
                continue
            op_id = op.get("operationId", f"{method}_{path_str.replace('/', '_')}")
            summary = op.get("summary", "")
            params = op.get("parameters", [])

            fn_params = ["config: ClientConfig"]
            query_params = []
            for p in params:
                p_name = p.get("name", "param")
                p_schema = p.get("schema", {})
                py_type = schema_to_py_type(p_schema, spec)
                p_required = p.get("required", False)
                if p_required:
                    fn_params.append(f"{p_name}: {py_type}")
                else:
                    fn_params.append(f"{p_name}: {py_type} | None = None")
                if p.get("in") == "query":
                    query_params.append(p_name)

            lines.append(f"def {op_id}({', '.join(fn_params)}) -> Any:")
            lines.append(f'    """{summary}"""')
            if query_params:
                pairs = ", ".join(f"'{q}': {q}" for q in query_params)
                lines.append(f"    params = {{{pairs}}}")
                lines.append(f"    return _request(config, '{method.upper()}', '{path_str}', params=params)")
            else:
                lines.append(f"    return _request(config, '{method.upper()}', '{path_str}')")
            lines.append("")

    return "\n".join(lines)


def generate_json_summary(spec: dict) -> str:
    paths = spec.get("paths", {})
    operations = []
    for path_str, methods in paths.items():
        for method, op in methods.items():
            if method in ("parameters", "summary", "description"):
                continue
            operations.append({
                "path": path_str,
                "method": method.upper(),
                "operationId": op.get("operationId", ""),
                "summary": op.get("summary", ""),
            })
    schemas = list(spec.get("components", {}).get("schemas", {}).keys())
    return json.dumps({"operations": operations, "schemas": schemas}, indent=2) + "\n"


def main():
    args = sys.argv[1:]
    if "--help" in args or "-h" in args:
        print("Usage: run.py [OPTIONS] <spec-file>")
        print()
        print("Generate typed HTTP client code from an OpenAPI spec.")
        print()
        print("Options:")
        print("  --lang LANG      Output language: typescript, python (default: typescript)")
        print("  --output DIR     Output directory (default: stdout)")
        print("  --format FMT     Output: code or json (default: code)")
        print("  -h, --help       Show this help")
        sys.exit(0)

    lang = "typescript"
    output_dir = None
    fmt = "code"
    spec_file = None

    i = 0
    while i < len(args):
        if args[i] == "--lang" and i + 1 < len(args):
            lang = args[i + 1]; i += 2
        elif args[i] == "--output" and i + 1 < len(args):
            output_dir = args[i + 1]; i += 2
        elif args[i] == "--format" and i + 1 < len(args):
            fmt = args[i + 1]; i += 2
        else:
            spec_file = args[i]; i += 1

    if not spec_file:
        print("Error: spec file is required.", file=sys.stderr)
        sys.exit(1)

    if lang not in ("typescript", "python"):
        print(f"Error: unsupported language: {lang}. Supported: typescript, python", file=sys.stderr)
        sys.exit(1)

    path = Path(spec_file)
    if not path.exists():
        print(f"Error: file not found: {spec_file}", file=sys.stderr)
        sys.exit(1)

    try:
        spec = load_spec(path)
    except Exception as e:
        print(f"Error: invalid YAML/JSON in {spec_file}: {e}", file=sys.stderr)
        sys.exit(2)

    if fmt == "json":
        result = generate_json_summary(spec)
    elif lang == "typescript":
        result = generate_ts(spec)
    else:
        result = generate_py(spec)

    if output_dir:
        out_path = Path(output_dir)
        out_path.mkdir(parents=True, exist_ok=True)
        ext = ".ts" if lang == "typescript" else ".py"
        filename = out_path / f"client{ext}"
        filename.write_text(result)
        print(f"Client written to {filename}", file=sys.stderr)
    else:
        print(result, end="")


if __name__ == "__main__":
    main()
