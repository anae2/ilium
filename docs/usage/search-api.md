# Ilium Search API Documentation

## Overview
The Ilium Search API provides a RESTful interface for querying the Helos vector store and retrieving ranked search results.

## Endpoints

### GET /search
Search the Helos vector store for relevant documents.

#### Query Parameters
- `query` (required): The search query string
- `limit` (optional): Maximum number of results to return (default: 10)

#### Example Request
```http
GET /search?query=machine%20learning&limit=5
```

#### Example Response
```json
{
  "query": "machine learning",
  "limit": 5,
  "results": [
    {
      "id": "doc_123",
      "title": "Introduction to Machine Learning",
      "content": "Machine learning is a subset of artificial intelligence...",
      "score": 0.95,
      "metadata": {
        "source": "ml-textbook.pdf",
        "timestamp": "2026-05-20T10:30:00Z"
      }
    },
    {
      "id": "doc_456",
      "title": "Deep Learning Fundamentals",
      "content": "Deep learning uses neural networks with multiple layers...",
      "score": 0.87,
      "metadata": {
        "source": "dl-course.pdf",
        "timestamp": "2026-05-18T14:22:00Z"
      }
    }
  ],
  "timestamp": "2026-05-28T08:45:00Z"
}
```

### GET /health
Health check endpoint to verify the service is running.

#### Example Response
```json
{
  "status": "ok",
  "module": "ilium_search_api"
}
```

## Configuration
The Search API module can be configured through environment variables or constructor options:

- `HELIOS_ENDPOINT`: URL of the Helos vector store API (default: http://localhost:8000)
- `SEARCH_API_PORT`: Port for the Search API server (default: 3001)
- `SEARCH_API_TIMEOUT`: Request timeout in milliseconds (default: 5000)

## Error Responses
The API uses standard HTTP status codes:

- `200`: Successful request
- `400`: Bad request (missing or invalid parameters)
- `404`: Endpoint not found
- `500`: Internal server error
- `504`: Gateway timeout (Helos service unavailable)

## Integration with Ilium
The Search API module integrates with the Ilium system through the Module Registry. It is automatically loaded during system initialization and exposes its functionality via HTTP endpoints.

## Development
To run the Search API module in development mode:

```bash
# Set environment variables
export HELIOS_ENDPOINT=http://localhost:8000
export SEARCH_API_PORT=3001

# Start Ilium with opencode mode
node src/index.js --mode opencode
```

The Search API will be available at `http://localhost:3001`.