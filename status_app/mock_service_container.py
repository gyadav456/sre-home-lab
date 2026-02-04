import uvicorn
from fastapi import FastAPI, HTTPException
import os
import random
import time
from pydantic import BaseModel

app = FastAPI()

SERVICE_NAME = os.getenv("SERVICE_NAME", "Mock Service")
FAILURE_RATE = float(os.getenv("FAILURE_RATE", "0.0"))
LATENCY_MIN = float(os.getenv("LATENCY_MIN", "0.01"))
LATENCY_MAX = float(os.getenv("LATENCY_MAX", "0.1"))
PORT = int(os.getenv("PORT", "8000"))

class HealthResponse(BaseModel):
    service: str
    status: str
    latency_ms: float

@app.get("/health", response_model=HealthResponse)
async def health_check():
    # Simulate latency
    latency = random.uniform(LATENCY_MIN, LATENCY_MAX)
    time.sleep(latency)
    
    # Simulate failure
    if random.random() < FAILURE_RATE:
        raise HTTPException(status_code=500, detail="Random failure triggered")
        
    return {
        "service": SERVICE_NAME,
        "status": "healthy",
        "latency_ms": round(latency * 1000, 2)
    }

@app.get("/")
async def root():
    return {"service": SERVICE_NAME, "status": "running"}

if __name__ == "__main__":
    print(f"Starting {SERVICE_NAME} on port {PORT}...")
    uvicorn.run(app, host="0.0.0.0", port=PORT)
