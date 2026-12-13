from fastapi import FastAPI
from app.routers import payments


app = FastAPI(
    title="HTTP.LOL API",
    description="Backend API for HTTP.LOL",
    version="1.0.0"
)

app.include_router(payments.router)
@app.get("/health", tags=["Health"])
def health_check():
    return {
        "status": "healthy"
    }