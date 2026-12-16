import json
import os
import urllib.request
from pathlib import Path

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(title="FDE Lab - Day 1", version="0.2.0")

BASE_DIR = Path(__file__).resolve().parent


def _load_env() -> None:
    """把同目录 .env 里的 KEY=VALUE 读进环境变量（不覆盖已存在的）。"""
    env_file = BASE_DIR / ".env"
    if not env_file.exists():
        return
    for line in env_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_env()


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


def _mock_review(text: str) -> dict:
    return {
        "mode": "mock",
        "score": 72,
        "issues": ["缺少量化成果", "经历写得像岗位职责，不像个人贡献"],
        "suggestions": [
            "每条经历按 STAR 写：情境 → 任务 → 行动 → 结果",
            "把「负责……」改成「做了……，结果……（带数字）」",
        ],
        "note": "未检测到 DEEPSEEK_API_KEY，返回演示数据；把 key 写进 .env 后重启即走真实调用。",
    }


def _deepseek_review(text: str) -> dict:
    api_key = os.environ["DEEPSEEK_API_KEY"]
    base_url = os.environ.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com").rstrip("/")
    payload = {
        "model": os.environ.get("DEEPSEEK_MODEL", "deepseek-chat"),
        "messages": [
            {
                "role": "system",
                "content": (
                    "你是简历诊断助手。只输出 JSON 对象："
                    "score(0-100 整数)、issues(字符串数组)、suggestions(字符串数组)。"
                ),
            },
            {"role": "user", "content": text},
        ],
        "temperature": 0.2,
        "response_format": {"type": "json_object"},
    }
    request = urllib.request.Request(
        f"{base_url}/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            body = json.loads(response.read().decode("utf-8"))
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=f"DeepSeek 调用失败: {exc}") from exc

    try:
        data = json.loads(body["choices"][0]["message"]["content"])
    except (KeyError, IndexError, json.JSONDecodeError) as exc:
        raise HTTPException(status_code=502, detail="DeepSeek 返回格式无法解析") from exc

    data["mode"] = "deepseek"
    return data


@app.post("/review")
def review(payload: TextIn):
    if os.environ.get("DEEPSEEK_API_KEY", "").strip():
        return _deepseek_review(payload.text)
    return _mock_review(payload.text)
