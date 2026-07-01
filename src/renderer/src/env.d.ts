/// <reference types="vite/client" />

interface Api {
  getAppVersion: () => Promise<string>
  getBackendPort: () => Promise<number>
  getBackendStatus: () => Promise<boolean>
  getConversations: () => Promise<any[]>
  createConversation: (title: string) => Promise<any>
  deleteConversation: (id: number) => Promise<boolean>
  getMessages: (convId: number) => Promise<any[]>
  sendMessage: (convId: number, message: string, model: string, apiKey: string, provider?: string) => Promise<string>
  sendMessageStream: (convId: number, message: string, model: string, apiKey: string, provider?: string) => void
  onStreamChunk: (callback: (data: any) => void) => void
  onStreamDone: (callback: () => void) => void
  onStreamError: (callback: (err: string) => void) => void
  removeStreamListeners: () => void
  getProviders: () => Promise<any>
  getOllamaModels: () => Promise<string[]>
  getCustomProviders: () => Promise<any>
  addCustomProvider: (name: string, baseUrl: string, apiKey: string, models: string[]) => Promise<any>
  deleteCustomProvider: (name: string) => Promise<any>
  getMemoryStats: () => Promise<any>
  searchMemory: (query: string) => Promise<any>
  addEpisodicMemory: (summary: string, details: string, importance: number) => Promise<any>
  listEpisodicMemory: (limit?: number, offset?: number, days?: number, minImportance?: number) => Promise<any[]>
  getEpisodicMemory: (id: number) => Promise<any>
  updateEpisodicMemory: (id: number, data: any) => Promise<any>
  deleteEpisodicMemory: (id: number) => Promise<boolean>
  listSemanticMemory: (limit?: number, offset?: number, category?: string) => Promise<any[]>
  getSemanticMemory: (id: number) => Promise<any>
  getSemanticLinks: (id: number) => Promise<any[]>
  getAllLinks: (limit?: number) => Promise<any[]>
  addSemanticMemory: (key: string, value: string, category?: string, confidence?: number) => Promise<any>
  extractMemory: (role: string, content: string, convId?: number) => Promise<any>
  consolidateMemory: () => Promise<any>
  findSimilarMemories: (threshold?: number) => Promise<any[]>
  mergeMemories: (keepId: number, mergeId: number) => Promise<any>
  getKnowledgeStats: () => Promise<any>
  searchKnowledge: (query: string, filters?: any) => Promise<any>
  importKnowledgeFile: () => Promise<any>
  importKnowledgeText: (title: string, content: string, source: string, tags: string[]) => Promise<any>
  listKnowledgeDocs: (limit: number, offset: number) => Promise<any[]>
  getKnowledgeDoc: (docId: number) => Promise<any>
  deleteKnowledgeDoc: (docId: number) => Promise<boolean>
  addKnowledgeTag: (chunkId: number, tag: string) => Promise<any>
  listKnowledgeTags: (docId?: number) => Promise<any[]>
  removeKnowledgeTag: (chunkId: number, tag: string) => Promise<any>
  batchImportKnowledge: (filePaths: string[]) => Promise<any>
  reindexKnowledge: (docId?: number) => Promise<any>
  // Tasks (Agent Engine)
  getTasks: () => Promise<any[]>
  getTask: (id: number) => Promise<any>
  createTask: (data: any) => Promise<any>
  deleteTask: (id: number) => Promise<any>
  executeTask: (id: number, goal?: string) => Promise<any>
  cancelTask: (id: number) => Promise<any>
  streamTaskSteps: (taskId: number) => void
  onTaskStreamStep: (callback: (data: any) => void) => void
  onTaskStreamDone: (callback: () => void) => void
  removeTaskStreamListeners: () => void

  getDashboard: () => Promise<any>

  // Evolution
  getEvolutionStats: () => Promise<any>
  getEvolutionPatterns: () => Promise<any[]>
  getEvolutionErrors: () => Promise<any[]>
  getEvolutionSuggestions: (status?: string) => Promise<any[]>
  generateEvolutionSuggestions: () => Promise<any[]>
  applyEvolutionSuggestion: (id: number) => Promise<any>
  rejectEvolutionSuggestion: (id: number) => Promise<any>
  analyzeEvolutionActivity: (windowMinutes?: number) => Promise<any>

  // Day 11: Error Learning
  getErrorAnalysis: () => Promise<any[]>
  getErrorSummary: () => Promise<any>

  // Day 11: Memory Consolidation
  consolidateMemoryFull: () => Promise<any>
  getMemoryReport: () => Promise<any>
  applyImportanceDecay: () => Promise<any>

  // Day 11: Performance Optimization
  getPerformanceSummary: () => Promise<any>
  getSlowOperations: (thresholdMs?: number) => Promise<any>
  getOptimizationSuggestions: () => Promise<any[]>

  // Day 12: Evolution Scheduler
  getSchedulerStatus: () => Promise<any[]>
  runSchedulerTask: (name: string) => Promise<boolean>

  // Day 12: Evolution Reports
  generateEvolutionReport: (reportType?: string) => Promise<any>
  getEvolutionReports: (reportType?: string, limit?: number) => Promise<any[]>
  getEvolutionReport: (reportId: number) => Promise<any>

  // Day 12: Evolution Feedback
  recordEvolutionFeedback: (data: any) => Promise<any>
  getEvolutionFeedback: (feedbackType?: string, limit?: number) => Promise<any[]>
  getEvolutionFeedbackStats: () => Promise<any>

  // Day 12: Evolution Scheduler Status
  getEvolutionSchedulerStatus: () => Promise<any[]>

  getSkills: () => Promise<any[]>
  getSkill: (id: number) => Promise<any>
  createSkill: (data: any) => Promise<any>
  updateSkill: (id: number, data: any) => Promise<any>
  deleteSkill: (id: number) => Promise<any>
  executeSkill: (id: number, params?: any) => Promise<any>
  recordSkillFromTask: (taskId: number) => Promise<any>
  getSettings: () => Promise<any>
  setSetting: (key: string, value: string) => Promise<any>
}

interface Window {
  api: Api
}
