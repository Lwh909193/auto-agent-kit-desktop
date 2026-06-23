# AutoAgentKit Desktop

**AI Agent 操作台** — 聚合聊天 + 本地记忆系统 + 知识库 + 技能库 + 自进化引擎

完全本地运行，零外部依赖，所有数据存本地。

## 功能概览

| 模块 | 说明 |
|------|------|
| 💬 **聊天** | 多 Provider 流式对话（OpenAI / DeepSeek / SiliconFlow / Ollama） |
| 🧠 **记忆** | 情景记忆 + 语义记忆 + 程序记忆，A-MEM Zettelkasten 链接 |
| 📚 **知识库** | 文件导入（PDF/TXT/MD）、文本粘贴、FTS5+BM25 混合搜索 |
| 🔧 **技能库** | 技能录制、编辑、内置技能、技能执行 |
| 📋 **任务** | 任务分解、计划执行、工具调用 |
| 📊 **仪表板** | 实时指标监控、系统状态 |
| 🔄 **自进化** | 模式追踪、错误学习、记忆整合、进化面板 |

## 快速开始

### 下载安装包

从 [Releases](https://github.com/Lwh909193/auto-agent-kit-desktop/releases) 下载最新安装包。

### 从源码构建

```bash
# 1. 克隆仓库
git clone https://github.com/Lwh909193/auto-agent-kit-desktop.git
cd auto-agent-kit-desktop

# 2. 安装前端依赖
npm install

# 3. 安装 Python 依赖
cd backend
pip install -r requirements.txt
cd ..

# 4. 开发模式运行
npm run dev

# 5. 打包
npm run build:win   # Windows
npm run build:mac   # macOS
npm run build:linux # Linux
```

## 项目结构

```
AutoAgentKit-Desktop/
├── src/                    # Electron 前端
│   ├── main/              # 主进程（窗口管理 + IPC + 调度器）
│   ├── preload/           # IPC 桥接（安全上下文）
│   └── renderer/          # React UI（7 个标签页）
├── backend/               # Python 后端
│   ├── app/               # FastAPI 应用
│   │   ├── main.py        # API 入口
│   │   ├── database.py    # SQLite 数据库（13 表）
│   │   └── core/          # 核心模块
│   │       ├── chat_engine.py      # 聊天引擎
│   │       ├── memory_system.py    # 记忆系统
│   │       ├── knowledge_engine.py # 知识库引擎
│   │       ├── skill_system.py     # 技能系统
│   │       ├── agent_engine.py     # Agent 引擎
│   │       └── evolution_engine.py # 自进化引擎
│   ├── auto_agent_kit/    # AutoAgentKit v0.3.0 源码
│   ├── data/              # SQLite 数据库文件
│   ├── requirements.txt   # Python 依赖
│   └── run.py             # 后端启动脚本
├── resources/             # 打包资源
├── docs/                  # 文档
├── package.json
├── electron.vite.config.ts
├── electron-builder.yml
├── CHANGELOG.md
└── README.md
```

## 技术栈

- **前端**: Electron 42 + React 18 + Vite 5 + TypeScript
- **后端**: Python 3.14 + FastAPI + Uvicorn
- **数据库**: SQLite 3.50（FTS5 全文搜索）
- **AI 核心**: AutoAgentKit v0.3.0（计划执行 / 错误反射 / 工具路由 / 插件系统）
- **向量搜索**: 纯 Python BM25（零外部向量数据库依赖）

## 许可证

MIT
