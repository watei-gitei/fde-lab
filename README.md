# Day 1 - Hello FastAPI

FDE 90 天计划第 1 个月的第一个交付物：一个能被别人调用的 HTTP 接口服务。

## 跑起来

```bash
python -m venv .venv
.venv/Scripts/activate        # Git Bash: source .venv/Scripts/activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

## 验收

- 浏览器打开 http://127.0.0.1:8000/ 看到 JSON
- 打开 http://127.0.0.1:8000/docs 看到自动生成的接口文档

## 下一步

1. 接入 DeepSeek API，把 /echo 换成真正做事的接口
2. 用 Docker 打包
