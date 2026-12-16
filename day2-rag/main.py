from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from rag import RAGService

BASE_DIR = Path(__file__).resolve().parent

app = FastAPI(
    title="工程文档问答服务（day2-rag）",
    version="0.2.0",
    description="基于脱敏节选工程设计报告的 RAG 问答服务：BM25 检索 + 摘录/大模型生成两种模式。",
)
rag = RAGService()


class AskRequest(BaseModel):
    question: str = Field(..., min_length=1, description="要问的问题")
    top_k: int = Field(3, ge=1, le=5, description="检索返回的片段数")


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(BASE_DIR / "static" / "index.html")


@app.get("/health", summary="健康检查")
def health():
    return {"status": "ok", "chunks": len(rag.chunks)}


@app.get("/corpus", summary="语料统计")
def corpus():
    return rag.corpus_stats()


@app.post("/ask", summary="提问")
def ask(req: AskRequest):
    return rag.ask(req.question.strip(), req.top_k)
