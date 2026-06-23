"""Dashboard and Evolution API routes"""
from fastapi import APIRouter, Request, Query
from pydantic import BaseModel
from typing import Optional

router = APIRouter(prefix="/api", tags=["dashboard"])


class RecordPatternRequest(BaseModel):
    pattern_type: str
    pattern_data: dict


class RecordErrorRequest(BaseModel):
    error_type: str
    context: str = ""
    resolution: str = ""


class RecordMetricRequest(BaseModel):
    name: str
    value: float
    tags: dict = None


class ApplySuggestionRequest(BaseModel):
    suggestion_id: int


@router.get("/dashboard")
async def get_dashboard(request: Request):
    evo = request.app.state.evolution_engine
    return evo.get_dashboard()


@router.get("/evolution/stats")
async def evolution_stats(request: Request):
    evo = request.app.state.evolution_engine
    return evo.get_stats()


@router.get("/evolution/patterns")
async def get_patterns(request: Request, min_frequency: int = 3, limit: int = 20):
    evo = request.app.state.evolution_engine
    return evo.get_frequent_patterns(min_frequency, limit)


@router.post("/evolution/record-pattern")
async def record_pattern(req: RecordPatternRequest, request: Request):
    evo = request.app.state.evolution_engine
    return evo.record_pattern(req.pattern_type, req.pattern_data)


@router.post("/evolution/record-error")
async def record_error(req: RecordErrorRequest, request: Request):
    evo = request.app.state.evolution_engine
    return evo.record_error(req.error_type, req.context, req.resolution)


@router.post("/evolution/record-metric")
async def record_metric(req: RecordMetricRequest, request: Request):
    evo = request.app.state.evolution_engine
    return evo.record_metric(req.name, req.value, req.tags)


@router.get("/evolution/metrics")
async def get_metrics(request: Request, name: Optional[str] = None, since: Optional[float] = None, limit: int = 100):
    evo = request.app.state.evolution_engine
    return evo.get_metrics(name, since, limit)


@router.get("/evolution/all-patterns")
async def get_all_patterns(request: Request, limit: int = 50, offset: int = 0):
    evo = request.app.state.evolution_engine
    return evo.get_all_patterns(limit, offset)


@router.get("/evolution/all-errors")
async def get_all_errors(request: Request, limit: int = 50, offset: int = 0):
    evo = request.app.state.evolution_engine
    return evo.get_all_errors(limit, offset)


@router.get("/evolution/suggestions")
async def get_suggestions(request: Request, status: Optional[str] = None, limit: int = 50):
    evo = request.app.state.evolution_engine
    return evo.get_suggestions(status, limit)


@router.post("/evolution/generate-suggestions")
async def generate_suggestions(request: Request):
    evo = request.app.state.evolution_engine
    return evo.generate_suggestions()


@router.post("/evolution/apply-suggestion")
async def apply_suggestion(req: ApplySuggestionRequest, request: Request):
    evo = request.app.state.evolution_engine
    return evo.apply_suggestion(req.suggestion_id)


@router.post("/evolution/reject-suggestion")
async def reject_suggestion(req: ApplySuggestionRequest, request: Request):
    evo = request.app.state.evolution_engine
    return evo.reject_suggestion(req.suggestion_id)


@router.get("/evolution/analyze")
async def analyze_activity(request: Request, window_minutes: int = 60):
    evo = request.app.state.evolution_engine
    return evo.analyzer.analyze_recent_activity(window_minutes)


# ========== Day 11: Error Learning ==========

@router.get("/evolution/error-analysis")
async def error_analysis(request: Request):
    """Deep-analyze all error types with prevention suggestions."""
    evo = request.app.state.evolution_engine
    return evo.analyze_errors()


@router.get("/evolution/error-summary")
async def error_summary(request: Request):
    """Get error learning summary statistics."""
    evo = request.app.state.evolution_engine
    return evo.get_error_summary()


# ========== Day 11: Memory Consolidation ==========

@router.post("/evolution/consolidate-memory")
async def consolidate_memory(request: Request):
    """Run full memory consolidation cycle."""
    evo = request.app.state.evolution_engine
    return evo.run_memory_consolidation()


@router.get("/evolution/memory-report")
async def memory_report(request: Request):
    """Get memory consolidation report."""
    evo = request.app.state.evolution_engine
    return evo.get_memory_report()


@router.post("/evolution/apply-decay")
async def apply_decay(request: Request):
    """Apply importance decay to old memories."""
    evo = request.app.state.evolution_engine
    return evo.apply_importance_decay()


# ========== Day 11: Performance Optimization ==========

@router.get("/evolution/performance-summary")
async def performance_summary(request: Request):
    """Get performance summary."""
    evo = request.app.state.evolution_engine
    return evo.get_performance_summary()


@router.get("/evolution/slow-operations")
async def slow_operations(request: Request, threshold_ms: float = 5000):
    """Get slow operations."""
    evo = request.app.state.evolution_engine
    return evo.get_slow_operations(threshold_ms)


@router.get("/evolution/optimization-suggestions")
async def optimization_suggestions(request: Request):
    """Get optimization suggestions."""
    evo = request.app.state.evolution_engine
    return evo.get_optimization_suggestions()


# ========== Day 12: Evolution Reports ==========

@router.post("/evolution/generate-report")
async def generate_report(request: Request, report_type: str = Query("daily")):
    """Generate a daily or weekly evolution report."""
    evo = request.app.state.evolution_engine
    if report_type == "weekly":
        return evo.reporter.generate_weekly_report()
    return evo.reporter.generate_daily_report()


@router.get("/evolution/reports")
async def get_reports(request: Request, report_type: Optional[str] = None, limit: int = 20):
    """Get evolution reports."""
    evo = request.app.state.evolution_engine
    return evo.reporter.get_reports(report_type, limit)


@router.get("/evolution/reports/{report_id}")
async def get_report(report_id: int, request: Request):
    """Get a specific evolution report."""
    evo = request.app.state.evolution_engine
    return evo.reporter.get_report(report_id)


# ========== Day 12: User Feedback ==========

class RecordFeedbackRequest(BaseModel):
    feedback_type: str = "general"
    target_id: Optional[int] = None
    rating: Optional[int] = None
    comment: str = ""


@router.post("/evolution/feedback")
async def record_feedback(req: RecordFeedbackRequest, request: Request):
    """Record user feedback."""
    evo = request.app.state.evolution_engine
    return evo.feedback.record_feedback(req.feedback_type, req.target_id, req.rating, req.comment)


@router.get("/evolution/feedback")
async def get_feedback(request: Request, feedback_type: Optional[str] = None, limit: int = 50):
    """Get user feedback."""
    evo = request.app.state.evolution_engine
    return evo.feedback.get_feedback(feedback_type, limit)


@router.get("/evolution/feedback/stats")
async def feedback_stats(request: Request):
    """Get feedback statistics."""
    evo = request.app.state.evolution_engine
    return evo.feedback.get_feedback_stats()


# ========== Day 12: Scheduler Status ==========

@router.post("/evolution/scheduler-status")
async def update_scheduler_status(request: Request):
    """Update scheduler task status."""
    body = await request.json()
    evo = request.app.state.evolution_engine
    return evo.update_scheduler_status(
        body.get("task_name", ""),
        body.get("status", ""),
        body.get("details", ""),
    )


@router.get("/evolution/scheduler-status")
async def get_scheduler_status(request: Request):
    """Get all scheduler task statuses."""
    evo = request.app.state.evolution_engine
    return evo.get_scheduler_status()
