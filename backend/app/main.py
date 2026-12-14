import logging

from fastapi import FastAPI

from app.routers import health, schema

logging.basicConfig(level=logging.INFO)

app = FastAPI(title="E-commerce API")

app.include_router(health.router)
app.include_router(schema.router)


@app.get("/")
def root():
    return {"message": "E-commerce API is running", "docs": "/docs"}