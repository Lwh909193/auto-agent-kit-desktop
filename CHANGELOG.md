# Changelog

## [0.1.0] — 2026-06-23

### 新增
- **AI 聊天** — 多 Provider 流式对话（OpenAI / DeepSeek / SiliconFlow / Ollama）
- **记忆系统** — 情景记忆（episodic）+ 语义记忆（semantic）+ 程序记忆（procedural），A-MEM Zettelkasten 链接
- **知识库** — 文件导入（PDF/TXT/MD）、文本粘贴、FTS5+BM25 混合搜索
- **技能库** — 技能录制、编辑、内置技能、技能执行 UI
- **任务管理** — 任务分解、计划执行、工具调用
- **Agent 引擎** — 计划执行模式、错误反射、工具路由
- **自进化引擎** — 模式追踪、错误学习、记忆整合、进化面板
- **仪表板** — 实时指标监控、系统状态
- **设置页面** — Provider 管理、Ollama 状态检测

### 技术架构
- Electron 42 + React 18 + Vite 5 前端
- Python FastAPI 后端（独立进程，端口 8456）
- SQLite 数据库（13 表，FTS5 全文搜索）
- IPC 桥接（preload → main → HTTP → Python）
- 零外部向量数据库依赖（纯 Python BM25 + FTS5）
- AutoAgentKit v0.3.0 核心模块集成

### 打包
- Windows NSIS 安装包（electron-builder）
- macOS DMG / Linux AppImage 支持
- Python 后端随包分发（extraResources）
