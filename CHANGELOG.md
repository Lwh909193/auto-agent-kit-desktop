# 更新日志

## [0.1.0] — 2026-06-23

### 新增
- **AI 聊天** — 多 Provider 流式对话（OpenAI / DeepSeek / SiliconFlow / Ollama）
- **记忆系统** — 情景记忆 + 语义记忆 + 程序记忆，A-MEM Zettelkasten 链接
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
- AutoAgentKit 核心模块集成

### 打包
- Windows NSIS 安装包（electron-builder）
- macOS DMG / Linux AppImage 支持
- Python 后端随包分发（extraResources）

## [0.2.0] — 2026-06-30

### 新增
- **MCP 客户端集成** — 支持 stdio 和 SSE 传输，管理多个 MCP 服务器连接，工具缓存与 DB 持久化，自动转换为 OpenAI 工具格式（`mcp__{服务器}__{工具}`），前端管理面板（添加/编辑/删除/连接/断开）
- **网页浏览** — Electron `<webview>` 标签嵌入浏览，URL 导航栏，前进/后退/刷新按钮
- **对话搜索** — 后端 LIKE 模糊匹配搜索，200 字符预览截断，前端搜索栏 + 结果列表 + 点击导航到对应对话
- **导出/导入** — 单条对话导出（JSON）、全部对话导出、JSON 文件导入，Electron 文件对话框
- **本地模型管理** — Ollama 模型列表/详情/拉取/删除/运行中状态，优雅降级（Ollama 未运行时提示）
- **系统托盘** — Tray 图标 + 右键菜单（显示窗口/隐藏窗口/退出），关闭窗口改为隐藏到托盘
- **本地 LLM 引擎** — `llama-server` 子进程方案，自动找空闲端口，健康检查轮询，进程生命周期管理，7 个 API 端点（模型列表/状态/加载/卸载/聊天/模型目录/服务器可用性）
- **一键下载模型** — 3 个推荐模型（Qwen2.5-0.5B/1.5B/3B Q4_K_M），流式下载进度追踪，实时进度条，下载完自动刷新

### 优化
- 模型选择器新增 `local` Provider 选项
- 聊天工具流支持 MCP 工具调用
- 前端 7 个标签页全部可用
- 48+ API 路由全部就绪

### 修复
- Electron GPU 加速禁用（Windows 渲染进程崩溃）
- 渲染进程崩溃自动恢复（窗口重建 + 看门狗 30s 心跳）
- Python 后端 WatchFiles 不检测新文件问题

### 技术架构
- MCP 客户端引擎（`mcp` Python 包 v1.28.0）
- `llama-server` 子进程方案替代 `llama-cpp-python`（Python 3.14 兼容）
- 嵌入式推理引擎：`llama-server.exe` + `llama-server-impl.dll` 打包进安装包
- Electron `<webview>` 标签（`webviewTag: true`）
- 通用 HTTP IPC 方法（`get/post/del`）

### 打包
- 安装包大小：**107MB**（含嵌入式推理引擎 9.1MB）
- 首次启动一键下载推荐模型（Hugging Face 源）
- 完全离线可用（下载模型后）
