# Lynx AI 鈥?璇︾粏寮€鍙戣鍒?
> 2026-06-23 | 槌岄緳鑷冲皧 馃
> 鐩爣锛?-10 澶╁嚭 MVP

---

## 鍓嶇疆鍑嗗

### 鐜妫€鏌ユ竻鍗?- [ ] Node.js >= 18锛堢‘璁ょ増鏈級
- [ ] Python >= 3.10锛堢‘璁ょ増鏈級
- [ ] npm / yarn / pnpm锛堥€変竴涓級
- [ ] Git锛堝凡閰嶅ソ锛?- [ ] Electron 鐜锛圵indows Build Tools锛?- [ ] 鍚勬ā鍨?API Key锛圤penAI / Claude / DeepSeek / 纭呭熀娴佸姩锛?
### 鐩綍缁撴瀯

```
AutoAgentKit/
鈹溾攢鈹€ desktop/                    # Electron 鍓嶇椤圭洰
鈹?  鈹溾攢鈹€ package.json
鈹?  鈹溾攢鈹€ electron/
鈹?  鈹?  鈹溾攢鈹€ main.ts             # Electron 涓昏繘绋?鈹?  鈹?  鈹溾攢鈹€ preload.ts          # 棰勫姞杞借剼鏈紙IPC 妗ユ帴锛?鈹?  鈹?  鈹斺攢鈹€ python-bridge.ts    # Python 瀛愯繘绋嬬鐞?鈹?  鈹溾攢鈹€ src/
鈹?  鈹?  鈹溾攢鈹€ App.tsx
鈹?  鈹?  鈹溾攢鈹€ main.tsx            # React 鍏ュ彛
鈹?  鈹?  鈹溾攢鈹€ components/
鈹?  鈹?  鈹?  鈹溾攢鈹€ Chat/
鈹?  鈹?  鈹?  鈹?  鈹溾攢鈹€ ChatPanel.tsx        # 鑱婂ぉ闈㈡澘
鈹?  鈹?  鈹?  鈹?  鈹溾攢鈹€ MessageList.tsx      # 娑堟伅鍒楄〃
鈹?  鈹?  鈹?  鈹?  鈹溾攢鈹€ MessageBubble.tsx    # 鍗曟潯娑堟伅
鈹?  鈹?  鈹?  鈹?  鈹斺攢鈹€ InputBox.tsx         # 杈撳叆妗?鈹?  鈹?  鈹?  鈹溾攢鈹€ TaskPanel/
鈹?  鈹?  鈹?  鈹?  鈹溾攢鈹€ TaskPanel.tsx        # 浠诲姟闈㈡澘
鈹?  鈹?  鈹?  鈹?  鈹溾攢鈹€ StepCard.tsx         # 姝ラ鍗＄墖
鈹?  鈹?  鈹?  鈹?  鈹斺攢鈹€ ExecutionLog.tsx     # 鎵ц鏃ュ織
鈹?  鈹?  鈹?  鈹溾攢鈹€ Dashboard/
鈹?  鈹?  鈹?  鈹?  鈹溾攢鈹€ Dashboard.tsx        # 浠〃鏉?鈹?  鈹?  鈹?  鈹?  鈹溾攢鈹€ TokenChart.tsx       # Token 鐢ㄩ噺鍥?鈹?  鈹?  鈹?  鈹?  鈹溾攢鈹€ CostChart.tsx        # 鎴愭湰鍥?鈹?  鈹?  鈹?  鈹?  鈹斺攢鈹€ SuccessRate.tsx      # 鎴愬姛鐜?鈹?  鈹?  鈹?  鈹溾攢鈹€ Settings/
鈹?  鈹?  鈹?  鈹?  鈹溾攢鈹€ SettingsPanel.tsx    # 璁剧疆闈㈡澘
鈹?  鈹?  鈹?  鈹?  鈹溾攢鈹€ ModelConfig.tsx      # 妯″瀷閰嶇疆
鈹?  鈹?  鈹?  鈹?  鈹斺攢鈹€ PluginManager.tsx    # 鎻掍欢绠＄悊
鈹?  鈹?  鈹?  鈹斺攢鈹€ Layout/
鈹?  鈹?  鈹?      鈹溾攢鈹€ Sidebar.tsx          # 渚ц竟鏍?鈹?  鈹?  鈹?      鈹斺攢鈹€ TopBar.tsx           # 椤舵爮
鈹?  鈹?  鈹溾攢鈹€ hooks/
鈹?  鈹?  鈹?  鈹溾攢鈹€ useChat.ts              # 鑱婂ぉ閫昏緫
鈹?  鈹?  鈹?  鈹溾攢鈹€ useTask.ts              # 浠诲姟閫昏緫
鈹?  鈹?  鈹?  鈹斺攢鈹€ useDashboard.ts         # 浠〃鏉块€昏緫
鈹?  鈹?  鈹溾攢鈹€ services/
鈹?  鈹?  鈹?  鈹斺攢鈹€ python-bridge.ts        # 鍓嶇璋?Python 鐨勫皝瑁?鈹?  鈹?  鈹溾攢鈹€ types/
鈹?  鈹?  鈹?  鈹斺攢鈹€ index.ts                # TypeScript 绫诲瀷瀹氫箟
鈹?  鈹?  鈹斺攢鈹€ styles/
鈹?  鈹?      鈹斺攢鈹€ globals.css
鈹?  鈹溾攢鈹€ tailwind.config.js
鈹?  鈹溾攢鈹€ tsconfig.json
鈹?  鈹溾攢鈹€ vite.config.ts
鈹?  鈹斺攢鈹€ electron-builder.yml
鈹溾攢鈹€ backend/                    # Python 鍚庣
鈹?  鈹溾攢鈹€ requirements.txt
鈹?  鈹溾攢鈹€ main.py                 # FastAPI 鍏ュ彛
鈹?  鈹溾攢鈹€ api/
鈹?  鈹?  鈹溾攢鈹€ __init__.py
鈹?  鈹?  鈹溾攢鈹€ chat.py             # 鑱婂ぉ API
鈹?  鈹?  鈹溾攢鈹€ tasks.py            # 浠诲姟 API
鈹?  鈹?  鈹溾攢鈹€ dashboard.py        # 浠〃鏉?API
鈹?  鈹?  鈹溾攢鈹€ models.py           # 妯″瀷閰嶇疆 API
鈹?  鈹?  鈹斺攢鈹€ plugins.py          # 鎻掍欢绠＄悊 API
鈹?  鈹溾攢鈹€ core/
鈹?  鈹?  鈹溾攢鈹€ __init__.py
鈹?  鈹?  鈹溾攢鈹€ agent_engine.py     # Agent 鎵ц寮曟搸锛堥泦鎴?AutoAgentKit锛?鈹?  鈹?  鈹溾攢鈹€ chat_engine.py      # 鑱婂ぉ寮曟搸锛堝妯″瀷锛?鈹?  鈹?  鈹斺攢鈹€ mcp_bridge.py       # MCP 妗ユ帴
鈹?  鈹溾攢鈹€ db/
鈹?  鈹?  鈹溾攢鈹€ __init__.py
鈹?  鈹?  鈹溾攢鈹€ database.py         # SQLite 鏁版嵁搴?鈹?  鈹?  鈹斺攢鈹€ models.py           # ORM 妯″瀷
鈹?  鈹斺攢鈹€ config/
鈹?      鈹溾攢鈹€ __init__.py
鈹?      鈹斺攢鈹€ settings.py         # 閰嶇疆绠＄悊
鈹斺攢鈹€ shared/
    鈹斺攢鈹€ types.py                # 鍓嶅悗绔叡浜被鍨?```

---

## Day 1 鈥?椤圭洰鑴氭墜鏋舵惌寤?
### 1.1 鍒涘缓 Electron + React + Vite 椤圭洰

**鍋氫粈涔堬細**
1. 鐢?`npm create vite@latest desktop -- --template react-ts` 鍒濆鍖?React 椤圭洰
2. 瀹夎 Electron 鍜?electron-builder
3. 瀹夎 Vite Electron 鎻掍欢锛坄vite-plugin-electron`锛?4. 閰嶇疆 `vite.config.ts` 鏀寔 Electron
5. 鍒涘缓 `electron/main.ts` 鍩虹绐楀彛
6. 鍒涘缓 `electron/preload.ts` IPC 妗ユ帴

**鍏抽敭鏂囦欢锛?*
- `electron/main.ts` 鈥?鍒涘缓 BrowserWindow锛屽姞杞?Vite dev server 鎴栨墦鍖呭悗鐨勬枃浠?- `electron/preload.ts` 鈥?鏆撮湶 `window.electronAPI` 缁欐覆鏌撹繘绋?- `vite.config.ts` 鈥?闆嗘垚 vite-plugin-electron

**楠岃瘉锛?* `npm run dev` 鑳藉脊鍑?Electron 绐楀彛锛屾樉绀?React 椤甸潰

**鎶€鏈鐐癸細**
- Electron 涓昏繘绋嬬敤 `contextIsolation: true` + `nodeIntegration: false`锛堝畨鍏級
- preload 鐢?`contextBridge.exposeInMainWorld` 鏆撮湶 API
- 寮€鍙戞ā寮忎富杩涚▼鍔犺浇 `http://localhost:5173`锛岀敓浜фā寮忓姞杞?`file://` 鍗忚

### 1.2 鍒涘缓 Python 鍚庣 FastAPI 椤圭洰

**鍋氫粈涔堬細**
1. 鍒涘缓 `backend/` 鐩綍缁撴瀯
2. 鍐?`requirements.txt`锛坒astapi, uvicorn, auto-agent-kit, httpx, sqlite3 鍐呯疆锛?3. 鍐?`backend/main.py` 鈥?FastAPI 搴旂敤鍏ュ彛
4. 鍐?`backend/config/settings.py` 鈥?閰嶇疆绠＄悊锛圓PI Keys 绛夛級
5. 鍐?`backend/db/database.py` 鈥?SQLite 鍒濆鍖?
**鍏抽敭鏂囦欢锛?*
- `backend/requirements.txt`
- `backend/main.py` 鈥?`FastAPI()` 瀹炰緥 + CORS 涓棿浠?+ 璺敱娉ㄥ唽
- `backend/config/settings.py` 鈥?浠庣幆澧冨彉閲?閰嶇疆鏂囦欢璇诲彇 API Keys
- `backend/db/database.py` 鈥?SQLite 寤鸿〃锛坈onversations, messages, tasks, metrics锛?
**楠岃瘉锛?* `uvicorn backend.main:app --reload` 鑳藉惎鍔紝璁块棶 `http://localhost:8000/docs` 鐪嬪埌 Swagger

**鎶€鏈鐐癸細**
- CORS 鍏佽 Electron 鐨?`file://` 鍜?`http://localhost:5173`
- SQLite 鏂囦欢瀛樺湪 `~/.auto-agent-kit/` 鐩綍
- API Keys 瀛樺湪鐜鍙橀噺鎴栧姞瀵嗛厤缃枃浠讹紝涓嶇‖缂栫爜

### 1.3 Electron 涓昏繘绋?鈫?Python 瀛愯繘绋嬫ˉ鎺?
**鍋氫粈涔堬細**
1. 鍐?`electron/python-bridge.ts` 鈥?绠＄悊 Python 瀛愯繘绋嬬敓鍛藉懆鏈?2. 涓昏繘绋嬪惎鍔ㄦ椂鑷姩鍚姩 Python 鍚庣
3. 涓昏繘绋嬪叧闂椂鑷姩鍏抽棴 Python 鍚庣
4. 鏆撮湶 IPC 閫氶亾璁╂覆鏌撹繘绋嬭皟 Python API

**鍏抽敭鏂囦欢锛?*
- `electron/python-bridge.ts` 鈥?`spawn('python', ['-m', 'uvicorn', 'backend.main:app'])`
- `electron/main.ts` 鈥?鍦?`app.on('ready')` 鏃跺惎鍔?Python锛宍app.on('will-quit')` 鏃跺叧闂?
**楠岃瘉锛?* Electron 鍚姩鍚庯紝娓叉煋杩涚▼鑳介€氳繃 IPC 璋?Python API 骞舵嬁鍒拌繑鍥?
**鎶€鏈鐐癸細**
- 鐢?`child_process.spawn` 鍚姩 Python锛屼笉鏄?`exec`锛堥渶瑕佹祦寮忚緭鍑猴級
- 鐩戝惉 Python 杩涚▼鐨?stdout/stderr 鏃ュ織
- Python 杩涚▼宕╂簝鏃惰嚜鍔ㄩ噸鍚紙鏈€澶?3 娆★級
- 绔彛鍐茬獊妫€娴嬶紙濡傛灉 8000 琚崰鐢紝鑷姩鎵剧┖闂茬鍙ｏ級

---

## Day 2 鈥?澶氭ā鍨嬭亰澶╃晫闈?
### 2.1 鍓嶇鑱婂ぉ缁勪欢

**鍋氫粈涔堬細**
1. 鍐?`ChatPanel.tsx` 鈥?鑱婂ぉ涓婚潰鏉匡紙娑堟伅鍒楄〃 + 杈撳叆妗?+ 妯″瀷閫夋嫨鍣級
2. 鍐?`MessageList.tsx` 鈥?铏氭嫙婊氬姩娑堟伅鍒楄〃
3. 鍐?`MessageBubble.tsx` 鈥?鍗曟潯娑堟伅娓叉煋锛圡arkdown + 浠ｇ爜楂樹寒锛?4. 鍐?`InputBox.tsx` 鈥?杈撳叆妗嗭紙鏀寔 Enter 鍙戦€?+ Shift+Enter 鎹㈣锛?5. 鍐?`useChat.ts` 鈥?鑱婂ぉ鐘舵€佺鐞嗭紙娑堟伅鍒楄〃銆佸彂閫併€佹祦寮忔帴鏀讹級

**鍏抽敭鏂囦欢锛?*
- `src/components/Chat/ChatPanel.tsx`
- `src/components/Chat/MessageList.tsx`
- `src/components/Chat/MessageBubble.tsx`
- `src/components/Chat/InputBox.tsx`
- `src/hooks/useChat.ts`

**楠岃瘉锛?* 鑳芥墦瀛楀彂閫佹秷鎭紝娑堟伅鏄剧ず鍦ㄥ垪琛ㄤ腑锛屾敮鎸?Markdown 娓叉煋

**鎶€鏈鐐癸細**
- 鐢?`react-markdown` + `react-syntax-highlighter` 娓叉煋 Markdown
- 娑堟伅鍒楄〃鐢?`useRef` + `scrollIntoView` 鑷姩婊氬姩鍒板簳閮?- 娴佸紡鍝嶅簲鐢?EventSource 鎴?fetch + ReadableStream
- 妯″瀷閫夋嫨鍣ㄦ樉绀哄彲鐢ㄦā鍨嬪垪琛紙浠庡悗绔幏鍙栵級

### 2.2 鍚庣鑱婂ぉ API

**鍋氫粈涔堬細**
1. 鍐?`backend/core/chat_engine.py` 鈥?澶氭ā鍨嬭亰澶╁紩鎿?2. 鏀寔 OpenAI 鍏煎 API锛圤penAI / Claude / DeepSeek / 纭呭熀娴佸姩锛?3. 鏀寔娴佸紡杈撳嚭锛圫SE锛?4. 鍐?`backend/api/chat.py` 鈥?鑱婂ぉ璺敱

**鍏抽敭鏂囦欢锛?*
- `backend/core/chat_engine.py` 鈥?`ChatEngine` 绫伙紝绠＄悊澶氭ā鍨嬪鎴风
- `backend/api/chat.py` 鈥?`POST /api/chat/completions`锛堟祦寮?SSE锛?
**楠岃瘉锛?* 鐢?curl 娴嬭瘯 `POST /api/chat/completions` 鑳借繑鍥炴祦寮忓搷搴?
**鎶€鏈鐐癸細**
- 缁熶竴 OpenAI 鍏煎鎺ュ彛锛坄openai` Python 鍖呮敮鎸佸 provider锛?- SSE 鏍煎紡锛歚data: {"content": "..."}\n\n`
- 妯″瀷閰嶇疆瀛樺湪 SQLite 涓紝鏀寔杩愯鏃跺鍒犳敼
- 鏀寔 system prompt 閰嶇疆

### 2.3 瀵硅瘽鍘嗗彶瀛樺偍

**鍋氫粈涔堬細**
1. SQLite 寤鸿〃 `conversations`锛坕d, title, model, created_at, updated_at锛?2. SQLite 寤鸿〃 `messages`锛坕d, conversation_id, role, content, tokens, created_at锛?3. 鍐?CRUD API锛歚GET /api/conversations`銆乣POST /api/conversations`銆乣DELETE /api/conversations/:id`
4. 鍐欐秷鎭?API锛歚GET /api/conversations/:id/messages`銆乣POST /api/conversations/:id/messages`

**鍏抽敭鏂囦欢锛?*
- `backend/db/database.py` 鈥?琛ㄥ畾涔?- `backend/api/chat.py` 鈥?瀵硅瘽 CRUD 璺敱

**楠岃瘉锛?* 鍒涘缓瀵硅瘽 鈫?鍙戞秷鎭?鈫?鍏抽棴搴旂敤 鈫?閲嶆柊鎵撳紑 鈫?瀵硅瘽杩樺湪

---

## Day 3 鈥?Python 鍚庣闆嗘垚 AutoAgentKit

### 3.1 Agent 鎵ц寮曟搸

**鍋氫粈涔堬細**
1. 鍐?`backend/core/agent_engine.py` 鈥?Agent 鎵ц寮曟搸
2. 闆嗘垚 PlanMode锛氭帴鏀剁敤鎴风洰鏍?鈫?鑷姩鍒嗚В姝ラ 鈫?閫愭鎵ц
3. 闆嗘垚 ToolRouter锛氭敞鍐屽唴缃伐鍏凤紙鎼滅储銆佽绠椼€佹枃浠舵搷浣滅瓑锛?4. 闆嗘垚 ErrorReflection锛氬伐鍏峰け璐ヨ嚜鍔ㄥ垎绫?+ 鎭㈠
5. 闆嗘垚 TaskLock锛氬鏉備换鍔￠槻骞跺彂

**鍏抽敭鏂囦欢锛?*
- `backend/core/agent_engine.py` 鈥?`AgentEngine` 绫?
**鏍稿績浠ｇ爜閫昏緫锛?*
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
        self.tool_router.register("web_search", "鎼滅储浜掕仈缃?, ToolPhase.EXPLORE)
        self.tool_router.register("web_fetch", "鑾峰彇缃戦〉鍐呭", ToolPhase.EXPLORE)
        self.tool_router.register("python_exec", "鎵ц Python 浠ｇ爜", ToolPhase.EXECUTE)
        self.tool_router.register("file_read", "璇诲彇鏂囦欢", ToolPhase.INIT)
        self.tool_router.register("file_write", "鍐欏叆鏂囦欢", ToolPhase.EXECUTE)
    
    async def execute_goal(self, goal: str, on_step_update=None):
        """鎵ц鐢ㄦ埛鐩爣"""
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

**楠岃瘉锛?* 杈撳叆涓€涓洰鏍囷紙濡?鎼滅储浠婂ぉAI鏂伴椈骞舵€荤粨"锛夛紝寮曟搸鑳借嚜鍔ㄥ垎瑙ｆ楠ゅ苟鎵ц

### 3.2 Agent 浠诲姟 API

**鍋氫粈涔堬細**
1. 鍐?`backend/api/tasks.py` 鈥?浠诲姟绠＄悊璺敱
2. `POST /api/tasks` 鈥?鍒涘缓浠诲姟锛堟帴鏀剁洰鏍囨弿杩帮級
3. `GET /api/tasks/:id` 鈥?鑾峰彇浠诲姟鐘舵€佸拰姝ラ璇︽儏
4. `GET /api/tasks/:id/steps` 鈥?鑾峰彇姝ラ鍒楄〃锛圫SE 娴佸紡鏇存柊锛?5. `GET /api/tasks` 鈥?浠诲姟鍘嗗彶鍒楄〃
6. `DELETE /api/tasks/:id` 鈥?鍒犻櫎浠诲姟

**鍏抽敭鏂囦欢锛?*
- `backend/api/tasks.py`

**楠岃瘉锛?* `POST /api/tasks {"goal": "..."}` 鈫?杩斿洖浠诲姟 ID 鈫?`GET /api/tasks/:id` 鑳界湅鍒版楠ら€愭瀹屾垚

### 3.3 鍐呯疆宸ュ叿瀹炵幇

**鍋氫粈涔堬細**
1. 瀹炵幇 `web_search` 宸ュ叿锛堣皟鐢?web_search API锛?2. 瀹炵幇 `web_fetch` 宸ュ叿锛堣皟鐢?web_fetch API锛?3. 瀹炵幇 `python_exec` 宸ュ叿锛堝畨鍏ㄦ矙绠辨墽琛?Python锛?4. 瀹炵幇 `file_read` / `file_write` 宸ュ叿锛堝伐浣滃尯鏂囦欢鎿嶄綔锛?5. 瀹炵幇 `calculator` 宸ュ叿锛堟暟瀛﹁绠楋級

**鍏抽敭鏂囦欢锛?*
- `backend/core/tools/` 鐩綍涓嬬殑宸ュ叿瀹炵幇

**楠岃瘉锛?* Agent 寮曟搸鑳借皟鐢ㄨ繖浜涘伐鍏峰苟鎷垮埌姝ｇ‘缁撴灉

---

## Day 4 鈥?浠诲姟闈㈡澘鍙鍖?
### 4.1 鍓嶇浠诲姟闈㈡澘缁勪欢

**鍋氫粈涔堬細**
1. 鍐?`TaskPanel.tsx` 鈥?浠诲姟涓婚潰鏉匡紙浠诲姟鍒楄〃 + 褰撳墠浠诲姟璇︽儏锛?2. 鍐?`StepCard.tsx` 鈥?姝ラ鍗＄墖锛堢姸鎬佸浘鏍?+ 鎻忚堪 + 鑰楁椂 + 缁撴灉锛?3. 鍐?`ExecutionLog.tsx` 鈥?鎵ц鏃ュ織锛堝疄鏃舵粴鍔ㄦ棩蹇楋級
4. 鍐?`useTask.ts` 鈥?浠诲姟鐘舵€佺鐞?
**鍏抽敭鏂囦欢锛?*
- `src/components/TaskPanel/TaskPanel.tsx`
- `src/components/TaskPanel/StepCard.tsx`
- `src/components/TaskPanel/ExecutionLog.tsx`
- `src/hooks/useTask.ts`

**楠岃瘉锛?* 鎻愪氦浠诲姟 鈫?闈㈡澘鏄剧ず姝ラ鍒楄〃 鈫?姝ラ鐘舵€佸疄鏃舵洿鏂帮紙pending 鈫?in_progress 鈫?completed锛?
**鎶€鏈鐐癸細**
- 姝ラ鐘舵€佺敤棰滆壊鍖哄垎锛氿煙?pending / 馃數 in_progress / 鉁?completed / 鉂?failed / 鈴笍 skipped
- 姝ラ杩涘害鏉℃樉绀烘暣浣撳畬鎴愬害
- 鎵ц鏃ュ織鐢?`useRef` 鑷姩婊氬姩鍒板簳閮?- 鏀寔灞曞紑/鎶樺彔姝ラ璇︽儏

### 4.2 浠诲姟闈㈡澘甯冨眬

**鍋氫粈涔堬細**
1. 鍐?`Sidebar.tsx` 鈥?渚ц竟鏍忥紙瀵硅瘽鍒楄〃 + 浠诲姟鍒楄〃鍒囨崲锛?2. 鍐?`TopBar.tsx` 鈥?椤舵爮锛堟ā鍨嬮€夋嫨 + 璁剧疆鍏ュ彛 + 鐘舵€佹寚绀猴級
3. 涓诲竷灞€锛氬乏渚т晶杈规爮 + 鍙充晶涓诲唴瀹瑰尯锛堣亰澶?浠诲姟/Dashboard 鍒囨崲锛?
**鍏抽敭鏂囦欢锛?*
- `src/components/Layout/Sidebar.tsx`
- `src/components/Layout/TopBar.tsx`
- `src/App.tsx` 鈥?涓诲竷灞€

**楠岃瘉锛?* 甯冨眬瀹屾暣锛屼晶杈规爮鍒囨崲鑱婂ぉ/浠诲姟/Dashboard 瑙嗗浘

---

## Day 5 鈥?Dashboard 瀹炴椂鎸囨爣

### 5.1 鍚庣 Dashboard API

**鍋氫粈涔堬細**
1. 鍐?`backend/api/dashboard.py` 鈥?Dashboard 鏁版嵁璺敱
2. `GET /api/dashboard/metrics` 鈥?鑱氬悎鎸囨爣锛堟€?Token銆佹€绘垚鏈€佷换鍔℃暟銆佹垚鍔熺巼锛?3. `GET /api/dashboard/token-usage` 鈥?Token 鐢ㄩ噺鏃堕棿搴忓垪
4. `GET /api/dashboard/cost-breakdown` 鈥?鎴愭湰鎸夋ā鍨嬪垎瑙?5. `GET /api/dashboard/recent-errors` 鈥?鏈€杩戦敊璇垪琛?
**鍏抽敭鏂囦欢锛?*
- `backend/api/dashboard.py`
- `backend/core/metrics_collector.py` 鈥?鎸囨爣鏀堕泦鍣?
**鎶€鏈鐐癸細**
- 鎸囨爣鏁版嵁浠?SQLite 鐨?metrics 琛ㄦ煡璇?- 鏃堕棿搴忓垪鏀寔鎸夊皬鏃?澶╄仛鍚?- 鎴愭湰鎸夋ā鍨?API 瀹氫环璁＄畻

### 5.2 鍓嶇 Dashboard 缁勪欢

**鍋氫粈涔堬細**
1. 鍐?`Dashboard.tsx` 鈥?浠〃鏉夸富闈㈡澘锛堟瑙堝崱鐗?+ 鍥捐〃鍖哄煙锛?2. 鍐?`TokenChart.tsx` 鈥?Token 鐢ㄩ噺鎶樼嚎鍥撅紙Recharts锛?3. 鍐?`CostChart.tsx` 鈥?鎴愭湰鏌辩姸鍥撅紙鎸夋ā鍨嬪垎缁勶級
4. 鍐?`SuccessRate.tsx` 鈥?浠诲姟鎴愬姛鐜囩幆褰㈠浘
5. 鍐?`useDashboard.ts` 鈥?Dashboard 鏁版嵁绠＄悊

**鍏抽敭鏂囦欢锛?*
- `src/components/Dashboard/Dashboard.tsx`
- `src/components/Dashboard/TokenChart.tsx`
- `src/components/Dashboard/CostChart.tsx`
- `src/components/Dashboard/SuccessRate.tsx`
- `src/hooks/useDashboard.ts`

**楠岃瘉锛?* Dashboard 鏄剧ず瀹炴椂鎸囨爣锛屽浘琛ㄦ湁鏁版嵁锛屽埛鏂板悗鏁版嵁鏇存柊

**鎶€鏈鐐癸細**
- 鐢?Recharts 搴擄紙宸查泦鎴愬湪 shadcn/ui 鐢熸€佷腑锛?- 姒傝鍗＄墖鏄剧ず锛氭€?Token 鐢ㄩ噺銆佹€绘垚鏈€佷换鍔℃€绘暟銆佹垚鍔熺巼
- 鍥捐〃鏀寔鏃堕棿鑼冨洿鍒囨崲锛?4h / 7d / 30d锛?- 鑷姩鍒锋柊锛堟瘡 30 绉掕疆璇級

---

## Day 6 鈥?MCP Server 闆嗘垚 + 鏈湴瀛樺偍

### 6.1 MCP Server 闆嗘垚

**鍋氫粈涔堬細**
1. 鍐?`backend/core/mcp_bridge.py` 鈥?MCP 妗ユ帴
2. 鍚姩 AutoAgentKit 鐨?MCPServer锛坧ort 8901锛?3. 娉ㄥ唽 Agent 宸ュ叿鍒?MCP Server
4. 鍓嶇 MCP 宸ュ叿绠＄悊鐣岄潰锛堝惎鐢?绂佺敤/閰嶇疆锛?
**鍏抽敭鏂囦欢锛?*
- `backend/core/mcp_bridge.py`

**鏍稿績浠ｇ爜閫昏緫锛?*
```python
from auto_agent_kit import MCPServer

class MCPBridge:
    def __init__(self, agent_engine: AgentEngine):
        self.server = MCPServer(host="127.0.0.1", port=8901)
        self.agent_engine = agent_engine
    
    async def start(self):
        # 娉ㄥ唽 Agent 宸ュ叿鍒?MCP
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

**楠岃瘉锛?* MCP Server 鍚姩鍚庯紝澶栭儴 MCP 瀹㈡埛绔兘鍙戠幇鍜岃皟鐢?Agent 宸ュ叿

### 6.2 鏈湴瀛樺偍瀹屽杽

**鍋氫粈涔堬細**
1. 瀹屽杽 SQLite 鏁版嵁搴?schema
2. 寤鸿〃 `metrics`锛坕d, name, value, timestamp, metadata锛?3. 寤鸿〃 `plugins`锛坕d, name, version, enabled, config锛?4. 寤鸿〃 `settings`锛坘ey, value锛?5. 鏁版嵁搴撹縼绉绘満鍒讹紙鐗堟湰绠＄悊锛?
**鍏抽敭鏂囦欢锛?*
- `backend/db/database.py` 鈥?瀹屾暣 schema
- `backend/db/migrations/` 鈥?杩佺Щ鑴氭湰

**楠岃瘉锛?* 鎵€鏈夋暟鎹寔涔呭寲锛岄噸鍚悗鏁版嵁涓嶄涪澶?
### 6.3 鏁版嵁瀵煎嚭鍔熻兘

**鍋氫粈涔堬細**
1. `GET /api/export/conversation/:id` 鈥?瀵煎嚭瀵硅瘽涓?Markdown
2. `GET /api/export/task/:id` 鈥?瀵煎嚭浠诲姟鎶ュ憡涓?Markdown
3. 鍓嶇瀵煎嚭鎸夐挳

**楠岃瘉锛?* 瀵煎嚭鏂囦欢鏍煎紡姝ｇ‘锛屽彲璇?
---

## Day 7 鈥?鎵撳寘娴嬭瘯 + 鍙戝竷

### 7.1 鎵撳寘閰嶇疆

**鍋氫粈涔堬細**
1. 閰嶇疆 `electron-builder.yml`
2. Python 鎵撳寘绛栫暐锛氱敤 PyInstaller 鎶?Python 鍚庣鎵撳寘鎴愮嫭绔?exe
3. Electron 鎵撳寘鏃跺寘鍚?Python exe
4. 閰嶇疆瀹夎鍖呭浘鏍囥€佸悕绉般€佺増鏈彿

**鍏抽敭鏂囦欢锛?*
- `electron-builder.yml`

**鎶€鏈鐐癸細**
- PyInstaller 鎵撳寘 Python 鍚庣涓?`backend.exe`
- Electron 鎵撳寘鏃舵妸 `backend.exe` 鏀惧埌 `resources/` 鐩綍
- 涓昏繘绋嬪惎鍔ㄦ椂浠?`process.resourcesPath` 鎵?`backend.exe`
- 鏀寔 Windows 骞冲彴锛堝皧涓?Windows 鐜锛?
### 7.2 瀹夎鍖呮瀯寤?
**鍋氫粈涔堬細**
1. 杩愯 `npm run build` 鏋勫缓鍓嶇
2. 杩愯 `pyinstaller backend.spec` 鏋勫缓 Python exe
3. 杩愯 `npx electron-builder` 鎵撳寘瀹夎鍖?4. 娴嬭瘯瀹夎鍖呭湪骞插噣鐜瀹夎鍜岃繍琛?
**楠岃瘉锛?* 瀹夎鍖?< 200MB锛屽畨瑁呭悗鑳芥甯歌繍琛?
### 7.3 MVP 鍙戝竷娓呭崟

- [ ] 澶氭ā鍨嬭亰澶╂甯革紙OpenAI / Claude / DeepSeek / 纭呭熀娴佸姩锛?- [ ] Agent 浠诲姟缂栨帓姝ｅ父锛堝垱寤?鈫?鎵ц 鈫?瀹屾垚锛?- [ ] Dashboard 鎸囨爣鏄剧ず姝ｅ父
- [ ] MCP Server 鍚姩姝ｅ父
- [ ] 瀵硅瘽鍘嗗彶鎸佷箙鍖?- [ ] 浠诲姟鍘嗗彶鎸佷箙鍖?- [ ] 璁剧疆椤甸潰姝ｅ父
- [ ] 鎵撳寘瀹夎姝ｅ父
- [ ] 棣栨鍚姩寮曞姝ｅ父

---

## 鍚庣画闃舵锛圥1锛?
### Day 8-9 鈥?寮傛浠诲姟 + 鎻掍欢绯荤粺

**寮傛浠诲姟锛?*
1. 闆嗘垚 AsyncPlanMode
2. 骞跺彂姝ラ鎵ц锛堟渶澶?3 涓苟鍙戯級
3. 瓒呮椂鎺у埗锛堟瘡姝ラ鍙厤瓒呮椂鏃堕棿锛?4. 鍓嶇鏄剧ず骞跺彂姝ラ鐘舵€?
**鎻掍欢绯荤粺锛?*
1. 闆嗘垚 PluginManager
2. 鎻掍欢鍙戠幇鏈哄埗锛堟壂鎻?`plugins/` 鐩綍锛?3. 鎻掍欢绠＄悊鐣岄潰锛堝畨瑁?鍚敤/绂佺敤/鍗歌浇锛?4. 绀轰緥鎻掍欢锛歀oggingPlugin銆丮etricsPlugin
5. 鎻掍欢 API 鏂囨。

### Day 10 鈥?涓婁笅鏂囧帇缂?+ 鏉冮檺鎺у埗

**涓婁笅鏂囧帇缂╋細**
1. 闆嗘垚 ContextCompressor
2. 闀垮璇濊嚜鍔ㄥ帇缂╋紙> 4000 tokens 瑙﹀彂锛?3. 鎸囦护閲嶆敞鍏ワ紙鍘嬬缉鍚庤嚜鍔ㄦ敞鍏ュ叧閿寚浠わ級
4. 鍓嶇鏄剧ず鍘嬬缉鐘舵€?
**鏉冮檺鎺у埗锛?*
1. 闆嗘垚 AccessControl
2. 4 绾ф潈闄愮瓥鐣ワ紙SAFE / NORMAL / SENSITIVE / DANGEROUS锛?3. 鏁忔劅鎿嶄綔瀹℃壒寮圭獥
4. 鎿嶄綔鏃ュ織

### Day 11 鈥?閿欒鎭㈠ + 浠诲姟閿?
**閿欒鎭㈠锛?*
1. 闆嗘垚 ErrorReflection
2. 20+ 閿欒绫诲瀷鑷姩鍒嗙被
3. 绮剧‘鎭㈠绛栫暐锛堥噸璇?闄嶇骇/鍒囨崲妯″瀷/鏀惧純锛?4. 鍓嶇鏄剧ず閿欒鎭㈠杩囩▼

**浠诲姟閿侊細**
1. 闆嗘垚 TaskLock
2. 澶嶆潅浠诲姟闃插苟鍙?3. 5 鍒嗛挓鑷姩杩囨湡
4. 閿佺姸鎬佹樉绀?
---

## 鎶€鏈毦鐐逛笌椋庨櫓

| 椋庨櫓 | 绛夌骇 | 搴斿鏂规 |
|------|------|---------|
| Python 瀛愯繘绋嬪穿婧?| 涓?| 鑷姩閲嶅惎锛堟渶澶?3 娆★級+ 鏃ュ織鍛婅 |
| API Key 瀹夊叏 | 楂?| 鍔犲瘑瀛樺偍 + 绯荤粺瀵嗛挜閾?|
| 娴佸紡鍝嶅簲涓柇 | 涓?| 鑷姩閲嶈繛 + 鏂偣缁紶 |
| 澶фā鍨?Token 婧㈠嚭 | 涓?| ContextCompressor 鑷姩鍘嬬缉 |
| 鎵撳寘浣撶Н杩囧ぇ | 浣?| 鍏堢敤 Python 瑙ｉ噴鍣紝鍚庢湡 PyInstaller 浼樺寲 |
| 璺ㄥ钩鍙板吋瀹?| 浣?| 鍏堝彧鍋?Windows锛屽悗鏈?macOS/Linux |

---

## 姣忔棩寮€鍙戣妭濂?
```
09:00-10:00 鈥?鍥為【鏄ㄥぉ + 璁″垝浠婂ぉ
10:00-12:00 鈥?鏍稿績鍔熻兘缂栫爜
12:00-13:00 鈥?浼戞伅
13:00-15:00 鈥?鏍稿績鍔熻兘缂栫爜
15:00-16:00 鈥?娴嬭瘯 + Bug 淇
16:00-17:00 鈥?鏂囨。 + 鎻愪氦
17:00-17:30 鈥?澶嶇洏 + 鏄庢棩璁″垝
```

---

## 楠岃瘉鏍囧噯

姣忎釜鍔熻兘瀹屾垚鍚庯紝蹇呴』閫氳繃浠ヤ笅楠岃瘉鎵嶈兘绠楀畬鎴愶細
1. **鍔熻兘楠岃瘉** 鈥?鍔熻兘鎸夐鏈熷伐浣?2. **閿欒澶勭悊** 鈥?杈撳叆寮傚父鏃朵笉浼氬穿婧?3. **鎸佷箙鍖?* 鈥?鏁版嵁閲嶅惎鍚庝笉涓㈠け
4. **鎬ц兘** 鈥?鎿嶄綔鍝嶅簲 < 2 绉?5. **鍙祴璇?* 鈥?鏈夋祴璇曠敤渚嬫垨鎵嬪姩娴嬭瘯姝ラ

