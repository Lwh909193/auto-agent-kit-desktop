# AutoAgentKit Desktop — 完整独立客户端开发计划

> 2026-06-23 | 鳌龙至尊 🦞
> 定位：AI Agent 操作台 + 本地记忆库 + 学习资料库 + 技能库 + 自我进化
> 原则：零外部依赖，完整独立客户端

---

## 一、架构总览

```
┌─────────────────────────────────────────────────────────────────┐
│                      Electron 桌面壳                            │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  @electron/llm (本地 GGUF 推理引擎) — 用户自选模型       │  │
│  │  - 加载用户下载的 GGUF 模型文件                          │  │
│  │  - 纯本地推理，零外部 API 依赖                           │  │
│  │  - 支持流式输出，不阻塞主进程                             │  │
│  │  - 用户自行选择模型下载链接（不内置模型文件）            │  │
│  └──────────────────────────────────────────────────────────┘  │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │                  React 前端                               │  │
│  │  ┌──────┐  ┌──────────┐  ┌──────────┐  ┌────────────┐  │  │
│  │  │ 聊天  │  │ 任务面板  │  │ 知识库   │  │ 模型管理   │  │  │
│  │  └──────┘  └──────────┘  └──────────┘  └────────────┘  │  │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────────────┐  │  │
│  │  │ Dashboard│  │ 技能工坊  │  │ 自我进化面板    │  │  │
│  │  └──────────┘  └──────────┘  └──────────────────┘  │  │
│  └──────────────────────┬───────────────────────────────┘  │
│                         │ IPC                               │
│  ┌──────────────────────▼───────────────────────────────┐  │
│  │              Electron 主进程                          │  │
│  │  - 窗口管理  - 文件系统  - Python 子进程管理          │  │
│  │  - @electron/llm 模型加载/卸载管理                    │  │
│  └──────────────────────┬───────────────────────────────┘  │
└─────────────────────────┼──────────────────────────────────┘
                          │ stdio / HTTP
┌─────────────────────────▼──────────────────────────────────┐
│                   Python 后端 (FastAPI)                     │
│                                                             │
│  ┌──────────────────────────────────────────────────────┐  │
│  │              Agent 执行引擎                           │  │
│  │  PlanMode | ToolRouter | ErrorReflection | TaskLock  │  │
│  └──────────────────────────────────────────────────────┘  │
│  ┌──────────────────────────────────────────────────────┐  │
│  │              记忆系统 (A-MEM 融合版)                  │  │
│  │  情景记忆 | 语义记忆 | 程序记忆 | Zettelkasten 链接  │  │
│  │  记忆进化：新记忆加入时自动更新已有记忆              │  │
│  └──────────────────────────────────────────────────────┘  │
│  ┌──────────────────────────────────────────────────────┐  │
│  │              知识库引擎 (Knowledge Engine)            │  │
│  │  文档导入 | 自动分块 | FTS5 全文搜索 | 语义搜索      │  │
│  │  (可选: Qwen3-Embedding-0.6B 增强语义搜索)           │  │
│  └──────────────────────────────────────────────────────┘  │
│  ┌──────────────────────────────────────────────────────┐  │
│  │              技能系统 (Skill System)                  │  │
│  │  技能注册 | 技能编辑器 | 工作流录制 | 技能市场       │  │
│  └──────────────────────────────────────────────────────┘  │
│  ┌──────────────────────────────────────────────────────┐  │
│  │              自我进化引擎 (Self-Evolution)            │  │
│  │  模式追踪 | 自动整合 | 错误学习 | 性能优化           │  │
│  └──────────────────────────────────────────────────────┘  │
│  ┌──────────────────────────────────────────────────────┐  │
│  │              本地向量引擎 (Local Vector Engine)       │  │
│  │  TF-IDF + BM25 + 轻量词向量 (零依赖兜底)             │  │
│  │  + 可选 Qwen3-Embedding-0.6B (用户选择安装)          │  │
│  └──────────────────────────────────────────────────────┘  │
│  ┌──────────────────────────────────────────────────────┐  │
│  │              SQLite 数据库 (单文件)                   │  │
│  │  对话 | 记忆 | 知识 | 技能 | 指标 | 配置             │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

---

## 二、五大核心系统详解

### 2.1 本地长期记忆库（Memory System）

**三层记忆架构：**

| 记忆类型 | 存什么 | 存储方式 | 召回方式 |
|---------|--------|---------|---------|
| **情景记忆** | 对话记录、任务历史、事件日志 | SQLite 时序表 | 时间范围 + 关键词 |
| **语义记忆** | 重要事实、用户偏好、学到的知识 | SQLite + 向量索引 | 语义相似度搜索 |
| **程序记忆** | 技能流程、工具用法、操作模式 | SQLite + 文件 | 按名称/标签检索 |

**自动整合机制：**
- 每 N 条新消息 → 自动提取关键事实 → 写入语义记忆
- 每日自动整合：将当日情景记忆提炼为摘要
- 相似记忆自动合并（相似度 > 0.85）
- 过期记忆自动归档（30 天未访问）

**前端界面：**
- 记忆浏览面板（按时间/类型/标签筛选）
- 记忆搜索（全文 + 语义）
- 记忆编辑（手动添加/修改/删除）
- 记忆整合状态显示

### 2.2 学习资料库（Knowledge Base）

**支持格式：**
- 文本：MD、TXT、CSV
- 文档：PDF（用 PyMuPDF 纯本地解析）
- 代码：PY、JS、TS、JSON、YAML
- 图片：OCR 提取文字（用 pytesseract 或内置引擎）

**处理流程：**
```
导入文件 → 自动检测格式 → 文本提取 → 智能分块
    → 向量化索引 → 存入知识库 → 可搜索
```

**搜索方式：**
- 全文搜索（SQLite FTS5）
- 语义搜索（本地 BM25 + 词向量）
- 混合搜索（两种结果加权合并）
- 标签筛选

**前端界面：**
- 知识库浏览（文件夹树 + 文件列表）
- 文档阅读器（内置 Markdown 渲染）
- 搜索面板（搜索框 + 结果列表 + 相似度排序）
- 导入面板（拖拽导入 + 批量导入）

### 2.3 技能库（Skill Library）

**技能结构：**
```json
{
  "name": "技能名称",
  "description": "技能描述",
  "version": "1.0.0",
  "type": "builtin | user | imported",
  "steps": [
    {"step": 1, "action": "工具调用", "params": {...}},
    {"step": 2, "action": "LLM 调用", "prompt": "..."},
    {"step": 3, "action": "条件判断", "condition": "..."}
  ],
  "tools": ["web_search", "file_read", "python_exec"],
  "tags": ["搜索", "分析", "报告"],
  "usage_count": 0,
  "avg_duration_ms": 0
}
```

**技能来源：**
- **内置技能**：AutoAgentKit 预装（搜索、分析、代码执行等）
- **用户录制**：操作完成后自动录制为技能模板
- **手动编辑**：技能工坊可视化编辑
- **导入技能**：从文件/剪贴板导入

**前端界面：**
- 技能列表（分类 + 搜索 + 排序）
- 技能工坊（可视化步骤编辑器）
- 技能录制（执行完成后一键保存为技能）
- 技能使用统计

### 2.4 自我进化引擎（Self-Evolution Engine）

**四大进化能力：**

| 能力 | 怎么做 | 触发条件 |
|------|--------|---------|
| **模式学习** | 追踪重复操作模式 → 自动生成技能建议 | 同一操作出现 3 次 |
| **错误学习** | 分析错误模式 → 优化错误处理策略 | 同类错误出现 2 次 |
| **记忆整合** | 定期整合情景记忆 → 提炼为语义记忆 | 每 50 条新消息 / 每日 |
| **性能优化** | 追踪执行时间 → 识别瓶颈 → 优化建议 | 任务完成时 |

**自进化循环：**
```
收集数据 → 分析模式 → 生成建议 → 用户确认 → 应用改进
    ↑                                            │
    └──────────────── 持续循环 ──────────────────┘
```

**前端界面：**
- 进化面板（学习统计、建议列表、改进历史）
- 模式可视化（使用频率热图、时间线）
- 建议审批（接受/拒绝/修改建议）

### 2.5 本地向量引擎（Local Vector Engine）

**零外部依赖的向量搜索方案：**

| 组件 | 技术选型 | 理由 |
|------|---------|------|
| **全文搜索** | SQLite FTS5 | 内置，零依赖 |
| **关键词权重** | TF-IDF（纯 Python 实现） | 无外部依赖 |
| **排序增强** | BM25（纯 Python 实现） | 比 TF-IDF 更准 |
| **词向量** | 内置轻量词向量（~10MB） | 本地加载，无 API 调用 |
| **相似度计算** | Cosine Similarity | 纯数学运算 |

**为什么不用外部向量数据库：**
- ChromaDB / Qdrant → 需要额外安装，增加依赖
- OpenAI Embeddings → 需要 API Key，违反零依赖原则
- sentence-transformers → 模型太大（~500MB），不适合打包

**我们的方案：**
1. 主搜索用 SQLite FTS5（全文搜索，速度极快）
2. 排序用 BM25（比简单 LIKE 查询准 3-5 倍）
3. 语义增强用内置轻量词向量（约 10MB，打包在资源里）
4. 混合搜索 = FTS5 结果 × BM25 权重 + 词向量相似度 × 权重

---

## 三、完整开发计划（14 天）

### Phase 1：基础架构（Day 1-4）

#### Day 1a — 前端脚手架 + IPC 桥接

**1.1 Electron + React + Vite 项目（用 electron-vite）**
- `npm create @electron-vite` 初始化（比 vite-plugin-electron 更完整的构建工具）
- 选 React + TypeScript 模板
- `electron/main.ts` — BrowserWindow 创建
- `electron/preload.ts` — IPC 桥接
- 开发模式热重载：主进程改动自动重启，前端改动 Vite HMR

**1.2 Electron → Python 桥接**
- `electron/python-bridge.ts` — spawn Python 子进程
- 生命周期管理（启动/关闭/崩溃重启）
- 端口自动检测（避免与已有服务冲突）
- 开发模式：Python 改动自动重启

**1.3 统一错误处理层**
- 后端：全局异常处理器，返回统一 JSON 格式
- 前端：错误边界组件 + 用户友好的错误提示
- 本地 LLM 加载失败 → 自动回退到云端 API

**验证：** Electron 窗口弹出 + Python 后端启动 + 热重载正常

---

#### Day 1b — Python 后端 + 数据库

**1.4 Python 后端 FastAPI**
- `backend/` 目录结构
- `requirements.txt`：
  - `fastapi`、`uvicorn[standard]`（ASGI 服务器）
  - 内置 `sqlite3`（Python 3.12+ 自带 FTS5，无需额外依赖）
  - `PyMuPDF`（PDF 解析）
  - `auto-agent-kit==0.3.0`（核心 Agent 引擎）
  - `pypinyin`（中文拼音，备选搜索增强）
- `backend/main.py` — FastAPI 实例 + CORS
- `backend/config/settings.py` — 配置管理

**1.5 SQLite 数据库初始化**
- 完整 schema（所有表一次性建好）
- 数据库迁移机制
- FTS5 可用性检测：如不可用，自动降级到 LIKE 搜索

**1.6 安全沙箱（Python 执行）**
- 使用 `subprocess` + 资源限制（内存/CPU/时间）
- 不在后端进程内直接 `exec()`

**验证：** Python 后端启动 + 数据库初始化成功 + FTS5 可用

---

#### Day 2 — 多模型聊天引擎 + 本地 LLM 推理

**2.1 聊天 API（后端）**
- `ChatEngine` 类 — 统一 OpenAI 兼容接口
- 支持 OpenAI / Claude / DeepSeek / 硅基流动 / 本地 Ollama
- SSE 流式输出
- `POST /api/chat/completions`

**2.2 本地 LLM 推理（Electron 主进程）**
- **首选：** `@electron/llm`（Electron 官方包，预编译二进制，最简集成）
  - `electron/llm-manager.ts` — 模型加载/卸载/推理管理
  - 使用 Chromium utility process 加载 GGUF 模型，不阻塞主进程
  - IPC 接口：`llm:load` / `llm:unload` / `llm:chat` / `llm:list-models`
  - 渲染进程通过 preload 桥接调用
- **备选：** `node-llama-cpp`（`@electron/llm` 底层依赖，更稳定）
  - 如果 `@electron/llm` 有问题，直接使用 `node-llama-cpp`
  - 需要 `electron-rebuild` 编译原生模块
- **兜底：** 通过 Ollama API 调用本地模型（用户已装 Ollama 时自动检测）

**2.3 模型下载管理器**
- `ModelDownloader.tsx` — 内置模型下载器，不依赖用户去 HuggingFace 手动下载
- 推荐模型列表（卡片形式，含名称/大小/硬件要求/用途）：
  | 模型 | 大小 | 硬件要求 | 用途 |
  |------|------|---------|------|
  | Qwen3-1.5B Q4 | ~1GB | 4GB RAM | 基础聊天 |
  | Qwen3-Coder-1.5B Q4 | ~1GB | 4GB RAM | 代码辅助 |
  | GLM-4-9B Q4 | ~5GB | 8GB RAM | 强推理 |
  | Qwen3-8B Q4 | ~5GB | 8GB RAM | 全能 |
- 一键下载（从 HuggingFace / ModelScope 镜像）
- 下载进度条 + 断点续传
- 下载完成后自动加载
- 模型管理：查看已下载模型、删除模型

**2.4 模型管理界面**
- `ModelManager.tsx` — 模型来源切换（云端 API / 本地 GGUF / Ollama）
- 模型加载状态显示（加载中/已加载/未加载/加载失败）
- 模型参数配置（context size、GPU layers）
- 加载失败提示 + 自动回退到云端 API

**2.5 统一模型接口**
```typescript
interface LLMProvider {
  name: string;
  type: 'cloud' | 'local' | 'ollama';
  models: () => Promise<ModelInfo[]>;
  chat: (params: ChatParams) => AsyncIterable<Chunk>;
}
```
- 三种 Provider 统一接口，对用户透明
- 自动检测本地 Ollama 服务（可选）

**2.6 聊天界面（前端）**
- `ChatPanel.tsx` — 聊天主面板
- `MessageList.tsx` — 消息列表 + 自动滚动
- `MessageBubble.tsx` — Markdown 渲染
- `InputBox.tsx` — Enter 发送 / Shift+Enter 换行
- `useChat.ts` — 聊天状态管理

**2.7 对话管理**
- SQLite 表：`conversations` + `messages`
- CRUD API：对话创建/列表/删除
- 对话标题自动生成（取第一条消息）

**验证：** 多模型聊天正常，本地 GGUF 模型可下载/加载/推理，加载失败自动回退，对话持久化

---

#### Day 3 — 本地向量引擎 + 全文搜索 + 可选语义搜索

**3.1 全文搜索（SQLite FTS5）**
- `knowledge_fts` 虚拟表
- 文档内容自动索引
- `MATCH` 查询 + 排序
- **FTS5 不可用降级：** 检测到 FTS5 不可用时，自动降级到 `LIKE` 搜索

**3.2 BM25 排序实现**
- 纯 Python BM25 实现
- 词频统计 + 逆文档频率
- 文档长度归一化

**3.3 搜索增强层（三层递进）**

| 层级 | 方案 | 大小 | 依赖 | 用户操作 |
|------|------|------|------|---------|
| **L0 零依赖** | FTS5 + BM25 | 0MB | 无 | 开箱即用 |
| **L1 轻量增强** | bge-small-zh ONNX 量化版 | ~30MB | `optimum` + `onnxruntime` | 可选打包或自动下载 |
| **L2 高级增强** | Qwen3-Embedding-0.6B | ~600MB | `sentence-transformers` | 用户按需安装 |

**L1 bge-small-zh ONNX 方案：**
- BAAI 出品的中文嵌入模型，384 维
- ONNX 量化版仅 ~30MB，比词向量平均池化准得多
- 使用 `optimum` + `onnxruntime` 推理，纯 Python 包
- 可选打包进安装包，或首次使用时自动下载
- 替换原计划的自制词向量方案（10MB 词向量覆盖率和质量太差）

**3.4 Qwen3-Embedding 语义搜索（L2 可选增强）**
- `POST /api/search/enable-semantic` — 启用语义搜索
- 检测 `sentence-transformers` 是否已安装
- 如未安装 → 提示用户安装（提供 pip 命令 + 模型下载链接）
- 用户选择启用后 → 自动下载 Qwen3-Embedding-0.6B 模型
- 语义搜索精度大幅提升（MTEB 64.33）

**3.5 混合搜索 API**
- `POST /api/search` — 混合搜索接口
- 参数：query、types（knowledge/memory/skill）、limit、semantic（可选布尔）
- 返回：结果列表 + 相似度分数 + 来源类型 + 搜索方式（fts/bm25/semantic/bge）
- 自动选择最高可用层级（L2 > L1 > L0）

**验证：** 导入文档 → 搜索 → 返回相关结果；可选语义搜索正常切换；FTS5 不可用时降级正常

---

### Phase 2：记忆系统 + 知识库（Day 4-6）

#### Day 4 — 本地长期记忆库（A-MEM 融合版）

**4.1 情景记忆（Episodic Memory）**
- SQLite 表：`episodic_memory`（id, type, content, metadata, created_at）
- 自动记录：每次对话、每个任务执行、每个事件
- 查询 API：按时间范围/类型/关键词

**4.2 语义记忆（Semantic Memory）— A-MEM Zettelkasten 增强**
- SQLite 表：`semantic_memory`（id, fact, keywords, tags, context, importance, access_count, created_at, updated_at）
- 关键事实提取：对话中提取重要信息
- 重要性评分：根据提及次数、用户反馈
- **A-MEM 增强：**
  - 每条记忆包含结构化属性（上下文描述、关键词、标签）
  - 记忆之间自动建立关联链接（Zettelkasten 风格）
  - 新记忆加入时，自动更新相关已有记忆的上下文（记忆进化）
  - 记忆形成可导航的知识网络

**4.3 程序记忆（Procedural Memory）**
- SQLite 表：`procedural_memory`（id, name, description, steps_json, tags, usage_count）
- 技能执行记录
- 工具使用模式

**4.4 记忆整合引擎**
- `MemoryConsolidator` 类
- 新消息到达 → 提取关键事实 → 写入语义记忆
- 每日定时整合：情景记忆 → 摘要
- 相似度检测：> 0.85 自动合并
- 过期清理：30 天未访问 → 归档
- **A-MEM 增强：** 记忆整合时自动建立/更新关联链接

**4.5 记忆管理 API + 前端**
- `GET /api/memory` — 记忆列表（分页 + 筛选）
- `GET /api/memory/search` — 记忆搜索
- `GET /api/memory/:id/links` — 记忆关联网络
- `POST /api/memory` — 手动添加记忆
- `DELETE /api/memory/:id` — 删除记忆
- 前端：记忆浏览面板 + 关联网络可视化

**验证：** 聊天后自动提取记忆 → 搜索能召回 → 整合正常 → 关联链接自动建立

---

#### Day 5 — 学习资料库

**5.1 文档导入引擎**
- `DocumentImporter` 类
- 格式检测 + 文本提取
  - MD/TXT：直接读取
  - PDF：PyMuPDF 提取
  - 代码文件：语法高亮 + 提取
- 智能分块：按标题/段落/代码块分割
- 分块大小：~500 tokens/块

**5.2 知识库索引**
- SQLite 表：`knowledge_docs`（id, path, title, type, size, created_at）
- SQLite 表：`knowledge_chunks`（id, doc_id, content, heading, chunk_index, tokens）
- FTS5 全文索引
- 标签系统：`knowledge_tags`（id, chunk_id, tag）

**5.3 知识库 API + 前端**
- `POST /api/knowledge/import` — 导入文档（支持拖拽）
- `GET /api/knowledge` — 文档列表
- `GET /api/knowledge/:id` — 文档详情 + 分块
- `DELETE /api/knowledge/:id` — 删除文档
- `POST /api/knowledge/search` — 混合搜索
- 前端：知识库浏览 + 阅读器 + 搜索面板

**验证：** 导入 PDF/MD → 自动分块 → 搜索召回

---

#### Day 6 — 记忆 + 知识库前端完善

**6.1 知识库浏览界面**
- 文件夹树（按导入路径组织）
- 文件列表（缩略图 + 文件名 + 类型 + 大小 + 日期）
- 内置阅读器（Markdown 渲染 + 代码高亮）
- 分块视图（显示每个分块内容）

**6.2 搜索面板**
- 搜索框（支持实时搜索）
- 结果列表（标题 + 摘要 + 相似度 + 来源）
- 筛选器（按类型/标签/日期）
- 结果高亮（匹配关键词）

**6.3 记忆面板**
- 时间线视图（按日期分组）
- 类型筛选（情景/语义/程序）
- 重要性排序
- 手动添加/编辑记忆

**验证：** 完整知识库体验，搜索流畅

---

### Phase 3：技能系统 + Agent 引擎（Day 7-9）

#### Day 7 — 技能库系统

**7.1 技能定义与存储**
- SQLite 表：`skills`（id, name, description, version, type, steps_json, tools_json, tags, usage_count, created_at, updated_at）
- 技能 schema 验证
- 版本管理

**7.2 内置技能**
- `web_search` — 搜索互联网并返回结果
- `web_fetch` — 获取网页内容
- `python_exec` — 安全沙箱执行 Python
- `file_read/write` — 文件操作
- `knowledge_search` — 知识库搜索
- `memory_query` — 记忆查询
- `summarize` — 文本摘要
- `translate` — 翻译

**7.3 技能录制**
- 任务执行完成后 → 提取步骤 → 生成技能模板
- 用户确认 → 保存为技能
- 技能模板编辑（修改步骤/参数/提示词）

**7.4 技能 API + 前端**
- `GET /api/skills` — 技能列表
- `POST /api/skills` — 创建技能
- `PUT /api/skills/:id` — 更新技能
- `DELETE /api/skills/:id` — 删除技能
- `POST /api/skills/:id/execute` — 执行技能
- 前端：技能列表 + 技能工坊（可视化编辑器）

**验证：** 创建技能 → 执行技能 → 步骤按顺序完成

---

#### Day 8 — Agent 执行引擎（集成 AutoAgentKit）

**8.1 AgentEngine 核心**
- 集成 PlanMode：目标 → 步骤分解 → 执行
- 集成 ToolRouter：阶段工具暴露
- 集成 ErrorReflection：错误分类 + 恢复
- 集成 TaskLock：防并发

**8.2 任务执行流程**
```
用户输入目标
  → PlanMode 分解为步骤
  → 每步骤选择工具（ToolRouter）
  → 执行工具
  → 如果失败 → ErrorReflection 分类 + 恢复
  → 步骤完成 → 更新 Dashboard
  → 所有步骤完成 → 返回结果
```

**8.3 任务 API**
- `POST /api/tasks` — 创建任务
- `GET /api/tasks/:id` — 任务状态
- `GET /api/tasks/:id/steps` — SSE 流式步骤更新
- `GET /api/tasks` — 任务历史
- `DELETE /api/tasks/:id` — 删除任务

**验证：** 输入目标 → 自动分解 → 逐步执行 → 完成

---

#### Day 9 — 任务面板 + Dashboard

**9.1 任务面板（前端）**
- `TaskPanel.tsx` — 任务列表 + 当前任务
- `StepCard.tsx` — 步骤状态可视化
- `ExecutionLog.tsx` — 实时执行日志
- 步骤状态：🟡 pending / 🔵 in_progress / ✅ completed / ❌ failed / ⏭️ skipped

**9.2 Dashboard（后端 + 前端）**
- 后端：`GET /api/dashboard/metrics`
- 指标：Token 用量、成本、任务数、成功率、平均耗时
- 前端：Recharts 图表（折线图 + 柱状图 + 环形图）
- 概览卡片 + 时间范围切换

**9.3 布局组件**
- `Sidebar.tsx` — 导航（聊天/任务/知识库/技能/设置）
- `TopBar.tsx` — 模型选择 + 状态指示
- 主布局：侧边栏 + 内容区

**验证：** 完整 UI 布局，任务执行可视化

---

### Phase 4：自我进化（Day 10-12）

#### Day 10 — 模式追踪与学习

**10.1 使用模式追踪**
- SQLite 表：`usage_patterns`（id, pattern_type, pattern_data, frequency, first_seen, last_seen）
- 追踪内容：
  - 用户常用操作序列
  - 频繁使用的工具组合
  - 常见任务类型
  - 重复的搜索/查询模式

**10.2 模式分析引擎**
- `PatternAnalyzer` 类
- 滑动窗口检测重复序列
- 频率统计 + 趋势分析
- 模式聚类（相似模式合并）

**10.3 技能建议生成**
- 同一操作序列出现 3 次 → 建议创建技能
- 工具组合使用频繁 → 建议创建复合技能
- 搜索模式重复 → 建议创建知识库查询技能

**10.4 前端：模式面板**
- 使用频率热图
- 模式列表 + 建议列表
- 一键接受建议创建技能

**验证：** 重复操作后 → 自动生成技能建议

---

#### Day 11 — 错误学习与记忆整合

**11.1 错误学习引擎**
- `ErrorLearner` 类
- SQLite 表：`error_patterns`（id, error_type, context, frequency, resolution, learned_at）
- 同类错误出现 2 次 → 记录错误模式
- 分析错误上下文 → 生成预防建议
- 自动更新 ErrorReflection 策略

**11.2 记忆整合引擎完善**
- 每日自动整合：情景记忆 → 语义记忆
- 相似记忆检测 + 合并
- 重要性衰减：长期未访问的记忆降低权重
- 记忆报告：今日新增/整合/归档数量

**11.3 性能优化**
- SQLite 表：`performance_metrics`（id, operation, duration_ms, tokens, timestamp）
- 识别慢操作（> 5 秒）
- 生成优化建议（如：启用缓存、压缩上下文）

**11.4 前端：自我进化面板**
- 学习统计（模式数、错误数、优化数）
- 建议列表（待审批/已应用/已拒绝）
- 进化时间线

**验证：** 重复错误后 → 自动学习 → 不再犯同类错误

---

#### Day 12 — 自进化循环闭环

**12.1 自进化调度器（Electron 主进程层）**
- 记忆整合调度移到 Electron 主进程（不依赖 Python 后端持续运行）
- `electron/evolution-scheduler.ts` — 主进程定时器管理
- 定时任务：
  - 每 10 条消息 → 记忆提取（通过 IPC 调用 Python API）
  - 每小时 → 模式分析
  - 每日 → 记忆整合 + 报告
  - 每次任务完成 → 性能记录
- 应用关闭时：触发一次记忆整合
- 应用启动时：检查未整合的记忆并处理

**12.2 进化报告生成**
- 日报：今日学习内容、新技能、错误修复
- 周报：使用趋势、技能热度、性能变化
- 建议汇总：待审批建议列表

**12.3 用户反馈循环**
- 建议审批界面（接受/拒绝/修改）
- 用户反馈记录（喜欢/不喜欢某个改进）
- 反馈影响进化方向

**验证：** 自进化闭环完整运行

---

### Phase 5：完善与打包（Day 13-14）

#### Day 13 — MCP Server + 插件系统

**13.1 MCP Server 集成**
- 启动 AutoAgentKit MCPServer（port 8901）
- 注册 Agent 工具到 MCP
- 外部 MCP 客户端可发现和调用工具

**13.2 插件系统**
- 集成 PluginManager
- 插件发现（扫描 `plugins/` 目录）
- 插件管理界面

**13.3 数据导出**
- 对话导出 Markdown
- 任务报告导出
- 知识库导出
- 记忆导出

**验证：** MCP 连接正常，插件可安装

---

#### Day 14 — 打包发布

**14.1 PyInstaller 打包**
- Python 后端 → 独立 exe（~30MB，使用 `--onedir` 模式）
- 包含所有依赖（fastapi、uvicorn、auto-agent-kit、PyMuPDF、pysqlite3-binary 等）
- **注意：** 使用 `--onedir` 而非 `--onefile`，避免 Uvicorn 信号处理崩溃

**14.2 Electron 打包**
- `electron-builder.yml` 配置
- 包含 Python exe 在 `resources/`
- 包含词向量文件在 `resources/vectors/`
- 安装包图标 + 名称 + 版本

**14.3 首次启动引导**
- 欢迎页面
- 模型配置引导
- 知识库导入引导
- 示例技能展示

**14.4 发布清单**
- [ ] 多模型聊天 ✅
- [ ] 本地记忆库 ✅
- [ ] 学习资料库 ✅
- [ ] 技能库 ✅
- [ ] Agent 任务编排 ✅
- [ ] Dashboard ✅
- [ ] 自我进化 ✅
- [ ] MCP Server ✅
- [ ] 插件系统 ✅
- [ ] 打包安装 ✅
- [ ] 零外部依赖 ✅

---

## 四、数据库完整 Schema

```sql
-- ========== 聊天 ==========
CREATE TABLE conversations (
    id TEXT PRIMARY KEY,
    title TEXT,
    model TEXT,
    created_at REAL,
    updated_at REAL
);

CREATE TABLE messages (
    id TEXT PRIMARY KEY,
    conversation_id TEXT REFERENCES conversations(id),
    role TEXT CHECK(role IN ('user', 'assistant', 'system')),
    content TEXT,
    tokens INTEGER,
    created_at REAL
);

-- ========== 记忆 ==========
CREATE TABLE episodic_memory (
    id TEXT PRIMARY KEY,
    type TEXT CHECK(type IN ('chat', 'task', 'event', 'system')),
    summary TEXT,
    content TEXT,
    metadata TEXT,  -- JSON
    importance REAL DEFAULT 0.5,
    created_at REAL,
    accessed_at REAL
);

CREATE TABLE semantic_memory (
    id TEXT PRIMARY KEY,
    fact TEXT,
    keywords TEXT,
    source_type TEXT,
    source_id TEXT,
    importance REAL DEFAULT 0.5,
    access_count INTEGER DEFAULT 0,
    consolidated INTEGER DEFAULT 0,
    created_at REAL,
    updated_at REAL
);

CREATE TABLE procedural_memory (
    id TEXT PRIMARY KEY,
    name TEXT,
    description TEXT,
    steps_json TEXT,
    tools_json TEXT,
    tags TEXT,
    usage_count INTEGER DEFAULT 0,
    avg_duration_ms REAL DEFAULT 0,
    created_at REAL,
    updated_at REAL
);

-- ========== 知识库 ==========
CREATE TABLE knowledge_docs (
    id TEXT PRIMARY KEY,
    path TEXT,
    title TEXT,
    type TEXT,
    size INTEGER,
    chunk_count INTEGER DEFAULT 0,
    created_at REAL
);

CREATE TABLE knowledge_chunks (
    id TEXT PRIMARY KEY,
    doc_id TEXT REFERENCES knowledge_docs(id),
    content TEXT,
    heading TEXT,
    chunk_index INTEGER,
    tokens INTEGER
);

CREATE VIRTUAL TABLE knowledge_fts USING fts5(
    content, heading,
    content='knowledge_chunks', content_rowid='rowid'
);

CREATE TABLE knowledge_tags (
    id TEXT PRIMARY KEY,
    chunk_id TEXT REFERENCES knowledge_chunks(id),
    tag TEXT
);

-- ========== 技能 ==========
CREATE TABLE skills (
    id TEXT PRIMARY KEY,
    name TEXT,
    description TEXT,
    version TEXT DEFAULT '1.0.0',
    type TEXT CHECK(type IN ('builtin', 'user', 'imported')),
    steps_json TEXT,
    tools_json TEXT,
    tags TEXT,
    usage_count INTEGER DEFAULT 0,
    avg_duration_ms REAL DEFAULT 0,
    enabled INTEGER DEFAULT 1,
    created_at REAL,
    updated_at REAL
);

-- ========== 任务 ==========
CREATE TABLE tasks (
    id TEXT PRIMARY KEY,
    goal TEXT,
    status TEXT CHECK(status IN ('pending', 'running', 'completed', 'failed')),
    steps_total INTEGER DEFAULT 0,
    steps_completed INTEGER DEFAULT 0,
    tokens_used INTEGER DEFAULT 0,
    cost REAL DEFAULT 0,
    created_at REAL,
    completed_at REAL
);

CREATE TABLE task_steps (
    id TEXT PRIMARY KEY,
    task_id TEXT REFERENCES tasks(id),
    step_index INTEGER,
    description TEXT,
    tool_used TEXT,
    status TEXT CHECK(status IN ('pending', 'in_progress', 'completed', 'failed', 'skipped')),
    result TEXT,
    error TEXT,
    duration_ms REAL DEFAULT 0,
    started_at REAL,
    completed_at REAL
);

-- ========== 指标 ==========
CREATE TABLE metrics (
    id TEXT PRIMARY KEY,
    name TEXT,
    value REAL,
    unit TEXT,
    metadata TEXT,
    timestamp REAL
);

-- ========== 模式追踪 ==========
CREATE TABLE usage_patterns (
    id TEXT PRIMARY KEY,
    pattern_type TEXT CHECK(pattern_type IN ('operation_sequence', 'tool_combo', 'search_pattern', 'task_type')),
    pattern_data TEXT,  -- JSON
    frequency INTEGER DEFAULT 1,
    first_seen REAL,
    last_seen REAL
);

CREATE TABLE error_patterns (
    id TEXT PRIMARY KEY,
    error_type TEXT,
    context TEXT,
    resolution TEXT,
    frequency INTEGER DEFAULT 1,
    learned_at REAL
);

-- ========== 配置 ==========
CREATE TABLE settings (
    key TEXT PRIMARY KEY,
    value TEXT
);
```

---

## 五、零依赖策略

| 依赖 | 替代方案 | 说明 |
|------|---------|------|
| 向量数据库 | SQLite FTS5 + BM25（Python 3.12+ 自带 FTS5，无需额外依赖） | 纯本地，无外部服务 |
| 嵌入模型 | L0: 无 / L1: bge-small-zh ONNX ~30MB / L2: Qwen3-Embedding-0.6B | 三层递进，用户按需选择 |
| PDF 解析 | PyMuPDF（纯 Python） | 无需系统级依赖 |
| OCR | pytesseract（可选，不强制） | 没有也能用 |
| 模型 API | 用户自备 API Key | 不绑定任何 provider |
| 本地 LLM 推理 | @electron/llm（首选）+ node-llama-cpp（备选）+ Ollama（兜底） | 三重保障 |
| 本地模型下载 | 内置下载管理器（从 HuggingFace / ModelScope 镜像） | 用户一键下载，无需手动操作 |
| 语义搜索 | L1 bge-small-zh ONNX / L2 Qwen3-Embedding-0.6B | 提供 pip 命令 + 自动下载 |

**打包体积预估：**
- Electron 壳：~80MB
- Python 运行时：~30MB（PyInstaller --onedir）
- Python 依赖：~25MB（含 PyMuPDF、auto-agent-kit 等）
- 前端资源：~5MB
- **总计：~140MB（不含可选增强）**
- 可选 L1 增强：bge-small-zh ONNX ~30MB（可打包或自动下载）
- 可选 L2 增强：Qwen3-Embedding ~600MB（用户按需下载）

**注意：** PyInstaller 使用 `--onedir` 模式（非 `--onefile`），避免 Uvicorn 信号处理问题。

---

## 六、目录结构

```
AutoAgentKit Desktop/
├── package.json
├── electron/
│   ├── main.ts              # Electron 主进程
│   ├── preload.ts           # IPC 桥接
│   ├── python-bridge.ts     # Python 子进程管理
│   └── llm-manager.ts       # @electron/llm 本地推理管理
├── src/                     # React 前端
│   ├── App.tsx
│   ├── main.tsx
│   ├── components/
│   │   ├── Chat/            # 聊天
│   │   ├── TaskPanel/       # 任务面板
│   │   ├── Dashboard/       # 仪表板
│   │   ├── Knowledge/       # 知识库
│   │   ├── Memory/          # 记忆面板（含关联网络可视化）
│   │   ├── Skills/          # 技能库
│   │   ├── Evolution/       # 自我进化
│   │   ├── ModelManager/    # 模型管理（云端/本地 GGUF/Ollama）
│   │   ├── Settings/        # 设置
│   │   └── Layout/          # 布局
│   ├── hooks/               # 状态管理
│   ├── services/            # API 封装
│   ├── types/               # 类型定义
│   └── styles/              # 样式
├── backend/                 # Python 后端
│   ├── main.py
│   ├── requirements.txt
│   ├── api/                 # API 路由
│   │   ├── chat.py
│   │   ├── tasks.py
│   │   ├── memory.py
│   │   ├── knowledge.py
│   │   ├── skills.py
│   │   ├── dashboard.py
│   │   ├── evolution.py
│   │   └── search.py
│   ├── core/                # 核心引擎
│   │   ├── agent_engine.py
│   │   ├── chat_engine.py
│   │   ├── memory_system.py  # A-MEM 融合版
│   │   ├── knowledge_engine.py
│   │   ├── skill_system.py
│   │   ├── evolution_engine.py
│   │   ├── vector_engine.py
│   │   ├── semantic_engine.py  # Qwen3-Embedding 可选引擎
│   │   └── mcp_bridge.py
│   ├── db/                  # 数据库
│   │   ├── database.py
│   │   └── schema.sql
│   └── config/
│       └── settings.py
├── resources/               # 打包资源
│   └── vectors/             # 词向量文件（零依赖兜底）
├── scripts/                 # 工具脚本
│   └── download-models.sh   # 模型下载引导脚本
├── vite.config.ts
├── tsconfig.json
├── tailwind.config.js
└── electron-builder.yml
```

---

## 七、技术要点

### 记忆提取策略
- 用户消息 + AI 回复 → 提取关键事实
- 提取规则：包含"我是"、"我喜欢"、"我不喜欢"、"记住"等关键词
- 实体识别：人名、项目名、技术名词
- 重要性评分：显式指令（"记住这个"）> 重复提及 > 单次提及

### 技能录制策略
- 任务执行时记录每步的：工具名 + 参数 + 结果
- 执行完成后 → 去除非关键步骤（如中间检查）
- 参数泛化（把具体值替换为变量）
- 生成技能模板 → 用户编辑确认

### 自进化安全边界
- 所有建议需要用户确认才能生效
- 自动改进仅限于：记忆整合、模式记录、性能统计
- 影响行为的改进（技能创建、策略修改）必须用户审批
- 用户可随时关闭自进化功能

---

## 八、MVP 发布标准

### 必须通过
- [ ] 多模型聊天（至少 OpenAI + DeepSeek）
- [ ] 对话历史持久化
- [ ] 记忆自动提取 + 搜索
- [ ] 知识库导入（MD/TXT/PDF）+ 搜索
- [ ] 内置技能可执行
- [ ] 用户可创建技能
- [ ] Agent 任务编排（目标 → 分解 → 执行）
- [ ] Dashboard 指标显示
- [ ] 零外部依赖可运行
- [ ] 打包安装成功

### 可选（P1 再做）
- [ ] 技能录制
- [ ] 自我进化面板
- [ ] 插件系统
- [ ] MCP Server
- [ ] 词向量语义搜索（先用 FTS5 兜底）
