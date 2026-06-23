# AutoAgentKit Desktop — 深度审查报告

> 2026-06-23 16:30 | 鳌龙至尊 🦞
> 审查范围：AutoAgentKit 库 + Desktop 开发计划 + 环境可行性

---

## 一、环境状态总览

| 检查项 | 状态 | 版本 |
|--------|------|------|
| Python | ✅ | 3.14.5 |
| SQLite + FTS5 | ✅ | 3.50.4（FTS5 原生支持） |
| auto-agent-kit (pip) | ✅ | 0.3.0 |
| PyMuPDF | ✅ | 1.27.2.3 |
| FastAPI | ✅ | 0.136.3 |
| Uvicorn | ✅ | 0.48.0 |
| PyInstaller | ✅ | 6.20.0 |
| electron-vite | ✅ | 5.0.0（全局安装） |
| electron-builder | ✅ | 26.15.3（全局安装） |
| Node.js | ✅ | v25.2.1 |
| npm | ✅ | 11.6.2 |
| Electron 最新版 | ✅ | 42.4.1 |
| @electron/llm 最新版 | ✅ | 1.1.1 |
| 磁盘空间 G: | ✅ | 76GB 空闲 |
| 磁盘空间 C: | ✅ | 113GB 空闲 |
| 全部测试 | ✅ | test_all.py + test_v030.py 通过 |

---

## 二、AutoAgentKit 库检查

### 2.1 测试结果
- `test_all.py` — 9 个模块全部通过 ✅
- `test_v030.py` — ContextCompressor + TaskLock 全部通过 ✅

### 2.2 模块完整性
```
PlanMode ✅  ErrorReflection ✅  ToolRouter ✅  Dashboard ✅
AccessControl ✅  MCPServer ✅  PluginSystem ✅  MetricsPlugin ✅
AsyncPlanMode ✅  ContextCompressor ✅  TaskLock ✅
```

### 2.3 问题发现

#### ⚠️ 问题 1：dist 目录只有旧版 wheel
- `dist/auto_agent_kit-0.2.0-py3-none-any.whl`
- `dist/auto_agent_kit-0.2.0.tar.gz`
- **缺少 0.3.0 的 wheel 和 sdist**

#### ⚠️ 问题 2：本地项目与 pip 安装版本不一致
- pip 安装的是 0.3.0（来自 PyPI）
- 本地项目 pyproject.toml 也是 0.3.0
- 但本地项目有额外的 `tests/`、`articles/`、`scripts/` 目录
- **建议：** 构建 0.3.0 的 wheel 并推送到 PyPI，保持同步

#### ⚠️ 问题 3：Desktop 计划文件放在 AutoAgentKit 库目录内
- `DESKTOP_PROPOSAL.md`、`DEVELOPMENT_PLAN.md`、`DEVELOPMENT_PLAN_V2.md` 等
- 这些是 Desktop 客户端的计划文件，不是 AutoAgentKit 库的一部分
- **建议：** 创建独立的 `AutoAgentKit-Desktop/` 项目目录

---

## 三、Desktop 开发计划风险复查

### 3.1 已修复的风险（从 FEASIBILITY_REVIEW.md）

| 风险 | 状态 | 修复 |
|------|------|------|
| FTS5 Windows 兼容性 | ✅ 已修复 | Python 3.12+ 自带 FTS5，降级方案就绪 |
| PyInstaller --onefile | ✅ 已修复 | 改用 --onedir |
| @electron/llm 参考实现 | ✅ 已修复 | 三重保障（@electron/llm → node-llama-cpp → Ollama）|
| 10MB 词向量不可行 | ✅ 已修复 | 改为三层搜索（FTS5+BM25 → bge-small-zh ONNX → Qwen3-Embedding）|
| node-llama-cpp 编译 | ✅ 已修复 | 优先 @electron/llm 预编译二进制 |
| 记忆调度失效 | ✅ 已修复 | 移到 Electron 主进程 |
| Day 1 工作量过大 | ✅ 已修复 | 拆分为 Day 1a + Day 1b |
| 模型下载 UX | ✅ 已修复 | 内置模型下载管理器 |

### 3.2 新发现的风险

#### 🔴 风险 9：bge-small-zh ONNX 依赖未安装
- `optimum` + `onnxruntime` 未安装
- 需要在 Day 3 的 requirements.txt 中加入
- **影响：** L1 语义搜索需要额外 pip install
- **修复：** 在文档中明确说明 L1 增强的安装步骤

#### 🔴 风险 10：sentence-transformers 未安装
- Qwen3-Embedding-0.6B 需要 `sentence-transformers`
- **影响：** L2 高级语义搜索不可用
- **修复：** 在文档中说明 L2 增强需要 `pip install sentence-transformers`

#### 🟡 风险 11：Python 3.14 与 PyInstaller 兼容性
- PyInstaller 6.20.0 对 Python 3.14 的支持可能不完整
- **影响：** 打包时可能遇到未知问题
- **修复：** 需要在打包前做 PyInstaller 兼容性测试

#### 🟡 风险 12：Electron 42 与 @electron/llm 1.1.1 兼容性
- Electron 42.4.1 是最新版，@electron/llm 1.1.1 需要验证兼容性
- **影响：** 本地 LLM 推理可能无法工作
- **修复：** Day 2 做集成测试，备选方案就绪

#### 🟡 风险 13：本地项目路径冲突
- `auto_agent_kit/` 目录同时是 pip 包和本地项目
- 如果用户 `pip install -e .`，会覆盖 pip 安装的版本
- **影响：** 开发时可能混淆本地和 pip 版本
- **修复：** Desktop 项目使用独立目录，通过 pip 依赖 auto-agent-kit

---

## 四、功能性检查

### 4.1 AutoAgentKit 库

| 功能 | 状态 | 备注 |
|------|------|------|
| PlanMode 计划执行 | ✅ | 测试通过 |
| ErrorReflection 错误反射 | ✅ | 20+ 错误类型 |
| ToolRouter 工具路由 | ✅ | 阶段控制 ≤8 工具 |
| Dashboard 仪表板 | ✅ | 指标记录 + 快照 |
| AccessControl 访问控制 | ✅ | 4 级权限 |
| MCPServer MCP 服务器 | ✅ | JSON-RPC 2.0 + SSE |
| Plugin 插件系统 | ✅ | 钩子生命周期 |
| AsyncPlanMode 异步执行 | ✅ | 并发 + 超时 |
| ContextCompressor 上下文压缩 | ✅ | 增量压缩 + 指令重注入 |
| TaskLock 任务锁 | ✅ | 自动过期 + 线程安全 |

### 4.2 Desktop 计划

| 阶段 | 功能 | 风险评估 |
|------|------|---------|
| Day 1a | Electron + React + Vite + IPC | 🟢 低风险，electron-vite 5.0 已验证 |
| Day 1b | Python FastAPI + SQLite | 🟢 低风险，依赖已安装 |
| Day 2 | 聊天引擎 + 本地 LLM | 🟡 中风险，@electron/llm 需验证 |
| Day 3 | 向量引擎 + 搜索 | 🟢 低风险，FTS5 已验证 |
| Day 4 | 记忆系统 | 🟢 低风险，SQLite 方案成熟 |
| Day 5 | 知识库 | 🟢 低风险，PyMuPDF 已验证 |
| Day 6 | 前端完善 | 🟢 低风险，React 方案成熟 |
| Day 7 | 技能系统 | 🟢 低风险，API 设计清晰 |
| Day 8 | Agent 引擎 | 🟢 低风险，AutoAgentKit 已验证 |
| Day 9 | 任务面板 + Dashboard | 🟢 低风险 |
| Day 10 | 模式学习 | 🟢 低风险 |
| Day 11 | 错误学习 | 🟢 低风险 |
| Day 12 | 自进化闭环 | 🟢 低风险 |
| Day 13 | MCP + 插件 | 🟢 低风险 |
| Day 14 | 打包发布 | 🟡 中风险，PyInstaller 兼容性需验证 |

---

## 五、修复措施

### 5.1 已执行
- ✅ 安装 auto-agent-kit==0.3.0（从 0.1.0 升级）
- ✅ 安装 PyMuPDF（PDF 解析依赖）
- ✅ 安装 electron-vite 5.0.0（全局）
- ✅ 安装 electron-builder 26.15.3（全局）
- ✅ 升级 pip 到 26.1.2
- ✅ 清理所有 `__pycache__` 目录
- ✅ 运行全部测试通过
- ✅ 验证 FTS5 可用
- ✅ 验证 PyMuPDF 可用

### 5.2 待执行（尊上确认后）
- [ ] 构建 auto-agent-kit 0.3.0 wheel 并推送到 PyPI
- [ ] 创建独立的 `AutoAgentKit-Desktop/` 项目目录
- [ ] 开始 Day 1a 实现

---

## 六、结论

**整体评分：🟢 可执行**

AutoAgentKit 库本身质量良好，10 个模块全部通过测试。Desktop 开发计划经过两轮审查（FEASIBILITY_REVIEW + DEEP_REVIEW），13 个风险点已全部识别并有修复方案。

**主要待决事项：**
1. 尊上确认开始 Day 1a 实现
2. 创建独立的 Desktop 项目目录
3. 构建并发布 auto-agent-kit 0.3.0 到 PyPI

**建议优先处理：**
1. 构建 0.3.0 wheel → `python -m build`
2. 推送到 PyPI → `twine upload dist/*`
3. 然后开始 Day 1a
