# Day 1 - Hello FastAPI

FDE 90 天计划第 1 个月的第一个交付物：一个能被别人调用的 HTTP 接口服务。

## 接口

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/` | 服务信息 |
| GET | `/health` | 健康检查 |
| POST | `/echo` | 回显文本长度与前 50 字 |
| POST | `/review` | 简历诊断：有 `DEEPSEEK_API_KEY` 走 DeepSeek，没有则返回 mock |
| GET | `/docs` | 自动生成的接口文档（Swagger UI） |

## 本地跑

```bash
python -m venv .venv
.venv/Scripts/activate        # Git Bash: source .venv/Scripts/activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

## Docker

```bash
docker build -t fde-day1:0.2 .
docker run -d --name fde-day1 -p 8001:8000 fde-day1:0.2
curl http://127.0.0.1:8001/health
```

## 接 DeepSeek（可选）

在项目目录新建 `.env`（已在 .gitignore 中）：

```
DEEPSEEK_API_KEY=sk-你的key
```

重启服务后 `/review` 自动切到真实调用；不建 `.env` 就走 mock。
