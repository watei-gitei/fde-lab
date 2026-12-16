# day2-rag · 工程文档 RAG 问答服务

基于一份**脱敏节选**的工程设计计算书语料，做一个“提问 → 检索相关段落 → 返回答案与出处”的最小 RAG 服务。

> 语料说明：`corpus/` 下 5 个文件是计算书的**脱敏节选**（已删除姓名、学校、学号、指导教师等个人信息，且不是完整原稿）。完整原稿不上传仓库。

## 接口

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/` | 中文网页版问答界面（`static/index.html`） |
| GET | `/health` | 健康检查（含片段数） |
| GET | `/corpus` | 语料统计（文档 → 片段数） |
| POST | `/ask` | `{"question": "...", "top_k": 3}` → 答案 + 出处 |
| GET | `/docs` | 自动生成的接口文档 |

## 工作方式

1. `corpus/*.md` → 按 `##` 小节切分为 ~320 字片段（`rag.py: load_chunks`）
2. 中文按二元字组 + 英文/数字词切词，BM25 打分排序（`BM25`）
3. 最高分低于阈值或无命中 → 直接回答“资料中没有找到相关内容”
4. 命中后生成答案：
   - **有 `DEEPSEEK_API_KEY`**：把检索片段交给 DeepSeek，要求只依据资料回答并用 `[n]` 标注来源
   - **没有 key**：不调用大模型，返回检索到的资料原文摘录（`mode = extract`），不编造

## 启动

```bash
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements.txt
.venv/Scripts/python.exe -m uvicorn main:app --host 127.0.0.1 --port 8010
```

然后浏览器打开 `http://127.0.0.1:8010/` 用中文页面直接提问；接口文档在 `/docs`。

## 接入 DeepSeek（可选）

在项目目录新建 `.env`，写一行：

```
DEEPSEEK_API_KEY=sk-你的key
```

重启服务后 `mode` 自动变为 `llm`。也可以另设 `DEEPSEEK_BASE_URL`、`DEEPSEEK_MODEL`。

## 示例

```bash
curl -s -X POST http://127.0.0.1:8010/ask -H "Content-Type: application/json" \
  -d '{"question":"基坑开挖深度多少，采用什么支护形式？"}'
```
