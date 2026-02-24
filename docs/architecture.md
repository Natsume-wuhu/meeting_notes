# API 架构说明

- 框架: FastAPI
- 编排: LangGraph
- 模型接入: Provider 抽象（Remote + Local）
- 存储: 本地文件
- 任务: 进程内异步队列（可替换 Redis/RQ）

## 目录职责
- `app/main.py`: HTTP 路由
- `app/service.py`: 业务服务与编排入口
- `app/providers.py`: ASR/LLM 统一接口及实现
- `app/workflow.py`: LangGraph 全流程图
- `app/storage.py`: 文件存储
- `app/jobs.py`: 异步任务管理
