# uvicorn backend.api:app --reload

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware
from backend.mvp import generate_schema

app = FastAPI(title="Schematica", description="AI Database Schema Generator")

# Enable CORS
origins = [
    "http://localhost",
    "http://localhost:8080",
    "http://localhost:5173",  # Vite default port
    "http://localhost:3000",  # React default port
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class InputSchema(BaseModel):
    description: str

class OutputSchema(BaseModel):
    design: str
    sql: str

@app.post("/mvp_generate", response_model=OutputSchema)
async def generate_endpoint(payload: InputSchema):
    try:
        if not payload.description.strip():
            raise HTTPException(status_code=400, detail="Description cannot be empty")
        
        result = generate_schema(payload.description)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating schema: {str(e)}")

# Optional: Health check endpoint
@app.get("/")
async def health_check():
    return {"status": "healthy"}