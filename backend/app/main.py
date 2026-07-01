"""FastAPI application entry point — Full integration"""
import sys
import os
import json

# Add auto_agent_kit to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager

from .database import init_database, get_connection
from .core.chat_engine import ChatEngine
from .core.memory_system import MemorySystem
from .core.knowledge_engine import KnowledgeEngine
from .core.skill_system import SkillSystem
from .core.agent_engine import AgentEngine
from .core.evolution_engine import EvolutionEngine
from .core.mcp_client import MCPClientEngine
from .core.local_llm import LlamaServerEngine

from .api import chat, memory, knowledge, skills, tasks, dashboard, dashboard_enhanced, system, tts, mcp, local_models, local_llm, sub_agents, asr, browser, search, desktop


WORKSPACE_KNOWLEDGE_DIR = r"G:\.openclaw\workspace\knowledge"


def _auto_import_knowledge(knowledge_engine):
    """Auto-import knowledge files from workspace/knowledge/ on startup."""
    import glob
    knowledge_dir = WORKSPACE_KNOWLEDGE_DIR
    if not os.path.isdir(knowledge_dir):
        print(f"Knowledge directory not found: {knowledge_dir}")
        return

    # Get all supported files recursively
    supported_exts = ('.md', '.txt', '.csv', '.json', '.yaml', '.yml', '.py', '.js', '.ts', '.html', '.css')
    files = []
    for root, dirs, filenames in os.walk(knowledge_dir):
        # Skip hidden dirs
        dirs[:] = [d for d in dirs if not d.startswith('.')]
        for f in filenames:
            if f.lower().endswith(supported_exts):
                files.append(os.path.join(root, f))

    if not files:
        print(f"No knowledge files found in {knowledge_dir}")
        return

    # Check existing docs to avoid re-import
    cursor = knowledge_engine.db.cursor()
    cursor.execute("SELECT COUNT(*) as c FROM knowledge_docs")
    existing_count = cursor.fetchone()["c"]

    if existing_count > 0:
        print(f"Knowledge base already has {existing_count} docs, skipping auto-import")
        return

    # Sort by path for deterministic order
    files.sort()
    imported = 0
    errors = 0
    for fp in files:
        try:
            rel_path = os.path.relpath(fp, knowledge_dir)
            result = knowledge_engine.import_document(fp, rel_path)
            if "error" not in result:
                imported += 1
            else:
                errors += 1
        except Exception as e:
            errors += 1

    print(f"Auto-imported {imported} knowledge files (errors: {errors})")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize on startup."""
    # Initialize database
    init_database()

    # Create database connection (shared)
    db = get_connection()
    app.state.db = db

    # Initialize all core engines
    app.state.chat_engine = ChatEngine(db)
    app.state.memory_system = MemorySystem(db)
    app.state.knowledge_engine = KnowledgeEngine(db)
    app.state.skill_system = SkillSystem(db)
    app.state.agent_engine = AgentEngine(db)
    app.state.evolution_engine = EvolutionEngine(db, app.state.memory_system, app.state.skill_system)
    app.state.mcp_client = MCPClientEngine(db)
    app.state.local_llm = LlamaServerEngine()
    from app.core.browser_agent import BrowserAgent
    app.state.browser_agent = BrowserAgent()

    print("All engines initialized successfully")

    # 自动连接已启用的 MCP 服务器
    try:
        connected = await app.state.mcp_client.connect_all_enabled()
        if connected:
            print(f"已自动连接 {connected} 个 MCP 服务器")
    except Exception as e:
        print(f"自动连接 MCP 服务器失败: {e}")

    # Auto-import knowledge base on first run
    _auto_import_knowledge(app.state.knowledge_engine)

    yield

    # Cleanup on shutdown
    db.close()


app = FastAPI(
    title="Lynx AI API",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ========== Global exception handler ==========
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"error": str(exc), "type": type(exc).__name__},
    )


# ========== Register all API routers ==========
app.include_router(chat.router)
app.include_router(memory.router)
app.include_router(knowledge.router)
app.include_router(skills.router)
app.include_router(tasks.router)
app.include_router(dashboard.router)
app.include_router(system.router)
app.include_router(dashboard_enhanced.router)
app.include_router(tts.router)
app.include_router(mcp.router)
app.include_router(local_models.router)
app.include_router(local_llm.router)
from app.api import desktop
app.include_router(desktop.router)
app.include_router(search.router)
app.include_router(sub_agents.router)
app.include_router(asr.router)
app.include_router(browser.router)


# ========== Health & Info endpoints ==========
@app.get("/api/health")
async def health():
    return {"status": "ok", "version": "0.1.0"}


@app.get("/api/version")
async def version():
    try:
        from auto_agent_kit import __version__
        return {"version": __version__}
    except ImportError:
        return {"version": "0.1.0"}


@app.get("/api/stats")
async def all_stats():
    """Get all system stats in one call."""
    return {
        "memory": app.state.memory_system.get_stats(),
        "knowledge": app.state.knowledge_engine.get_stats(),
        "skills": app.state.skill_system.get_stats(),
        "tasks": app.state.agent_engine.get_stats(),
        "evolution": app.state.evolution_engine.get_stats(),
        "dashboard": app.state.evolution_engine.get_dashboard(),
    }


@app.get("/api/settings")
async def get_settings():
    """Get all settings."""
    cursor = app.state.db.cursor()
    cursor.execute("SELECT * FROM settings")
    rows = cursor.fetchall()
    return {r["key"]: json.loads(r["value"]) if r["value"].startswith(("{", "[")) else r["value"]
            for r in rows}


@app.post("/api/settings/{key}")
async def set_setting(key: str, request: Request):
    import time
    body = await request.body()
    value = body.decode() if body else ""
    cursor = app.state.db.cursor()
    cursor.execute(
        "INSERT INTO settings (key, value, updated_at) VALUES (?, ?, ?) "
        "ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = excluded.updated_at",
        (key, value, time.time()),
    )
    app.state.db.commit()
    return {"ok": True}
