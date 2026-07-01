# Lynx AI 鈥?娣卞害瀹℃煡鎶ュ憡

> 2026-06-23 16:30 | 槌岄緳鑷冲皧 馃
> 瀹℃煡鑼冨洿锛欰utoAgentKit 搴?+ Desktop 寮€鍙戣鍒?+ 鐜鍙鎬?
---

## 涓€銆佺幆澧冪姸鎬佹€昏

| 妫€鏌ラ」 | 鐘舵€?| 鐗堟湰 |
|--------|------|------|
| Python | 鉁?| 3.14.5 |
| SQLite + FTS5 | 鉁?| 3.50.4锛團TS5 鍘熺敓鏀寔锛?|
| auto-agent-kit (pip) | 鉁?| 0.3.0 |
| PyMuPDF | 鉁?| 1.27.2.3 |
| FastAPI | 鉁?| 0.136.3 |
| Uvicorn | 鉁?| 0.48.0 |
| PyInstaller | 鉁?| 6.20.0 |
| electron-vite | 鉁?| 5.0.0锛堝叏灞€瀹夎锛?|
| electron-builder | 鉁?| 26.15.3锛堝叏灞€瀹夎锛?|
| Node.js | 鉁?| v25.2.1 |
| npm | 鉁?| 11.6.2 |
| Electron 鏈€鏂扮増 | 鉁?| 42.4.1 |
| @electron/llm 鏈€鏂扮増 | 鉁?| 1.1.1 |
| 纾佺洏绌洪棿 G: | 鉁?| 76GB 绌洪棽 |
| 纾佺洏绌洪棿 C: | 鉁?| 113GB 绌洪棽 |
| 鍏ㄩ儴娴嬭瘯 | 鉁?| test_all.py + test_v030.py 閫氳繃 |

---

## 浜屻€丄utoAgentKit 搴撴鏌?
### 2.1 娴嬭瘯缁撴灉
- `test_all.py` 鈥?9 涓ā鍧楀叏閮ㄩ€氳繃 鉁?- `test_v030.py` 鈥?ContextCompressor + TaskLock 鍏ㄩ儴閫氳繃 鉁?
### 2.2 妯″潡瀹屾暣鎬?```
PlanMode 鉁? ErrorReflection 鉁? ToolRouter 鉁? Dashboard 鉁?AccessControl 鉁? MCPServer 鉁? PluginSystem 鉁? MetricsPlugin 鉁?AsyncPlanMode 鉁? ContextCompressor 鉁? TaskLock 鉁?```

### 2.3 闂鍙戠幇

#### 鈿狅笍 闂 1锛歞ist 鐩綍鍙湁鏃х増 wheel
- `dist/auto_agent_kit-0.2.0-py3-none-any.whl`
- `dist/auto_agent_kit-0.2.0.tar.gz`
- **缂哄皯 0.3.0 鐨?wheel 鍜?sdist**

#### 鈿狅笍 闂 2锛氭湰鍦伴」鐩笌 pip 瀹夎鐗堟湰涓嶄竴鑷?- pip 瀹夎鐨勬槸 0.3.0锛堟潵鑷?PyPI锛?- 鏈湴椤圭洰 pyproject.toml 涔熸槸 0.3.0
- 浣嗘湰鍦伴」鐩湁棰濆鐨?`tests/`銆乣articles/`銆乣scripts/` 鐩綍
- **寤鸿锛?* 鏋勫缓 0.3.0 鐨?wheel 骞舵帹閫佸埌 PyPI锛屼繚鎸佸悓姝?
#### 鈿狅笍 闂 3锛欴esktop 璁″垝鏂囦欢鏀惧湪 AutoAgentKit 搴撶洰褰曞唴
- `DESKTOP_PROPOSAL.md`銆乣DEVELOPMENT_PLAN.md`銆乣DEVELOPMENT_PLAN_V2.md` 绛?- 杩欎簺鏄?Desktop 瀹㈡埛绔殑璁″垝鏂囦欢锛屼笉鏄?AutoAgentKit 搴撶殑涓€閮ㄥ垎
- **寤鸿锛?* 鍒涘缓鐙珛鐨?`Lynx AI/` 椤圭洰鐩綍

---

## 涓夈€丏esktop 寮€鍙戣鍒掗闄╁鏌?
### 3.1 宸蹭慨澶嶇殑椋庨櫓锛堜粠 FEASIBILITY_REVIEW.md锛?
| 椋庨櫓 | 鐘舵€?| 淇 |
|------|------|------|
| FTS5 Windows 鍏煎鎬?| 鉁?宸蹭慨澶?| Python 3.12+ 鑷甫 FTS5锛岄檷绾ф柟妗堝氨缁?|
| PyInstaller --onefile | 鉁?宸蹭慨澶?| 鏀圭敤 --onedir |
| @electron/llm 鍙傝€冨疄鐜?| 鉁?宸蹭慨澶?| 涓夐噸淇濋殰锛園electron/llm 鈫?node-llama-cpp 鈫?Ollama锛墊
| 10MB 璇嶅悜閲忎笉鍙 | 鉁?宸蹭慨澶?| 鏀逛负涓夊眰鎼滅储锛團TS5+BM25 鈫?bge-small-zh ONNX 鈫?Qwen3-Embedding锛墊
| node-llama-cpp 缂栬瘧 | 鉁?宸蹭慨澶?| 浼樺厛 @electron/llm 棰勭紪璇戜簩杩涘埗 |
| 璁板繂璋冨害澶辨晥 | 鉁?宸蹭慨澶?| 绉诲埌 Electron 涓昏繘绋?|
| Day 1 宸ヤ綔閲忚繃澶?| 鉁?宸蹭慨澶?| 鎷嗗垎涓?Day 1a + Day 1b |
| 妯″瀷涓嬭浇 UX | 鉁?宸蹭慨澶?| 鍐呯疆妯″瀷涓嬭浇绠＄悊鍣?|

### 3.2 鏂板彂鐜扮殑椋庨櫓

#### 馃敶 椋庨櫓 9锛歜ge-small-zh ONNX 渚濊禆鏈畨瑁?- `optimum` + `onnxruntime` 鏈畨瑁?- 闇€瑕佸湪 Day 3 鐨?requirements.txt 涓姞鍏?- **褰卞搷锛?* L1 璇箟鎼滅储闇€瑕侀澶?pip install
- **淇锛?* 鍦ㄦ枃妗ｄ腑鏄庣‘璇存槑 L1 澧炲己鐨勫畨瑁呮楠?
#### 馃敶 椋庨櫓 10锛歴entence-transformers 鏈畨瑁?- Qwen3-Embedding-0.6B 闇€瑕?`sentence-transformers`
- **褰卞搷锛?* L2 楂樼骇璇箟鎼滅储涓嶅彲鐢?- **淇锛?* 鍦ㄦ枃妗ｄ腑璇存槑 L2 澧炲己闇€瑕?`pip install sentence-transformers`

#### 馃煛 椋庨櫓 11锛歅ython 3.14 涓?PyInstaller 鍏煎鎬?- PyInstaller 6.20.0 瀵?Python 3.14 鐨勬敮鎸佸彲鑳戒笉瀹屾暣
- **褰卞搷锛?* 鎵撳寘鏃跺彲鑳介亣鍒版湭鐭ラ棶棰?- **淇锛?* 闇€瑕佸湪鎵撳寘鍓嶅仛 PyInstaller 鍏煎鎬ф祴璇?
#### 馃煛 椋庨櫓 12锛欵lectron 42 涓?@electron/llm 1.1.1 鍏煎鎬?- Electron 42.4.1 鏄渶鏂扮増锛孈electron/llm 1.1.1 闇€瑕侀獙璇佸吋瀹规€?- **褰卞搷锛?* 鏈湴 LLM 鎺ㄧ悊鍙兘鏃犳硶宸ヤ綔
- **淇锛?* Day 2 鍋氶泦鎴愭祴璇曪紝澶囬€夋柟妗堝氨缁?
#### 馃煛 椋庨櫓 13锛氭湰鍦伴」鐩矾寰勫啿绐?- `auto_agent_kit/` 鐩綍鍚屾椂鏄?pip 鍖呭拰鏈湴椤圭洰
- 濡傛灉鐢ㄦ埛 `pip install -e .`锛屼細瑕嗙洊 pip 瀹夎鐨勭増鏈?- **褰卞搷锛?* 寮€鍙戞椂鍙兘娣锋穯鏈湴鍜?pip 鐗堟湰
- **淇锛?* Desktop 椤圭洰浣跨敤鐙珛鐩綍锛岄€氳繃 pip 渚濊禆 auto-agent-kit

---

## 鍥涖€佸姛鑳芥€ф鏌?
### 4.1 AutoAgentKit 搴?
| 鍔熻兘 | 鐘舵€?| 澶囨敞 |
|------|------|------|
| PlanMode 璁″垝鎵ц | 鉁?| 娴嬭瘯閫氳繃 |
| ErrorReflection 閿欒鍙嶅皠 | 鉁?| 20+ 閿欒绫诲瀷 |
| ToolRouter 宸ュ叿璺敱 | 鉁?| 闃舵鎺у埗 鈮? 宸ュ叿 |
| Dashboard 浠〃鏉?| 鉁?| 鎸囨爣璁板綍 + 蹇収 |
| AccessControl 璁块棶鎺у埗 | 鉁?| 4 绾ф潈闄?|
| MCPServer MCP 鏈嶅姟鍣?| 鉁?| JSON-RPC 2.0 + SSE |
| Plugin 鎻掍欢绯荤粺 | 鉁?| 閽╁瓙鐢熷懡鍛ㄦ湡 |
| AsyncPlanMode 寮傛鎵ц | 鉁?| 骞跺彂 + 瓒呮椂 |
| ContextCompressor 涓婁笅鏂囧帇缂?| 鉁?| 澧為噺鍘嬬缉 + 鎸囦护閲嶆敞鍏?|
| TaskLock 浠诲姟閿?| 鉁?| 鑷姩杩囨湡 + 绾跨▼瀹夊叏 |

### 4.2 Desktop 璁″垝

| 闃舵 | 鍔熻兘 | 椋庨櫓璇勪及 |
|------|------|---------|
| Day 1a | Electron + React + Vite + IPC | 馃煝 浣庨闄╋紝electron-vite 5.0 宸查獙璇?|
| Day 1b | Python FastAPI + SQLite | 馃煝 浣庨闄╋紝渚濊禆宸插畨瑁?|
| Day 2 | 鑱婂ぉ寮曟搸 + 鏈湴 LLM | 馃煛 涓闄╋紝@electron/llm 闇€楠岃瘉 |
| Day 3 | 鍚戦噺寮曟搸 + 鎼滅储 | 馃煝 浣庨闄╋紝FTS5 宸查獙璇?|
| Day 4 | 璁板繂绯荤粺 | 馃煝 浣庨闄╋紝SQLite 鏂规鎴愮啛 |
| Day 5 | 鐭ヨ瘑搴?| 馃煝 浣庨闄╋紝PyMuPDF 宸查獙璇?|
| Day 6 | 鍓嶇瀹屽杽 | 馃煝 浣庨闄╋紝React 鏂规鎴愮啛 |
| Day 7 | 鎶€鑳界郴缁?| 馃煝 浣庨闄╋紝API 璁捐娓呮櫚 |
| Day 8 | Agent 寮曟搸 | 馃煝 浣庨闄╋紝AutoAgentKit 宸查獙璇?|
| Day 9 | 浠诲姟闈㈡澘 + Dashboard | 馃煝 浣庨闄?|
| Day 10 | 妯″紡瀛︿範 | 馃煝 浣庨闄?|
| Day 11 | 閿欒瀛︿範 | 馃煝 浣庨闄?|
| Day 12 | 鑷繘鍖栭棴鐜?| 馃煝 浣庨闄?|
| Day 13 | MCP + 鎻掍欢 | 馃煝 浣庨闄?|
| Day 14 | 鎵撳寘鍙戝竷 | 馃煛 涓闄╋紝PyInstaller 鍏煎鎬ч渶楠岃瘉 |

---

## 浜斻€佷慨澶嶆帾鏂?
### 5.1 宸叉墽琛?- 鉁?瀹夎 auto-agent-kit==0.3.0锛堜粠 0.1.0 鍗囩骇锛?- 鉁?瀹夎 PyMuPDF锛圥DF 瑙ｆ瀽渚濊禆锛?- 鉁?瀹夎 electron-vite 5.0.0锛堝叏灞€锛?- 鉁?瀹夎 electron-builder 26.15.3锛堝叏灞€锛?- 鉁?鍗囩骇 pip 鍒?26.1.2
- 鉁?娓呯悊鎵€鏈?`__pycache__` 鐩綍
- 鉁?杩愯鍏ㄩ儴娴嬭瘯閫氳繃
- 鉁?楠岃瘉 FTS5 鍙敤
- 鉁?楠岃瘉 PyMuPDF 鍙敤

### 5.2 寰呮墽琛岋紙灏婁笂纭鍚庯級
- [ ] 鏋勫缓 auto-agent-kit 0.3.0 wheel 骞舵帹閫佸埌 PyPI
- [ ] 鍒涘缓鐙珛鐨?`Lynx AI/` 椤圭洰鐩綍
- [ ] 寮€濮?Day 1a 瀹炵幇

---

## 鍏€佺粨璁?
**鏁翠綋璇勫垎锛氿煙?鍙墽琛?*

AutoAgentKit 搴撴湰韬川閲忚壇濂斤紝10 涓ā鍧楀叏閮ㄩ€氳繃娴嬭瘯銆侱esktop 寮€鍙戣鍒掔粡杩囦袱杞鏌ワ紙FEASIBILITY_REVIEW + DEEP_REVIEW锛夛紝13 涓闄╃偣宸插叏閮ㄨ瘑鍒苟鏈変慨澶嶆柟妗堛€?
**涓昏寰呭喅浜嬮」锛?*
1. 灏婁笂纭寮€濮?Day 1a 瀹炵幇
2. 鍒涘缓鐙珛鐨?Desktop 椤圭洰鐩綍
3. 鏋勫缓骞跺彂甯?auto-agent-kit 0.3.0 鍒?PyPI

**寤鸿浼樺厛澶勭悊锛?*
1. 鏋勫缓 0.3.0 wheel 鈫?`python -m build`
2. 鎺ㄩ€佸埌 PyPI 鈫?`twine upload dist/*`
3. 鐒跺悗寮€濮?Day 1a

