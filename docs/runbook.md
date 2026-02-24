# Runbook

## 开发启动
1. 启动 API
2. 启动 Web
3. 创建会议
4. 上传音频
5. 点击“一键生成”并观察 Job 状态

## 常见故障
- `audio file not found`: 先上传录音
- `transcript not found`: 先执行转写任务
- 远程模型失败: 检查 API URL/API Key
- 本地 Ollama 失败: 检查 `OLLAMA_URL` 和模型是否已拉取
