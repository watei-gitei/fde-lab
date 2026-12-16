# FDE Lab · 求职作品集

面向 FDE（Forward Deployed Engineer / AI 应用交付）岗位的 90 天实战记录。

| 项目 | 内容 | 技术 |
|---|---|---|
| [day1-fastapi](day1-fastapi/) | FastAPI 服务：`/review` 简历修改接口（有 key 调 DeepSeek，无 key 走 mock），Docker 镜像化 | FastAPI · Docker |
| [day2-rag](day2-rag/) | 工程文档问答：脱敏节选语料 → 切块 → BM25 检索 → 摘录/大模型回答，带出处、越界拒答 | FastAPI · RAG · BM25 |

## 进度

- 第 1 月：接口服务 + 容器化（已完成）
- 第 2 月：RAG 应用（进行中：最小闭环已完成）
- 第 3 月：Agent + MCP 工具调用（计划）

## 说明

- day2-rag 的 `corpus/` 为个人工程设计报告的**脱敏节选**，已删除姓名、学校、学号、指导教师等个人信息，且不是完整原稿。
- 所有项目均可本地运行，接口文档在各自服务的 `/docs`。
