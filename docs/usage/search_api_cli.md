# Search API CLI Guide

## Quick start
```bash
curl -X GET "http://localhost:8000/ilium/search?query=hello+world&limit=5"
```

## Parameters
- `query` (required): search string.
- `limit` (optional, default 10): number of results.

## Authentication
All requests must include the `Authorization: Bearer <token>` header. Tokens are issued by the Helos auth service.

## Example response
```json
{
  "results": [
    {"id": "doc1", "score": 0.92, "snippet": "..."},
    {"id": "doc2", "score": 0.87, "snippet": "..."}
  ]
}
```
