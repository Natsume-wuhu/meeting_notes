# 项目规划（会议自动纪要 Agent）

## 1. 目标
构建一个会议自动纪要 Agent 应用，覆盖会议管理、录音转写、纪要生成三个主流程，并兼容远程 API 与本地模型部署。

## 2. 技术栈与版本
- 前端：React + Ant Design + Vite
- 后端：Python + FastAPI
- 智能体编排：LangChain + LangGraph
- 版本约束（当前项目）
  - `langchain==1.2.0`
  - `langgraph==1.0.8`

参考文档：
- LangChain Python 文档：https://docs.langchain.com/oss/python/langchain/overview

说明：截至 2026-02-17，PyPI 上 `langchain` 最新为 `1.2.10`，`langgraph` 最新为 `1.0.8`；项目中按你的要求将 LangChain 锁定为 `1.2.0`，LangGraph 使用当前可用最新稳定版本 `1.0.8`。

## 3. 功能范围
### 3.1 前端
- 会议列表：创建会议、查看会议状态（录音/转写/纪要）。
- 会议详情：上传录音、触发转写、触发纪要生成、一键全流程、查看任务状态。
- 内容展示：转写文本、标准纪要结构化内容。

### 3.2 后端
- 会议管理 API：创建/查询会议。
- 文件管理 API：上传会议录音。
- 任务 API：提交异步任务、查询任务状态。
- 数据读取 API：读取转写结果与纪要结果。

### 3.3 Agent 流程
- LangGraph 工作流：`transcribe -> summarize`。
- Provider 抽象层：
  - ASR：远程 API / 本地（Whisper/FunASR 预留）
  - LLM：远程 API / 本地（Ollama）

## 4. 项目结构
```text
meeting-notes/
├─ apps/
│  ├─ web/                 # React 前端
│  └─ api/                 # FastAPI + LangGraph 后端
├─ packages/
│  ├─ shared-schemas/      # 纪要 JSON Schema
│  └─ prompt-templates/    # 纪要提示词模板
├─ data/                   # 本地文件存储
├─ docs/                   # 架构、API、运行说明、规划文档
└─ ops/env/.env.example    # 环境变量模板
```

## 5. 数据与产物
每个会议按目录隔离存储：
- `audio/source.*`
- `transcript/transcript.v1.json`
- `summary/summary.standard.v1.json`

## 6. 任务与状态
- 任务类型：
  - `TRANSCRIBE_JOB`
  - `SUMMARY_JOB`
  - `FULL_PIPELINE_JOB`
- 状态：
  - `PENDING`
  - `RUNNING`
  - `SUCCEEDED`
  - `FAILED`
  - `RETRYING`

## 7. 标准纪要输出
输出字段固定：
- `abstract`
- `topics[]`
- `decisions[]`
- `action_items[]`（task/owner/due_date/priority）
- `risks[]`

并通过 `packages/shared-schemas/meeting-summary.schema.json` 做结构校验。

## 8. 迭代路线
- V1（当前）：本地文件存储 + 单用户无登录 + 标准模板纪要。
- V2：PostgreSQL + 对象存储，完善重试策略与可观测性。
- V3：权限体系、多模板策略、实时流式转写、人工审阅流。
