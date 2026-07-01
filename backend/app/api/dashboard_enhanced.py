"""Enhanced Dashboard API - aggregates all system stats for the dashboard panel"""
from fastapi import APIRouter, Request
import os
import time

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/full")
async def get_full_dashboard(request: Request):
    """Aggregate all system stats for the dashboard panel."""
    db = request.app.state.db
    mem = request.app.state.memory_system
    evo = request.app.state.evolution_engine
    knowledge = request.app.state.knowledge_engine

    result = {}

    # === Memory stats ===
    cursor = db.cursor()
    cursor.execute("SELECT COUNT(*) as c FROM episodic_memory")
    episodic_count = cursor.fetchone()["c"]
    cursor.execute("SELECT COUNT(*) as c FROM semantic_memory")
    semantic_count = cursor.fetchone()["c"]
    cursor.execute("SELECT COUNT(*) as c FROM procedural_memory")
    procedural_count = cursor.fetchone()["c"]
    cursor.execute("SELECT COUNT(*) as c FROM memory_evolution_log")
    evolution_events = cursor.fetchone()["c"]
    cursor.execute("SELECT COUNT(*) as c FROM memory_conflicts WHERE resolved=0")
    unresolved_conflicts = cursor.fetchone()["c"]
    cursor.execute("SELECT COUNT(*) as c FROM cross_type_links")
    cross_links = cursor.fetchone()["c"]

    # Importance distribution (episodic has importance, semantic has confidence)
    cursor.execute("SELECT importance, COUNT(*) as cnt FROM episodic_memory GROUP BY importance ORDER BY importance")
    epi_importance = [{"importance": r["importance"], "count": r["cnt"]} for r in cursor.fetchall()]
    cursor.execute("SELECT confidence, COUNT(*) as cnt FROM semantic_memory GROUP BY confidence ORDER BY confidence")
    sem_confidence = [{"confidence": r["confidence"], "count": r["cnt"]} for r in cursor.fetchall()]

    result["memory"] = {
        "episodic": episodic_count,
        "semantic": semantic_count,
        "procedural": procedural_count,
        "total": episodic_count + semantic_count + procedural_count,
        "evolution_events": evolution_events,
        "unresolved_conflicts": unresolved_conflicts,
        "cross_links": cross_links,
        "episodic_importance": epi_importance,
        "semantic_confidence": sem_confidence,
    }

    # === Knowledge stats ===
    cursor.execute("SELECT COUNT(*) as c FROM knowledge_docs")
    docs_count = cursor.fetchone()["c"]
    cursor.execute("SELECT COUNT(*) as c FROM knowledge_chunks")
    chunks_count = cursor.fetchone()["c"]
    cursor.execute("SELECT COUNT(*) as c FROM knowledge_tags")
    tags_count = cursor.fetchone()["c"]
    cursor.execute("SELECT doc_type, COUNT(*) as cnt FROM knowledge_docs GROUP BY doc_type ORDER BY cnt DESC LIMIT 10")
    docs_by_type = {r["doc_type"]: r["cnt"] for r in cursor.fetchall()}

    # FTS available
    fts_available = False
    try:
        cursor.execute("SELECT COUNT(*) as c FROM knowledge_fts")
        fts_count = cursor.fetchone()["c"]
        fts_available = fts_count > 0
    except Exception:
        pass

    result["knowledge"] = {
        "docs": docs_count,
        "chunks": chunks_count,
        "tags": tags_count,
        "docs_by_type": docs_by_type,
        "fts_available": fts_available,
    }

    # === Evolution stats ===
    try:
        evo_stats = evo.get_stats()
        result["evolution"] = {
            "patterns": evo_stats.get("patterns", 0),
            "errors": evo_stats.get("errors", 0),
            "suggestions": evo_stats.get("suggestions", 0),
            "metrics": evo_stats.get("metrics", 0),
            "reports": evo_stats.get("reports", 0),
            "feedback": evo_stats.get("feedback", 0),
            "pending_suggestions": evo_stats.get("pending_suggestions", 0),
        }
    except Exception:
        result["evolution"] = {"patterns": 0, "errors": 0, "suggestions": 0, "metrics": 0}

    # === System info ===
    import psutil
    try:
        cpu_percent = psutil.cpu_percent(interval=0.1)
        cpu_count = psutil.cpu_count()
        mem_info = psutil.virtual_memory()
        disk_info = psutil.disk_usage("/")
        boot_time = psutil.boot_time()
        uptime_seconds = time.time() - boot_time
        days = int(uptime_seconds // 86400)
        hours = int((uptime_seconds % 86400) // 3600)

        result["system"] = {
            "cpu_percent": cpu_percent,
            "cpu_count": cpu_count,
            "memory_total_gb": round(mem_info.total / (1024**3), 1),
            "memory_used_gb": round(mem_info.used / (1024**3), 1),
            "memory_percent": mem_info.percent,
            "disk_total_gb": round(disk_info.total / (1024**3), 1),
            "disk_used_gb": round(disk_info.used / (1024**3), 1),
            "disk_percent": disk_info.percent,
            "uptime_days": days,
            "uptime_hours": hours,
        }
    except Exception:
        result["system"] = {"cpu_percent": 0, "memory_percent": 0, "disk_percent": 0}

    # === Recent activity ===
    try:
        cursor.execute("""
            SELECT field as event_type, reason as description, created_at 
            FROM memory_evolution_log 
            ORDER BY created_at DESC LIMIT 20
        """)
        recent_events = []
        for r in cursor.fetchall():
            recent_events.append({
                "type": r["event_type"],
                "description": r["description"],
                "time": r["created_at"],
            })
        result["recent_activity"] = recent_events
    except Exception as e:
        result["recent_activity"] = []

    # === Dashboard base stats ===
    try:
        dashboard = evo.get_dashboard()
        result["dashboard"] = dashboard
    except Exception as e:
        result["dashboard"] = {"tasks_today": 0, "messages_today": 0, "memories_today": 0, "success_rate": 0, "skill_usage": 0, "pending_suggestions": 0}

    return result
