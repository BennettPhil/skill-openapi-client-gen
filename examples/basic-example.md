# Basic Example

Generate a typed API client from an OpenAPI spec.

## Command

```bash
python3 scripts/run.py --lang typescript petstore.yaml
```

## Sample Input (`petstore.yaml`)

A minimal OpenAPI 3.0 spec with one endpoint:

```yaml
openapi: "3.0.0"
info:
  title: Petstore
  version: "1.0.0"
paths:
  /pets:
    get:
      operationId: listPets
      summary: List all pets
      parameters:
        - name: limit
          in: query
          schema:
            type: integer
      responses:
        "200":
          description: A list of pets
          content:
            application/json:
              schema:
                type: array
                items:
                  $ref: "#/components/schemas/Pet"
components:
  schemas:
    Pet:
      type: object
      required: [id, name]
      properties:
        id:
          type: integer
        name:
          type: string
        tag:
          type: string
```

## Expected Output

A TypeScript client file with typed interfaces and fetch-based functions.
