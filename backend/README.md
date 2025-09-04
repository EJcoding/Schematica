# Schematica Backend

This backend provides an API for generating database schema blueprints and SQL from natural language descriptions.

## Requirements

- Python 3.10+
- [Ollama](https://ollama.com/) running with the required model (e.g., `llama3.1:8b` or `qwen2.5-coder:1.5b`)
- Install dependencies:

```sh
pip install fastapi uvicorn pydantic langchain_ollama langgraph
```

## Running the API

Start the FastAPI server:

```sh
uvicorn backend.api:app --reload
```

The API will be available at [http://localhost:8000](http://localhost:8000).

### Endpoints

- `POST /mvp_generate`  
  Request body:  
  ```json
  { "description": "Describe your app idea here" }
  ```
  Response:  
  ```json
  { "design": "...", "sql": "..." }
  ```

- `GET /`  
  Health check endpoint.

## Running [`mvp.py`](backend/mvp.py) Standalone

You can test the schema generation logic in the terminal:

```sh
python backend/mvp.py
```
or
```sh
python3 backend/mvp.py
```

You will be prompted to enter your app idea and see the generated design