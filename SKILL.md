---
name: openapi-client-gen
description: Generate typed HTTP client code from OpenAPI specs with retry logic, timeouts, and auth helpers.
version: 0.1.0
license: Apache-2.0
---

# OpenAPI Client Generator

## Purpose

Reads an OpenAPI 3.0 specification (YAML or JSON) and produces a typed HTTP client library. Generates function signatures matching each operation, typed request/response models, and includes retry logic, timeout configuration, and authentication helpers.

## See It in Action

Start with [examples/basic-example.md](examples/basic-example.md) to see a Petstore client generated from a minimal spec.

## Examples Index

- [examples/basic-example.md](examples/basic-example.md) — Generate a TypeScript client from a simple spec
- [examples/common-patterns.md](examples/common-patterns.md) — Python output, custom dirs, JSON analysis
- [examples/edge-cases.md](examples/edge-cases.md) — Error handling for missing/invalid files

## Reference

```
python3 scripts/run.py [OPTIONS] <spec-file>

Options:
  --lang LANG        Output language: typescript or python (default: typescript)
  --output DIR       Output directory (default: stdout)
  --format FMT       Output: code or json (default: code)
  -h, --help         Show help
```

Exit codes: 0 = success, 1 = invalid args, 2 = invalid spec.

## Installation

Python 3.10+ with PyYAML (`pip install pyyaml`).
