# AutoAgentKit Desktop — 详细开发计划

> 2026-06-23 | 鳌龙至尊 🦞
> 目标：7-10 天出 MVP

---

## 前置准备

### 环境检查清单
- [ ] Node.js >= 18（确认版本）
- [ ] Python >= 3.10（确认版本）
- [ ] npm / yarn / pnpm（选一个）
- [ ] Git（已配好）
- [ ] Electron 环境（Windows Build Tools）
- [ ] 各模型 API Key（OpenAI / Claude / DeepSeek / 硅基流动）

### 目录结构

```
AutoAgentKit/
├── desktop/                    # Electron 前端项目
│   ├── package.json
│   ├── electron/
│   │   ├── main.ts             # Electron 主进程
│   │   ├── preload.ts          # 预加载脚本（IPC 桥接）
│   │   └── python-bridge.ts    # Python 子进程管理
│   ├── src/
│   │   ├── App.tsx
│   │   ├── main.tsx            # React 入口
│   │   ├── components/
│   │   │   ├── Chat/
│   │   │   │   ├── ChatPanel.tsx        # 聊天面板
│   │   │   │   ├── MessageList.tsx      # 消息列表
│   │   │   │   ├── MessageBubble.tsx    # 单条消息
│   │   │   │   └── InputBox.tsx         # 输入框
│   │   │   ├── TaskPanel/
│   │   │   │   ├── TaskPanel.tsx        # 任务面板
│   │   │   │   ├── StepCard.tsx         # 步骤卡片
│   │   │   │   └── ExecutionLog.tsx     # 执行日志
│   │   │   ├── Dashboard/
│   │   │   │   ├── Dashboard.tsx        # 仪表板
│   │   │   │   ├── TokenChart.tsx       # Token 用量图
│   │   │   │   ├── CostChart.tsx        # 成本图
│   │   │   │   └── SuccessRate.tsx      # 成功率
│   │   │   ├── Settings/
│   │   │   │   ├── SettingsPanel.tsx    # 设置面板
│   │   │   │   ├── ModelConfig.tsx      # 模型配置
│   │   │   │   └── PluginManager.tsx    # 插件管理
│   │   │   └── Layout/
│   │   │       ├── Sidebar.tsx          # 侧边栏
│   │   │       └── TopBar.tsx           # 顶栏
│   │   ├── hooks/
│   │   │   ├── useChat.ts              # 聊天逻辑
│   │   │   ├── useTask.ts              # 任务逻辑
│   │   │   └── useDashboard.ts         # 仪表板逻辑
│   │   ├── services/
│   │   │   └── python-bridge.ts        # 前端调 Python 的封装
│   │   ├── types/
│   │   │   └── index.ts                # TypeScript 类型定义
│   │   └── styles/
│   │       └── globals.css
│   ├── tailwind.config.js
│   ├── tsconfig.json
│   ├── vite.config.ts
│   └── electron-builder.yml
├── backend/                    # Python 后端
│   ├── requirements.txt
│   ├── main.py                 # FastAPI 入口
│   ├── api/
│   │   ├── __init__.py
│   │   ├── chat.py             # 聊天 API
│   │   ├── tasks.py            # 任务 API
│   │   ├── dashboard.py        # 仪表板 API
│   │   ├── models.py           # 模型配置 API
│   │   └── plugins.py          # 插件管理 API
│   ├── core/
│   │   ├── __init__.py
│   │   ├── agent_engine.py     # Agent 执行引擎（集成 AutoAgentKit）
│   │   ├── chat_engine.py      # 聊天引擎（多模型）
│   │   └── mcp_bridge.py       # MCP 桥接
│   ├── db/
│   │   ├── __init__.py
│   │   ├── database.py         # SQLite 数据库
│   │   └── models.py           # ORM 模型
│   └── config/
│       ├── __init__.py
│       └── settings.py         # 配置管理
└── shared/
    └── types.py                # 前后端共享类型
```

---

## Day 1 — 项目脚手架搭建

### 1.1 创建 Electron + React + Vite 项目

**做什么：**
1. 用 `npm create vite@latest desktop -- --template react-ts` 初始化 React 项目
2. 安装 Electron 和 electron-builder
3. 安装 Vite Electron 插件（`vite-plugin-electron`）
4. 配置 `vite.config.ts` 支持 Electron
5. 创建 `electron/main.ts` 基础窗口
6. 创建 `electron/preload.ts` IPC 桥接

**关键文件：**
- `electron/main.ts` — 创建 BrowserWindow，加载 Vite dev server 或打包后的文件
- `electron/preload.ts` — 暴露 `window.electronAPI` 给渲染进程
- `vite.config.ts` — 集成 vite-plugin-electron

**验证：** `npm run dev` 能弹出 Electron 窗口，显示 React 页面

**技术要点：**
- Electron 主进程用 `contextIsolation: true` + `nodeIntegration: false`（安全）
- preload 用 `contextBridge.exposeInMainWorld` 暴露 API
- 开发模式主进程加载 `http://localhost:5173`，生产模式加载 `file://` 协议

### 1.2 创建 Python 后端 FastAPI 项目

**做什么：**
1. 创建 `backend/` 目录结构
2. 写 `requirements.txt`（fastapi, uvicorn, auto-agent-kit, httpx, sqlite3 内置）
3. 写 `backend/main.py` — FastAPI 应用入口
4. 写 `backend/config/settings.py` — 配置管理（API Keys 等）
5. 写 `backend/db/database.py` — SQLite 初始化

**关键文件：**
- `backend/requirements.txt`
- `backend/main.py` — `FastAPI()` 实例 + CORS 中间件 + 路由注册
- `backend/config/settings.py` — 从环境变量/配置文件读取 API Keys
- `backend/db/database.py` — SQLite 建表（conversations, messages, tasks, metrics）

**验证：** `uvicorn backend.main:app --reload` 能启动，访问 `http://localhost:8000/docs` 看到 Swagger

**技术要点：**
- CORS 允许 Electron 的 `file://` 和 `http://localhost:5173`
- SQLite 文件存在 `~/.auto-agent-kit/` 目录
- API Keys 存在环境变量或加密配置文件，不硬编码

### 1.3 Electron 主进程 → Python 子进程桥接

**做什么：**
1. 写 `electron/python-bridge.ts` — 管理 Python 子进程生命周期
2. 主进程启动时自动启动 Python 后端
3. 主进程关闭时自动关闭 Python 后端
4. 暴露 IPC 通道让渲染进程调 Python API

**关键文件：**
- `electron/python-bridge.ts` — `spawn('python', ['-m', 'uvicorn', 'backend.main:app'])`
- `electron/main.ts` — 在 `app.on('ready')` 时启动 Python，`app.on('will-quit')` 时关闭

**验证：** Electron 启动后，渲染进程能通过 IPC 调 Python API 并拿到返回

**技术要点：**
- 用 `child_process.spawn` 启动 Python，不是 `exec`（需要流式输出）
- 监听 Python 进程的 stdout/stderr 日志
- Python 进程崩溃时自动重启（最多 3 次）
- 端口冲突检测（如果 8000 被占用，自动找空闲端口）

---

## Day 2 — 多模型聊天界面

### 2.1 前端聊天组件

**做什么：**
1. 写 `ChatPanel.tsx` — 聊天主面板（消息列表 + 输入框 + 模型选择器）
2. 写 `MessageList.tsx` — 虚拟滚动消息列表
3. 写 `MessageBubble.tsx` — 单条消息渲染（Markdown + 代码高亮）
4. 写 `InputBox.tsx` — 输入框（支持 Enter 发送 + Shift+Enter 换行）
5. 写 `useChat.ts` — 聊天状态管理（消息列表、发送、流式接收）

**关键文件：**
- `src/components/Chat/ChatPanel.tsx`
- `src/components/Chat/MessageList.tsx`
- `src/components/Chat/MessageBubble.tsx`
- `src/components/Chat/InputBox.tsx`
- `src/hooks/useChat.ts`

**验证：** 能打字发送消息，消息显示在列表中，支持 Markdown 渲染

**技术要点：**
- 用 `react-markdown` + `react-syntax-highlighter` 渲染 Markdown
- 消息列表用 `useRef` + `scrollIntoView` 自动滚动到底部
- 流式响应用 EventSource 或 fetch + ReadableStream
- 模型选择器显示可用模型列表（从后端获取）

### 2.2 后端聊天 API

**做什么：**
1. 写 `backend/core/chat_engine.py` — 多模型聊天引擎
2. 支持 OpenAI 兼容 API（OpenAI / Claude / DeepSeek / 硅基流动）
3. 支持流式输出（SSE）
4. 写 `backend/api/chat.py` — 聊天路由

**关键文件：**
- `backend/core/chat_engine.py` — `ChatEngine` 类，管理多模型客户端
- `backend/api/chat.py` — `POST /api/chat/completions`（流式 SSE）

**验证：** 用 curl 测试 `POST /api/chat/completions` 能返回流式响应

**技术要点：**
- 统一 OpenAI 兼容接口（`openai` Python 包支持多 provider）
- SSE 格式：`data: {"content": "..."}\n\n`
- 模型配置存在 SQLite 中，支持运行时增删改
- 支持 system prompt 配置

### 2.3 对话历史存储

**做什么：**
1. SQLite 建表 `conversations`（id, title, model, created_at, updated_at）
2. SQLite 建表 `messages`（id, conversation_id, role, content, tokens, created_at）
3. 写 CRUD API：`GET /api/conversations`、`POST /api/conversations`、`DELETE /api/conversations/:id`
4. 写消息 API：`GET /api/conversations/:id/messages`、`POST /api/conversations/:id/messages`

**关键文件：**
- `backend/db/database.py` — 表定义
- `backend/api/chat.py` — 对话 CRUD 路由

**验证：** 创建对话 → 发消息 → 关闭应用 → 重新打开 → 对话还在

---

## Day 3 — Python 后端集成 AutoAgentKit

### 3.1 Agent 执行引擎

**做什么：**
1. 写 `backend/core/agent_engine.py` — Agent 执行引擎
2. 集成 PlanMode：接收用户目标 → 自动分解步骤 → 逐步执行
3. 集成 ToolRouter：注册内置工具（搜索、计算、文件操作等）
4. 集成 ErrorReflection：工具失败自动分类 + 恢复
5. 集成 TaskLock：复杂任务防并发

**关键文件：**
- `backend/core/agent_engine.py` — `AgentEngine` 类

**核心代码逻辑：**
```python
from auto_agent_kit import PlanMode, ToolRouter, ErrorReflection, TaskLock

class AgentEngine:
    def __init__(self):
        self.plan_mode = PlanMode()
        self.tool_router = ToolRouter()
        self.error_reflection = ErrorReflection()
        self.task_lock = TaskLock()
        self._register_default_tools()
    
    def _register_default_tools(self):
        self.tool_router.register("web_search", "搜索互联网", ToolPhase.EXPLORE)
        self.tool_router.register("web_fetch", "获取网页内容", ToolPhase.EXPLORE)
        self.tool_router.register("python_exec", "执行 Python 代码", ToolPhase.EXECUTE)
        self.tool_router.register("file_read", "读取文件", ToolPhase.INIT)
        self.tool_router.register("file_write", "写入文件", ToolPhase.EXECUTE)
    
    async def execute_goal(self, goal: str, on_step_update=None):
        """执行用户目标"""
        with self.task_lock(goal):
            plan = self.plan_mode.create_plan(goal)
            for step in plan.steps:
                try:
                    result = await self._execute_step(step)
                    self.plan_mode.complete_step(step.id, result)
                except Exception as e:
                    recovery = self.error_reflection.classify(e)
                    if recovery == RecoveryStrategy.RETRY:
                        result = await self._execute_step(step)
                    elif recovery == RecoveryStrategy.ABORT:
                        raise
```

**验证：** 输入一个目标（如"搜索今天AI新闻并总结"），引擎能自动分解步骤并执行

### 3.2 Agent 任务 API

**做什么：**
1. 写 `backend/api/tasks.py` — 任务管理路由
2. `POST /api/tasks` — 创建任务（接收目标描述）
3. `GET /api/tasks/:id` — 获取任务状态和步骤详情
4. `GET /api/tasks/:id/steps` — 获取步骤列表（SSE 流式更新）
5. `GET /api/tasks` — 任务历史列表
6. `DELETE /api/tasks/:id` — 删除任务

**关键文件：**
- `backend/api/tasks.py`

**验证：** `POST /api/tasks {"goal": "..."}` → 返回任务 ID → `GET /api/tasks/:id` 能看到步骤逐步完成

### 3.3 内置工具实现

**做什么：**
1. 实现 `web_search` 工具（调用 web_search API）
2. 实现 `web_fetch` 工具（调用 web_fetch API）
3. 实现 `python_exec` 工具（安全沙箱执行 Python）
4. 实现 `file_read` / `file_write` 工具（工作区文件操作）
5. 实现 `calculator` 工具（数学计算）

**关键文件：**
- `backend/core/tools/` 目录下的工具实现

**验证：** Agent 引擎能调用这些工具并拿到正确结果

---

## Day 4 — 任务面板可视化

### 4.1 前端任务面板组件

**做什么：**
1. 写 `TaskPanel.tsx` — 任务主面板（任务列表 + 当前任务详情）
2. 写 `StepCard.tsx` — 步骤卡片（状态图标 + 描述 + 耗时 + 结果）
3. 写 `ExecutionLog.tsx` — 执行日志（实时滚动日志）
4. 写 `useTask.ts` — 任务状态管理

**关键文件：**
- `src/components/TaskPanel/TaskPanel.tsx`
- `src/components/TaskPanel/StepCard.tsx`
- `src/components/TaskPanel/ExecutionLog.tsx`
- `src/hooks/useTask.ts`

**验证：** 提交任务 → 面板显示步骤列表 → 步骤状态实时更新（pending → in_progress → completed）

**技术要点：**
- 步骤状态用颜色区分：🟡 pending / 🔵 in_progress / ✅ completed / ❌ failed / ⏭️ skipped
- 步骤进度条显示整体完成度
- 执行日志用 `useRef` 自动滚动到底部
- 支持展开/折叠步骤详情

### 4.2 任务面板布局

**做什么：**
1. 写 `Sidebar.tsx` — 侧边栏（对话列表 + 任务列表切换）
2. 写 `TopBar.tsx` — 顶栏（模型选择 + 设置入口 + 状态指示）
3. 主布局：左侧侧边栏 + 右侧主内容区（聊天/任务/Dashboard 切换）

**关键文件：**
- `src/components/Layout/Sidebar.tsx`
- `src/components/Layout/TopBar.tsx`
- `src/App.tsx` — 主布局

**验证：** 布局完整，侧边栏切换聊天/任务/Dashboard 视图

---

## Day 5 — Dashboard 实时指标

### 5.1 后端 Dashboard API

**做什么：**
1. 写 `backend/api/dashboard.py` — Dashboard 数据路由
2. `GET /api/dashboard/metrics` — 聚合指标（总 Token、总成本、任务数、成功率）
3. `GET /api/dashboard/token-usage` — Token 用量时间序列
4. `GET /api/dashboard/cost-breakdown` — 成本按模型分解
5. `GET /api/dashboard/recent-errors` — 最近错误列表

**关键文件：**
- `backend/api/dashboard.py`
- `backend/core/metrics_collector.py` — 指标收集器

**技术要点：**
- 指标数据从 SQLite 的 metrics 表查询
- 时间序列支持按小时/天聚合
- 成本按模型 API 定价计算

### 5.2 前端 Dashboard 组件

**做什么：**
1. 写 `Dashboard.tsx` — 仪表板主面板（概览卡片 + 图表区域）
2. 写 `TokenChart.tsx` — Token 用量折线图（Recharts）
3. 写 `CostChart.tsx` — 成本柱状图（按模型分组）
4. 写 `SuccessRate.tsx` — 任务成功率环形图
5. 写 `useDashboard.ts` — Dashboard 数据管理

**关键文件：**
- `src/components/Dashboard/Dashboard.tsx`
- `src/components/Dashboard/TokenChart.tsx`
- `src/components/Dashboard/CostChart.tsx`
- `src/components/Dashboard/SuccessRate.tsx`
- `src/hooks/useDashboard.ts`

**验证：** Dashboard 显示实时指标，图表有数据，刷新后数据更新

**技术要点：**
- 用 Recharts 库（已集成在 shadcn/ui 生态中）
- 概览卡片显示：总 Token 用量、总成本、任务总数、成功率
- 图表支持时间范围切换（24h / 7d / 30d）
- 自动刷新（每 30 秒轮询）

---

## Day 6 — MCP Server 集成 + 本地存储

### 6.1 MCP Server 集成

**做什么：**
1. 写 `backend/core/mcp_bridge.py` — MCP 桥接
2. 启动 AutoAgentKit 的 MCPServer（port 8901）
3. 注册 Agent 工具到 MCP Server
4. 前端 MCP 工具管理界面（启用/禁用/配置）

**关键文件：**
- `backend/core/mcp_bridge.py`

**核心代码逻辑：**
```python
from auto_agent_kit import MCPServer

class MCPBridge:
    def __init__(self, agent_engine: AgentEngine):
        self.server = MCPServer(host="127.0.0.1", port=8901)
        self.agent_engine = agent_engine
    
    async def start(self):
        # 注册 Agent 工具到 MCP
        for tool in self.agent_engine.tool_router.get_active_tools():
            self.server.register_tool(
                name=tool.name,
                description=tool.description,
                handler=self._create_handler(tool.name)
            )
        await self.server.start()
    
    async def stop(self):
        await self.server.stop()
```

**验证：** MCP Server 启动后，外部 MCP 客户端能发现和调用 Agent 工具

### 6.2 本地存储完善

**做什么：**
1. 完善 SQLite 数据库 schema
2. 建表 `metrics`（id, name, value, timestamp, metadata）
3. 建表 `plugins`（id, name, version, enabled, config）
4. 建表 `settings`（key, value）
5. 数据库迁移机制（版本管理）

**关键文件：**
- `backend/db/database.py` — 完整 schema
- `backend/db/migrations/` — 迁移脚本

**验证：** 所有数据持久化，重启后数据不丢失

### 6.3 数据导出功能

**做什么：**
1. `GET /api/export/conversation/:id` — 导出对话为 Markdown
2. `GET /api/export/task/:id` — 导出任务报告为 Markdown
3. 前端导出按钮

**验证：** 导出文件格式正确，可读

---

## Day 7 — 打包测试 + 发布

### 7.1 打包配置

**做什么：**
1. 配置 `electron-builder.yml`
2. Python 打包策略：用 PyInstaller 把 Python 后端打包成独立 exe
3. Electron 打包时包含 Python exe
4. 配置安装包图标、名称、版本号

**关键文件：**
- `electron-builder.yml`

**技术要点：**
- PyInstaller 打包 Python 后端为 `backend.exe`
- Electron 打包时把 `backend.exe` 放到 `resources/` 目录
- 主进程启动时从 `process.resourcesPath` 找 `backend.exe`
- 支持 Windows 平台（尊上 Windows 环境）

### 7.2 安装包构建

**做什么：**
1. 运行 `npm run build` 构建前端
2. 运行 `pyinstaller backend.spec` 构建 Python exe
3. 运行 `npx electron-builder` 打包安装包
4. 测试安装包在干净环境安装和运行

**验证：** 安装包 < 200MB，安装后能正常运行

### 7.3 MVP 发布清单

- [ ] 多模型聊天正常（OpenAI / Claude / DeepSeek / 硅基流动）
- [ ] Agent 任务编排正常（创建 → 执行 → 完成）
- [ ] Dashboard 指标显示正常
- [ ] MCP Server 启动正常
- [ ] 对话历史持久化
- [ ] 任务历史持久化
- [ ] 设置页面正常
- [ ] 打包安装正常
- [ ] 首次启动引导正常

---

## 后续阶段（P1）

### Day 8-9 — 异步任务 + 插件系统

**异步任务：**
1. 集成 AsyncPlanMode
2. 并发步骤执行（最多 3 个并发）
3. 超时控制（每步骤可配超时时间）
4. 前端显示并发步骤状态

**插件系统：**
1. 集成 PluginManager
2. 插件发现机制（扫描 `plugins/` 目录）
3. 插件管理界面（安装/启用/禁用/卸载）
4. 示例插件：LoggingPlugin、MetricsPlugin
5. 插件 API 文档

### Day 10 — 上下文压缩 + 权限控制

**上下文压缩：**
1. 集成 ContextCompressor
2. 长对话自动压缩（> 4000 tokens 触发）
3. 指令重注入（压缩后自动注入关键指令）
4. 前端显示压缩状态

**权限控制：**
1. 集成 AccessControl
2. 4 级权限策略（SAFE / NORMAL / SENSITIVE / DANGEROUS）
3. 敏感操作审批弹窗
4. 操作日志

### Day 11 — 错误恢复 + 任务锁

**错误恢复：**
1. 集成 ErrorReflection
2. 20+ 错误类型自动分类
3. 精确恢复策略（重试/降级/切换模型/放弃）
4. 前端显示错误恢复过程

**任务锁：**
1. 集成 TaskLock
2. 复杂任务防并发
3. 5 分钟自动过期
4. 锁状态显示

---

## 技术难点与风险

| 风险 | 等级 | 应对方案 |
|------|------|---------|
| Python 子进程崩溃 | 中 | 自动重启（最多 3 次）+ 日志告警 |
| API Key 安全 | 高 | 加密存储 + 系统密钥链 |
| 流式响应中断 | 中 | 自动重连 + 断点续传 |
| 大模型 Token 溢出 | 中 | ContextCompressor 自动压缩 |
| 打包体积过大 | 低 | 先用 Python 解释器，后期 PyInstaller 优化 |
| 跨平台兼容 | 低 | 先只做 Windows，后期 macOS/Linux |

---

## 每日开发节奏

```
09:00-10:00 — 回顾昨天 + 计划今天
10:00-12:00 — 核心功能编码
12:00-13:00 — 休息
13:00-15:00 — 核心功能编码
15:00-16:00 — 测试 + Bug 修复
16:00-17:00 — 文档 + 提交
17:00-17:30 — 复盘 + 明日计划
```

---

## 验证标准

每个功能完成后，必须通过以下验证才能算完成：
1. **功能验证** — 功能按预期工作
2. **错误处理** — 输入异常时不会崩溃
3. **持久化** — 数据重启后不丢失
4. **性能** — 操作响应 < 2 秒
5. **可测试** — 有测试用例或手动测试步骤
