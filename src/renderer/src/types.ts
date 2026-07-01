export interface Conversation {
  id: number; title: string; model: string; created_at: string
}
export interface Message {
  id: number; role: string; content: string; created_at: string
}
export interface MemoryStats {
  episodic: number; semantic: number; procedural: number; links: number
  cross_type_links?: number; evolution_events?: number; unresolved_conflicts?: number
}
export interface KnowledgeStats {
  docs: number; chunks: number; tags?: number; fts_available: boolean
  by_type?: Record<string, number>
}
export interface DashboardData {
  tasks_today: number; messages_today: number; memories_today: number
  success_rate: number; skill_usage: number; recent_metrics: Record<string, number>
}
export interface Skill {
  id: number; name: string; description: string; category: string; enabled: boolean; usage_count: number
}
export interface Task {
  id: number; title: string; status: string; created_at: string
}

const API = window.api
