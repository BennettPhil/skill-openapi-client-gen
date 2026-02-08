# openapi-client-gen

Generate typed HTTP client code from OpenAPI 3.0 specifications.

```bash
# TypeScript client
python3 scripts/run.py --lang typescript petstore.yaml

# Python client
python3 scripts/run.py --lang python petstore.yaml
```

Generates typed interfaces/dataclasses, function signatures for each operation, retry logic with exponential backoff, and timeout configuration.

## Prerequisites

- Python 3.10+
- PyYAML for YAML specs (`pip install pyyaml`)

## More Examples

See [examples/](examples/) for common patterns and edge cases.
