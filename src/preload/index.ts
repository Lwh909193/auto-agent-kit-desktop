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
  sendMessageToolStream: (convId: number, message: string, model: string, apiKey: string, provider?: string, images?: string[]): void =>
    ipcRenderer.invoke('chat:send-message-tool-stream', convId, message, model, apiKey, provider, images || []),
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
  getCustomProviders: (): Promise<any> => ipcRenderer.invoke('chat:get-custom-providers'),
  addCustomProvider: (name: string, baseUrl: string, apiKey: string, models: string[]): Promise<any> =>
    ipcRenderer.invoke('chat:add-custom-provider', name, baseUrl, apiKey, models),
  deleteCustomProvider: (name: string): Promise<any> =>
    ipcRenderer.invoke('chat:delete-custom-provider', name),

  // Image
  pickAndUploadImage: (): Promise<{base64: string; filename: string} | null> =>
    ipcRenderer.invoke('chat:pick-and-upload-image'),

  // Memory
  getMemoryGraph: (): Promise<any> => ipcRenderer.invoke('memory:graph'),
  getMemoryStats: (): Promise<any> => ipcRenderer.invoke('memory:stats'),
  searchMemory: (query: string): Promise<any> => ipcRenderer.invoke('memory:search', query),
  addEpisodicMemory: (summary: string, details: string, importance: number): Promise<any> =>
    ipcRenderer.invoke('memory:add-episodic', summary, details, importance),
  listEpisodicMemory: (limit?: number, offset?: number, days?: number, minImportance?: number): Promise<any[]> =>
    ipcRenderer.invoke('memory:list-episodic', limit || 50, offset || 0, days, minImportance),
  getEpisodicMemory: (id: number): Promise<any> => ipcRenderer.invoke('memory:get-episodic', id),
  updateEpisodicMemory: (id: number, data: any): Promise<any> => ipcRenderer.invoke('memory:update-episodic', id, data),
  deleteEpisodicMemory: (id: number): Promise<boolean> => ipcRenderer.invoke('memory:delete-episodic', id),
  deleteSemanticMemory: (id: number): Promise<boolean> => ipcRenderer.invoke('memory:delete-semantic', id),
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

  // Day 4: Memory Enhancement
  applyDecay: (halfLifeDays?: number): Promise<any> => ipcRenderer.invoke('memory:apply-decay', halfLifeDays || 30),
  boostImportance: (memId: number, boost?: number): Promise<any> => ipcRenderer.invoke('memory:boost-importance', memId, boost || 0.1),
  getForgottenMemories: (threshold?: number, limit?: number): Promise<any[]> =>
    ipcRenderer.invoke('memory:forgotten', threshold || 0.2, limit || 20),
  createCrossLink: (episodicId: number, semanticId: number, relation?: string, weight?: number): Promise<any> =>
    ipcRenderer.invoke('memory:create-cross-link', episodicId, semanticId, relation || 'related', weight || 1.0),
  getCrossLinksForEpisodic: (episodicId: number): Promise<any[]> => ipcRenderer.invoke('memory:cross-links-episodic', episodicId),
  getCrossLinksForSemantic: (semanticId: number): Promise<any[]> => ipcRenderer.invoke('memory:cross-links-semantic', semanticId),
  getAllCrossLinks: (limit?: number): Promise<any[]> => ipcRenderer.invoke('memory:all-cross-links', limit || 100),
  getRecentEvolution: (limit?: number): Promise<any[]> => ipcRenderer.invoke('memory:recent-evolution', limit || 20),
  getEvolutionHistory: (memoryId: number, memoryType?: string, limit?: number): Promise<any[]> =>
    ipcRenderer.invoke('memory:evolution-history', memoryId, memoryType, limit || 50),
  scheduleReview: (memoryId: number, memoryType: string): Promise<any> =>
    ipcRenderer.invoke('memory:schedule-review', memoryId, memoryType),
  performReview: (memoryId: number, memoryType: string, quality: number): Promise<any> =>
    ipcRenderer.invoke('memory:perform-review', memoryId, memoryType, quality),
  getDueReviews: (limit?: number): Promise<any[]> => ipcRenderer.invoke('memory:due-reviews', limit || 20),
  getReviewStats: (): Promise<any> => ipcRenderer.invoke('memory:review-stats'),
  detectConflicts: (key: string, value: string): Promise<any[]> => ipcRenderer.invoke('memory:detect-conflicts', key, value),
  resolveConflict: (conflictId: number, resolution: string): Promise<any> =>
    ipcRenderer.invoke('memory:resolve-conflict', conflictId, resolution),
  getConflicts: (unresolvedOnly?: boolean, limit?: number): Promise<any[]> =>
    ipcRenderer.invoke('memory:get-conflicts', unresolvedOnly ?? true, limit || 20),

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
  getDashboardFull: (): Promise<any> => ipcRenderer.invoke('dashboard:full'),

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

  // System
  getSystemInfo: (): Promise<any> => ipcRenderer.invoke('system:info'),
  listProcesses: (sortBy?: string, limit?: number): Promise<any> => ipcRenderer.invoke('system:processes', sortBy || 'cpu', limit || 50),
  processAction: (pid: number, action: string): Promise<any> => ipcRenderer.invoke('system:process-action', pid, action),
  execCommand: (command: string, timeout?: number, workdir?: string): Promise<any> => ipcRenderer.invoke('system:exec', command, timeout, workdir),
  readFile: (path: string, encoding?: string, maxBytes?: number): Promise<any> => ipcRenderer.invoke('system:file-read', path, encoding, maxBytes),
  writeFile: (path: string, content: string, encoding?: string): Promise<any> => ipcRenderer.invoke('system:file-write', path, content, encoding),
  listDirectory: (path: string, pattern?: string): Promise<any> => ipcRenderer.invoke('system:file-list', path, pattern),
  deleteFile: (path: string): Promise<any> => ipcRenderer.invoke('system:file-delete', path),
  openFile: (path: string): Promise<any> => ipcRenderer.invoke('system:open', path),
  getClipboard: (): Promise<any> => ipcRenderer.invoke('system:clipboard-get'),
  setClipboard: (content: string): Promise<any> => ipcRenderer.invoke('system:clipboard-set', content),
  takeScreenshot: (): Promise<any> => ipcRenderer.invoke('system:screenshot'),
  getEnv: (): Promise<any> => ipcRenderer.invoke('system:env'),
  getTools: (): Promise<any> => ipcRenderer.invoke('system:tools'),
  executeTool: (name: string, args?: any): Promise<any> => ipcRenderer.invoke('system:tool-execute', name, args || {}),

  // TTS
  getTTSVoices: (): Promise<any> => ipcRenderer.invoke('tts:voices'),
  synthesizeTTS: (text: string, voice?: string): Promise<any> => ipcRenderer.invoke('tts:synthesize', text, voice || 'zh-CN-XiaoxiaoNeural'),

  // ASR (语音识别)
  transcribeAudio: (audioBase64: string, modelSize?: string, language?: string): Promise<any> =>
    ipcRenderer.invoke('asr:transcribe', audioBase64, modelSize || 'small', language || 'zh'),
  getASRModels: (): Promise<any> => ipcRenderer.invoke('asr:models'),
  getASRStatus: (): Promise<any> => ipcRenderer.invoke('asr:status'),
  loadASRModel: (modelSize?: string): Promise<any> => ipcRenderer.invoke('asr:load', modelSize || 'small'),

  // Export / Import
  exportConversation: (convId: number): Promise<any> => ipcRenderer.invoke('chat:export', convId),
  exportAllConversations: (): Promise<any> => ipcRenderer.invoke('chat:export-all'),
  importConversation: (): Promise<any> => ipcRenderer.invoke('chat:import'),

  // Generic HTTP methods
  get: (path: string): Promise<any> => ipcRenderer.invoke('http:get', path),
  post: (path: string, body?: any): Promise<any> => ipcRenderer.invoke('http:post', path, body),
  del: (path: string): Promise<any> => ipcRenderer.invoke('http:del', path),
}

contextBridge.exposeInMainWorld('api', api)
