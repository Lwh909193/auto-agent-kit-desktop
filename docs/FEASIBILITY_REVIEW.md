# 开发计划可行性审查报告

> 2026-06-23 | 鳌龙至尊 🦞
> 审查结果：发现 8 个风险项 + 5 个优化点

---

## 🔴 风险项（必须修复）

### 风险 1：SQLite FTS5 在旧版 Windows Python 中可能未启用（已降级）

**问题：** 旧版 Python（< 3.12）在 Windows 上可能不包含 FTS5。StackOverflow（2019年）有相关报告。

**实际情况（2026年）：** Python 3.12+ 的 Windows 版**已默认包含 FTS5**。当前环境 Python 3.14.5 + SQLite 3.50.4 验证通过 ✅。

**影响：** 仅影响使用 Python < 3.12 的用户，概率较低。

**解决方案：**
1. **推荐：** 使用内置 `sqlite3`（Python 3.12+ 自带 FTS5，无需额外依赖）
2. **备选：** 如果用户使用旧版 Python，用 `pysqlite3`（注意：`pysqlite3-binary` 没有 Windows wheel，只有 Linux）
3. **兜底：** 检测到 FTS5 不可用时降级到 LIKE 搜索 + BM25

**注意：** `pysqlite3-binary` 是 Linux-only 包（无 Windows wheel），之前推荐有误。Windows 上要么用内置 sqlite3，要么用 `pysqlite3`（有 win32 wheel）。

---

### 风险 2：PyInstaller --onefile 模式与 Uvicorn 不兼容

**问题：** PyInstaller 的 `--onefile` 模式会破坏 Uvicorn 的信号处理和 multiprocessing。GitHub issue #8817 确认此问题，导致 ASGI 服务器启动失败（`OSError: [WinError 10022]`）。

**影响：** 打包后的 Python 后端无法启动。

**解决方案：**
1. **推荐：** 使用 `--onedir` 模式（非单文件），不破坏 Uvicorn 信号处理
2. **备选：** 使用 `waitress`（纯 Python WSGI 服务器）替代 Uvicorn，对 PyInstaller 更友好
3. **兜底：** 使用 `flask` + `waitress` 替代 FastAPI + Uvicorn

**计划更新：** 打包策略改为 `--onedir`，保留 Uvicorn。

---

### 风险 3：@electron/llm 是参考实现，非生产就绪

**问题：** npm 页面明确写着 "this module provides a **reference implementation**" 和 "The Electron maintainers are **exploring** different ways to support"。说明这个包可能还不够稳定。

**影响：** 生产环境可能遇到未预期的 bug。

**解决方案：**
1. **主方案：** 使用 `@electron/llm`（最简单，官方维护）
2. **备选：** 直接使用 `node-llama-cpp`（`@electron/llm` 底层依赖，更稳定）
3. **兜底：** 通过 Ollama API 调用本地模型（用户已装 Ollama 时）

**计划更新：** 增加 `node-llama-cpp` 作为备选方案，`@electron/llm` 作为首选。

---

### 风险 4：轻量中文词向量 ~10MB 难以实现

**问题：** 主流中文词向量（fastText、Chinese-Word-Vectors）都是 300 维，文件大小在 300MB-2GB 之间。10MB 的词向量覆盖率和质量会很差。

**影响：** 零依赖语义搜索的质量可能不如预期。

**解决方案：**
1. **推荐：** 用 `bge-small-zh` ONNX 量化版（~30MB，质量远优于词向量平均池化）
2. **零依赖兜底：** 纯 BM25 + 拼音相似度（`pypinyin`），不依赖词向量
3. **可选增强：** Qwen3-Embedding-0.6B（~600MB，用户按需下载）

**计划更新：** 去掉自建词向量方案，改为：
- 零依赖层：FTS5 + BM25（够用）
- 轻量增强：bge-small-zh ONNX（~30MB，可选打包）
- 高级增强：Qwen3-Embedding-0.6B（用户按需安装）

---

### 风险 5：node-llama-cpp 需要原生编译

**问题：** `node-llama-cpp` 是 C++ 原生模块，需要针对 Electron 版本重新编译（`electron-rebuild`）。如果预编译二进制不匹配，编译过程可能失败。

**影响：** 用户可能无法在本地编译成功。

**解决方案：**
1. 使用 `@electron/llm` 的预编译二进制（Electron 团队维护）
2. 如果失败，提供 Ollama 作为备选
3. 文档中说明需要安装 Visual C++ Redistributable

**计划更新：** 增加安装前提说明。

---

### 风险 6：记忆整合调度在 Python 后端关闭后失效

**问题：** 计划中的 "每 10 条消息 → 记忆提取" 依赖 Python 后端持续运行。如果用户关闭应用，定时任务不会执行。

**影响：** 记忆整合只在应用运行时发生。

**解决方案：**
1. Electron 主进程管理定时器（不依赖 Python 后端）
2. 应用关闭时触发一次记忆整合
3. 启动时检查未整合的记忆并处理

**计划更新：** 记忆整合调度移到 Electron 主进程层。

---

### 风险 7：Day 1 工作量过大

**问题：** Day 1 包含：Electron + React + Vite 脚手架 + Python FastAPI 后端 + SQLite 完整 schema + IPC 桥接。这是 4-5 个独立任务。

**影响：** 一天内完成不了，计划会滞后。

**解决方案：** 拆分为 Day 1a 和 Day 1b。

**计划更新：** 
- Day 1a：Electron + React + Vite 脚手架 + IPC 桥接
- Day 1b：Python 后端 + SQLite 数据库

---

### 风险 8：缺少模型下载 UX 设计

**问题：** 计划只说 "提供 GGUF 模型下载链接"，但 HuggingFace 下载对非技术用户不友好。

**影响：** 用户可能因为下载困难而放弃使用本地模型。

**解决方案：** 内置模型下载器。

**计划更新：** Day 2 增加模型下载管理器：
- 推荐模型列表（名称、大小、硬件要求、用途）
- 一键下载（从 HuggingFace）
- 下载进度条
- 下载完成后自动加载

---

## 🟡 优化点（建议改进）

### 优化 1：使用 electron-vite 替代 vite-plugin-electron

**理由：** `electron-vite`（alex8088）是完整的构建工具，有脚手架、资产处理、源码保护等。`vite-plugin-electron` 只是插件。新项目用 `electron-vite` 体验更好。

**建议：** Day 1 改用 `npm create @electron-vite` 初始化。

---

### 优化 2：Python 后端安全沙箱

**问题：** 技能系统允许执行 Python 代码，但没有安全边界。

**建议：** 使用 `subprocess` + 资源限制（内存/CPU/时间），而不是在 Python 后端进程内直接 `exec()`。

---

### 优化 3：开发工作流工具

**建议：** 增加开发模式下的热重载支持：
- Electron 主进程改动 → 自动重启 Electron
- Python 后端改动 → 自动重启 Python 进程
- 前端改动 → Vite HMR

---

### 优化 4：统一错误处理层

**建议：** 前端 + 后端统一错误处理：
- 后端：全局异常处理器，返回统一 JSON 格式
- 前端：错误边界组件 + 用户友好的错误提示
- 本地 LLM 加载失败 → 自动回退到云端 API

---

### 优化 5：端口冲突处理

**建议：** Python 后端自动检测可用端口，避免与已有服务冲突。

---

## 总结

| 类型 | 数量 | 处理方式 |
|------|------|---------|
| 🔴 风险项 | 8 | 必须修复，更新计划 |
| 🟡 优化点 | 5 | 建议改进，纳入计划 |
