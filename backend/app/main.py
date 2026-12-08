
from fastapi import FastAPI

# Create the FastAPI application
app = FastAPI(
    title="Sales CRM API",
    description="Backend for Sales CRM application",
    version="1.0.0"
)

# Root endpoint
@app.get("/")
def home():
    return {
        "message": "Welcome to Sales CRM API"
    }
