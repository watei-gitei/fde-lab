from __future__ import annotations

import json
import math
import os
import re
import urllib.request
import urllib.error
from collections import Counter
from dataclasses import dataclass, asdict
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
CORPUS_DIR = BASE_DIR / "corpus"
CHUNK_SIZE = 320
MIN_SCORE = 0.8
STOP_CHARS = set("的是了吗呢么怎如何为啊吧呀嘛")


@dataclass
class Chunk:
    id: str
    doc: str
    heading: str
    text: str


def _split_long(paragraph: str, size: int) -> list[str]:
    if len(paragraph) <= size:
        return [paragraph]
    out, start = [], 0
    while start < len(paragraph):
        out.append(paragraph[start:start + size])
        start += size
    return out


def _chunk_section(doc: str, heading: str, paragraphs: list[str], idx_counter: list[int]) -> list[Chunk]:
    chunks, buf = [], ""
    for p in paragraphs:
        for piece in _split_long(p, CHUNK_SIZE):
            if buf and len(buf) + len(piece) + 1 > CHUNK_SIZE:
                idx_counter[0] += 1
                chunks.append(Chunk(f"{doc}#c{idx_counter[0]}", doc, heading, buf))
                buf = piece
            else:
                buf = f"{buf}\n{piece}".strip()
    if buf:
        idx_counter[0] += 1
        chunks.append(Chunk(f"{doc}#c{idx_counter[0]}", doc, heading, buf))
    return chunks


def load_chunks(corpus_dir: Path = CORPUS_DIR) -> list[Chunk]:
    chunks: list[Chunk] = []
    counter = [0]
    for path in sorted(corpus_dir.glob("*.md")):
        heading, paras, title = "", [], path.stem
        for raw in path.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if line.startswith("# ") and not line.startswith("## "):
                title = line[2:].strip() or title
            elif line.startswith("## "):
                if paras:
                    chunks.extend(_chunk_section(title, heading, paras, counter))
                heading, paras = line[3:].strip(), []
            elif line and not line.startswith(">"):
                paras.append(line)
        if paras:
            chunks.extend(_chunk_section(title, heading, paras, counter))
    return chunks


def tokenize(text: str) -> list[str]:
    text = text.lower()
    tokens = re.findall(r"[a-z0-9_.]+", text)
    for run in re.findall(r"[\u4e00-\u9fff]+", text):
        if len(run) == 1:
            tokens.append(run)
        else:
            tokens.extend(run[i:i + 2] for i in range(len(run) - 1))
    return tokens


def _clean_tokens(text: str) -> list[str]:
    return [t for t in tokenize(text) if not (len(t) == 2 and (t[0] in STOP_CHARS or t[1] in STOP_CHARS))]


class BM25:
    def __init__(self, texts: list[str], k1: float = 1.5, b: float = 0.75):
        self.k1, self.b = k1, b
        self.tokenized = [tokenize(t) for t in texts]
        self.n = len(texts)
        self.avgdl = sum(len(t) for t in self.tokenized) / max(self.n, 1)
        self.df: Counter = Counter()
        for toks in self.tokenized:
            self.df.update(set(toks))

    def idf(self, term: str) -> float:
        df = self.df.get(term, 0)
        return math.log(1 + (self.n - df + 0.5) / (df + 0.5))

    def search(self, query: str, k: int = 3) -> list[tuple[int, float, int]]:
        q = _clean_tokens(query)
        if not q or not self.tokenized:
            return []
        scored = []
        for i, doc in enumerate(self.tokenized):
            if not doc:
                continue
            tf = Counter(doc)
            dl = len(doc)
            score, matched = 0.0, 0
            for term in set(q):
                f = tf.get(term, 0)
                if not f:
                    continue
                matched += 1
                denom = f + self.k1 * (1 - self.b + self.b * dl / self.avgdl)
                score += self.idf(term) * f * (self.k1 + 1) / denom
            if score > 0:
                scored.append((i, score, matched))
        scored.sort(key=lambda x: x[1], reverse=True)
        return scored[:k]


class RAGService:
    def __init__(self, corpus_dir: Path = CORPUS_DIR):
        self.chunks = load_chunks(corpus_dir)
        self.bm25 = BM25([f"{c.heading}\n{c.text}" for c in self.chunks])

    def corpus_stats(self) -> dict:
        docs: dict[str, int] = {}
        for c in self.chunks:
            docs[c.doc] = docs.get(c.doc, 0) + 1
        return {"documents": docs, "chunk_count": len(self.chunks)}

    def retrieve(self, question: str, top_k: int = 3) -> list[tuple[Chunk, float]]:
        q = _clean_tokens(question)
        if not q:
            return []
        need = 1 if len(q) == 1 else 2
        hits = self.bm25.search(question, k=max(top_k, 1))
        return [
            (self.chunks[i], s)
            for i, s, matched in hits
            if s >= MIN_SCORE and matched >= need
        ][:top_k]

    def ask(self, question: str, top_k: int = 3) -> dict:
        hits = self.retrieve(question, top_k)
        relevant = [(c, s) for c, s in hits if s >= MIN_SCORE]
        if not relevant:
            return {
                "question": question,
                "mode": "none",
                "found": False,
                "answer": "资料中没有找到相关内容，无法回答。",
                "sources": [],
            }
        mode, answer = self._generate(question, relevant)
        sources = [
            {
                "ref": i + 1,
                "doc": c.doc,
                "heading": c.heading,
                "score": round(s, 2),
                "preview": c.text[:80],
            }
            for i, (c, s) in enumerate(relevant)
        ]
        return {"question": question, "mode": mode, "found": True, "answer": answer, "sources": sources}

    def _generate(self, question: str, hits: list[tuple[Chunk, float]]) -> tuple[str, str]:
        api_key = os.getenv("DEEPSEEK_API_KEY", "").strip() or _read_dotenv("DEEPSEEK_API_KEY")
        if api_key:
            try:
                return "llm", self._call_llm(api_key, question, hits)
            except Exception as e:  # fall back to extract mode, never pretend
                text = self._extract_answer(hits)
                return "extract", f"（模型调用失败：{type(e).__name__}，以下为检索到的资料摘录）\n{text}"
        return "extract", self._extract_answer(hits)

    def _extract_answer(self, hits: list[tuple[Chunk, float]]) -> str:
        lines = ["（未配置 DEEPSEEK_API_KEY，未调用大模型，以下为检索到的资料原文摘录）"]
        for i, (c, _) in enumerate(hits):
            lines.append(f"\n[{i + 1}] {c.doc} · {c.heading}\n{c.text}")
        return "\n".join(lines)

    def _call_llm(self, api_key: str, question: str, hits: list[tuple[Chunk, float]]) -> str:
        base = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com").rstrip("/")
        model = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")
        context = "\n\n".join(
            f"[{i + 1}]（{c.doc} · {c.heading}）\n{c.text}" for i, (c, _) in enumerate(hits)
        )
        system = (
            "你是工程文档问答助手。只能依据下面提供的资料回答，"
            "资料里没有的信息必须回答“资料中没有相关内容”，不得编造。"
            "回答里用 [1][2] 标注引用的资料编号。\n\n资料：\n" + context
        )
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": question},
            ],
            "temperature": 0.2,
        }
        req = urllib.request.Request(
            base + "/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json", "Authorization": "Bearer " + api_key},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return data["choices"][0]["message"]["content"].strip()


def _read_dotenv(name: str) -> str:
    env_file = BASE_DIR / ".env"
    if not env_file.exists():
        return ""
    for line in env_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        if k.strip() == name:
            return v.strip().strip('"').strip("'")
    return ""
