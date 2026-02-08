# Edge Cases

## Missing Spec File

```bash
python3 scripts/run.py --lang typescript nonexistent.yaml
# Error: file not found: nonexistent.yaml
# Exit code: 1
```

## Invalid YAML

```bash
python3 scripts/run.py --lang typescript bad.yaml
# Error: invalid YAML/JSON in bad.yaml
# Exit code: 2
```

## No Arguments

```bash
python3 scripts/run.py
# Error: spec file is required.
# Exit code: 1
```

## Unsupported Language

```bash
python3 scripts/run.py --lang ruby api.yaml
# Error: unsupported language: ruby. Supported: typescript, python
# Exit code: 1
```
