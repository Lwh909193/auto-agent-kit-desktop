import { contextBridge, ipcRenderer } from 'electron'

const api = {
  getAppVersion: (): Promise<string> => ipcRenderer.invoke('get-app-version'),
  getBackendPort: (): Promise<number> => ipcRenderer.invoke('get-backend-port'),
  getBackendStatus: (): Promise<boolean> => ipcRenderer.invoke('check-backend'),

  // Chat
  getConversations: (): Promise<any[]> => ipcRenderer.invoke('chat:list-conversations'),
  createConversation: (title: string): Promise<any> => ipcRenderer.invoke('chat:create-conversation', title),
  deleteConversation: (id: number): Promise<boolean> => ipcRenderer.invoke('chat:delete-conversation', id),
  getMessages: (convId: number): Promise<any[]> => ipcRenderer.invoke('chat:get-messages', convId),
  sendMessage: (convId: number, message: string, model: string, apiKey: string, provider?: string): Promise<string> =>
    ipcRenderer.invoke('chat:send-message', convId, message, model, apiKey, provider),
  sendMessageStream: (convId: number, message: string, model: string, apiKey: string, provider?: string): void =>
    ipcRenderer.invoke('chat:send-message-stream', convId, message, model, apiKey, provider),
  onStreamChunk: (callback: (data: any) => void): void => {
    ipcRenderer.on('chat:stream-chunk', (_, data) => callback(data))
  },
  onStreamDone: (callback: () => void): void => {
    ipcRenderer.on('chat:stream-done', () => callback())
  },
  onStreamError: (callback: (err: string) => void): void => {
    ipcRenderer.on('chat:stream-error', (_, err) => callback(err))
  },
  removeStreamListeners: (): void => {
    ipcRenderer.removeAllListeners('chat:stream-chunk')
    ipcRenderer.removeAllListeners('chat:stream-done')
    ipcRenderer.removeAllListeners('chat:stream-error')
  },
  getProviders: (): Promise<any> => ipcRenderer.invoke('chat:get-providers'),
  getOllamaModels: (): Promise<string[]> => ipcRenderer.invoke('chat:get-ollama-models'),

  // Memory
  getMemoryStats: (): Promise<any> => ipcRenderer.invoke('memory:stats'),
  searchMemory: (query: string): Promise<any> => ipcRenderer.invoke('memory:search', query),
  addEpisodicMemory: (summary: string, details: string, importance: number): Promise<any> =>
    ipcRenderer.invoke('memory:add-episodic', summary, details, importance),
  listEpisodicMemory: (limit?: number, offset?: number, days?: number, minImportance?: number): Promise<any[]> =>
    ipcRenderer.invoke('memory:list-episodic', limit || 50, offset || 0, days, minImportance),
  getEpisodicMemory: (id: number): Promise<any> => ipcRenderer.invoke('memory:get-episodic', id),
  updateEpisodicMemory: (id: number, data: any): Promise<any> => ipcRenderer.invoke('memory:update-episodic', id, data),
  deleteEpisodicMemory: (id: number): Promise<boolean> => ipcRenderer.invoke('memory:delete-episodic', id),
  listSemanticMemory: (limit?: number, offset?: number, category?: string): Promise<any[]> =>
    ipcRenderer.invoke('memory:list-semantic', limit || 50, offset || 0, category),
  getSemanticMemory: (id: number): Promise<any> => ipcRenderer.invoke('memory:get-semantic', id),
  getSemanticLinks: (id: number): Promise<any[]> => ipcRenderer.invoke('memory:get-semantic-links', id),
  getAllLinks: (limit?: number): Promise<any[]> => ipcRenderer.invoke('memory:get-all-links', limit || 100),
  addSemanticMemory: (key: string, value: string, category?: string, confidence?: number): Promise<any> =>
    ipcRenderer.invoke('memory:add-semantic', key, value, category || 'general', confidence || 1.0),
  extractMemory: (role: string, content: string, convId?: number): Promise<any> =>
    ipcRenderer.invoke('memory:extract', role, content, convId),
  consolidateMemory: (): Promise<any> => ipcRenderer.invoke('memory:consolidate'),
  findSimilarMemories: (threshold?: number): Promise<any[]> =>
    ipcRenderer.invoke('memory:find-similar', threshold || 0.85),
  mergeMemories: (keepId: number, mergeId: number): Promise<any> =>
    ipcRenderer.invoke('memory:merge', keepId, mergeId),

  // Knowledge
  getKnowledgeStats: (): Promise<any> => ipcRenderer.invoke('knowledge:stats'),
  searchKnowledge: (query: string, filters?: any): Promise<any> => ipcRenderer.invoke('knowledge:search', query, filters),
  importKnowledgeFile: (): Promise<any> => ipcRenderer.invoke('knowledge:import-file'),
  importKnowledgeText: (title: string, content: string, source: string, tags: string[]): Promise<any> =>
    ipcRenderer.invoke('knowledge:import-text', title, content, source, tags),
  listKnowledgeDocs: (limit: number, offset: number): Promise<any[]> =>
    ipcRenderer.invoke('knowledge:list-docs', limit, offset),
  getKnowledgeDoc: (docId: number): Promise<any> => ipcRenderer.invoke('knowledge:get-doc', docId),
  deleteKnowledgeDoc: (docId: number): Promise<boolean> => ipcRenderer.invoke('knowledge:delete-doc', docId),
  addKnowledgeTag: (chunkId: number, tag: string): Promise<any> =>
    ipcRenderer.invoke('knowledge:add-tag', chunkId, tag),
  listKnowledgeTags: (docId?: number): Promise<any[]> =>
    ipcRenderer.invoke('knowledge:list-tags', docId),
  removeKnowledgeTag: (chunkId: number, tag: string): Promise<any> =>
    ipcRenderer.invoke('knowledge:remove-tag', chunkId, tag),
  batchImportKnowledge: (filePaths: string[]): Promise<any> =>
    ipcRenderer.invoke('knowledge:batch-import', filePaths),
  reindexKnowledge: (docId?: number): Promise<any> =>
    ipcRenderer.invoke('knowledge:reindex', docId),

  // Tasks (Agent Engine)
  getTasks: (): Promise<any[]> => ipcRenderer.invoke('tasks:list'),
  getTask: (id: number): Promise<any> => ipcRenderer.invoke('tasks:get', id),
  createTask: (data: any): Promise<any> => ipcRenderer.invoke('tasks:create', data),
  deleteTask: (id: number): Promise<any> => ipcRenderer.invoke('tasks:delete', id),
  executeTask: (id: number, goal?: string): Promise<any> => ipcRenderer.invoke('tasks:execute', id, goal),
  cancelTask: (id: number): Promise<any> => ipcRenderer.invoke('tasks:cancel', id),
  streamTaskSteps: (taskId: number): void => ipcRenderer.invoke('tasks:stream-steps', taskId),
  onTaskStreamStep: (callback: (data: any) => void): void => {
    ipcRenderer.on('tasks:stream-step', (_, data) => callback(data))
  },
  onTaskStreamDone: (callback: () => void): void => {
    ipcRenderer.on('tasks:stream-done', () => callback())
  },
  removeTaskStreamListeners: (): void => {
    ipcRenderer.removeAllListeners('tasks:stream-step')
    ipcRenderer.removeAllListeners('tasks:stream-done')
  },

  // Dashboard
  getDashboard: (): Promise<any> => ipcRenderer.invoke('dashboard:get'),

  // Evolution
  getEvolutionStats: (): Promise<any> => ipcRenderer.invoke('evolution:stats'),
  getEvolutionPatterns: (): Promise<any[]> => ipcRenderer.invoke('evolution:patterns'),
  getEvolutionErrors: (): Promise<any[]> => ipcRenderer.invoke('evolution:errors'),
  getEvolutionSuggestions: (status?: string): Promise<any[]> => ipcRenderer.invoke('evolution:suggestions', status),
  generateEvolutionSuggestions: (): Promise<any[]> => ipcRenderer.invoke('evolution:generate-suggestions'),
  applyEvolutionSuggestion: (id: number): Promise<any> => ipcRenderer.invoke('evolution:apply-suggestion', id),
  rejectEvolutionSuggestion: (id: number): Promise<any> => ipcRenderer.invoke('evolution:reject-suggestion', id),
  analyzeEvolutionActivity: (windowMinutes?: number): Promise<any> => ipcRenderer.invoke('evolution:analyze', windowMinutes || 60),

  // Day 11: Error Learning
  getErrorAnalysis: (): Promise<any[]> => ipcRenderer.invoke('evolution:error-analysis'),
  getErrorSummary: (): Promise<any> => ipcRenderer.invoke('evolution:error-summary'),

  // Day 11: Memory Consolidation
  consolidateMemoryFull: (): Promise<any> => ipcRenderer.invoke('evolution:consolidate-memory'),
  getMemoryReport: (): Promise<any> => ipcRenderer.invoke('evolution:memory-report'),
  applyImportanceDecay: (): Promise<any> => ipcRenderer.invoke('evolution:apply-decay'),

  // Day 11: Performance Optimization
  getPerformanceSummary: (): Promise<any> => ipcRenderer.invoke('evolution:performance-summary'),
  getSlowOperations: (thresholdMs?: number): Promise<any> => ipcRenderer.invoke('evolution:slow-operations', thresholdMs || 5000),
  getOptimizationSuggestions: (): Promise<any[]> => ipcRenderer.invoke('evolution:optimization-suggestions'),

  // Evolution Scheduler
  getSchedulerStatus: (): Promise<any[]> => ipcRenderer.invoke('scheduler:status'),
  runSchedulerTask: (name: string): Promise<boolean> => ipcRenderer.invoke('scheduler:run-now', name),

  // Evolution Reports
  generateEvolutionReport: (reportType?: string): Promise<any> => ipcRenderer.invoke('evolution:generate-report', reportType || 'daily'),
  getEvolutionReports: (reportType?: string, limit?: number): Promise<any[]> => ipcRenderer.invoke('evolution:get-reports', reportType, limit || 20),
  getEvolutionReport: (reportId: number): Promise<any> => ipcRenderer.invoke('evolution:get-report', reportId),

  // Evolution Feedback
  recordEvolutionFeedback: (data: any): Promise<any> => ipcRenderer.invoke('evolution:record-feedback', data),
  getEvolutionFeedback: (feedbackType?: string, limit?: number): Promise<any[]> => ipcRenderer.invoke('evolution:get-feedback', feedbackType, limit || 50),
  getEvolutionFeedbackStats: (): Promise<any> => ipcRenderer.invoke('evolution:get-feedback-stats'),

  // Evolution Scheduler Status
  getEvolutionSchedulerStatus: (): Promise<any[]> => ipcRenderer.invoke('evolution:get-scheduler-status'),

  getSkills: (): Promise<any[]> => ipcRenderer.invoke('skills:list'),
  getSkill: (id: number): Promise<any> => ipcRenderer.invoke('skills:get', id),
  createSkill: (data: any): Promise<any> => ipcRenderer.invoke('skills:create', data),
  updateSkill: (id: number, data: any): Promise<any> => ipcRenderer.invoke('skills:update', id, data),
  deleteSkill: (id: number): Promise<any> => ipcRenderer.invoke('skills:delete', id),
  executeSkill: (id: number, params?: any): Promise<any> => ipcRenderer.invoke('skills:execute', id, params),
  recordSkillFromTask: (taskId: number): Promise<any> => ipcRenderer.invoke('skills:record-from-task', taskId),
  getSettings: (): Promise<any> => ipcRenderer.invoke('settings:get'),
  setSetting: (key: string, value: string): Promise<any> => ipcRenderer.invoke('settings:set', key, value),
}

contextBridge.exposeInMainWorld('api', api)
