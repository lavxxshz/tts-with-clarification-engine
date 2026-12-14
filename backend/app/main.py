import logging

import os
from fastapi.middleware.cors import CORSMiddleware

from fastapi import FastAPI

from app.routers import health, schema, query, chat

logging.basicConfig(level=logging.INFO)

app = FastAPI(title="E-commerce API")

allowed_origins = os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(query.router)

app.include_router(health.router)

app.include_router(schema.router)

app.include_router(chat.router)


@app.get("/")
def root():
    return {"message": "E-commerce API is running", "docs": "/docs"}