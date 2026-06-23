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

from .api import chat, memory, knowledge, skills, tasks, dashboard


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

    print("All engines initialized successfully")
    yield

    # Cleanup on shutdown
    db.close()


app = FastAPI(
    title="AutoAgentKit Desktop API",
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
