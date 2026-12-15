from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="FDE Lab - Day 1", version="0.1.0")


class TextIn(BaseModel):
    text: str


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/")
def home():
    return {"service": "hello-api", "day": 1, "docs": "/docs"}


@app.post("/echo")
def echo(payload: TextIn):
    return {"length": len(payload.text), "preview": payload.text[:50]}
