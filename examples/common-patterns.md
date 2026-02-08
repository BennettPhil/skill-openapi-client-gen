# Common Patterns

## 1. TypeScript Client

```bash
python3 scripts/run.py --lang typescript api.yaml
```

## 2. Python Client

```bash
python3 scripts/run.py --lang python api.yaml
```

## 3. Custom Output Directory

```bash
python3 scripts/run.py --lang typescript --output ./generated/ api.yaml
```

## 4. Include Authentication Helper

If the spec has security schemes, the generated client includes auth configuration.

## 5. JSON Output (spec analysis)

```bash
python3 scripts/run.py --format json api.yaml
```

Returns a JSON summary of endpoints, schemas, and operations for programmatic use.
