import { app, shell, BrowserWindow, ipcMain, dialog, globalShortcut, Tray, Menu, nativeImage } from 'electron'
import { join } from 'path'
import { electronApp, optimizer, is } from '@electron-toolkit/utils'
import { spawn, ChildProcess } from 'child_process'
import * as http from 'http'

let backendProcess: ChildProcess | null = null
const BACKEND_PORT = 8456
const BACKEND_URL = `http://127.0.0.1:${BACKEND_PORT}`

// ========== Evolution Scheduler ==========

interface SchedulerTask {
  name: string
  intervalMs: number
  lastRun: number
  timer: ReturnType<typeof setInterval> | null
  handler: () => Promise<void>
}

class EvolutionScheduler {
  private tasks: Map<string, SchedulerTask> = new Map()
  private started = false

  register(name: string, intervalMs: number, handler: () => Promise<void>): void {
    this.tasks.set(name, { name, intervalMs, lastRun: 0, timer: null, handler })
  }

  start(): void {
    if (this.started) return
    this.started = true
    console.log('[scheduler] Starting evolution scheduler')

    for (const [name, task] of this.tasks) {
      // Run immediately on start
      task.handler().catch(e => console.error(`[scheduler] ${name} initial run failed:`, e))
      // Then run on interval
      task.timer = setInterval(() => {
        task.handler().catch(e => console.error(`[scheduler] ${name} run failed:`, e))
      }, task.intervalMs)
      task.lastRun = Date.now()
      console.log(`[scheduler] Registered task: ${name} (every ${task.intervalMs / 1000}s)`)
    }
  }

  stop(): void {
    for (const [name, task] of this.tasks) {
      if (task.timer) {
        clearInterval(task.timer)
        task.timer = null
      }
    }
    this.started = false
    console.log('[scheduler] Evolution scheduler stopped')
  }

  getStatus(): Array<{ name: string; intervalMs: number; lastRun: number; running: boolean }> {
    const result: Array<{ name: string; intervalMs: number; lastRun: number; running: boolean }> = []
    for (const [name, task] of this.tasks) {
      result.push({ name, intervalMs: task.intervalMs, lastRun: task.lastRun, running: task.timer !== null })
    }
    return result
  }

  async runNow(name: string): Promise<boolean> {
    const task = this.tasks.get(name)
    if (!task) return false
    try {
      await task.handler()
      task.lastRun = Date.now()
      return true
    } catch (e) {
      console.error(`[scheduler] Manual run ${name} failed:`, e)
      return false
    }
  }
}

const scheduler = new EvolutionScheduler()

function backendPost(path: string, body: any): Promise<any> {
  return new Promise((resolve, reject) => {
    const json = JSON.stringify(body)
    const req = http.request(`${BACKEND_URL}${path}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'Content-Length': Buffer.byteLength(json) }
    }, (res) => {
      let data = ''
      res.on('data', (chunk) => data += chunk)
      res.on('end', () => {
        try { resolve(JSON.parse(data)) }
        catch { resolve(data) }
      })
    })
    req.on('error', reject)
    req.write(json)
    req.end()
  })
}

// ========== Python Backend Management ==========

function startBackend(): void {
  // In production (packaged), backend is in extraResources at process.resourcesPath
  // In dev, it's at app root
  const backendPath = is.dev
    ? join(app.getAppPath(), 'backend')
    : join(process.resourcesPath, 'backend')
  const pythonPath = 'python3'

  backendProcess = spawn(pythonPath, ['run.py'], {
    cwd: backendPath,
    env: { ...process.env, BACKEND_PORT: String(BACKEND_PORT) },
    stdio: ['ignore', 'pipe', 'pipe']
  })

  backendProcess.stdout?.on('data', (data: Buffer) => {
    console.log(`[backend] ${data.toString().trim()}`)
  })

  backendProcess.stderr?.on('data', (data: Buffer) => {
    console.error(`[backend] ${data.toString().trim()}`)
  })

  backendProcess.on('exit', (code) => {
    console.log(`[backend] exited with code ${code}`)
    backendProcess = null
  })
}

function stopBackend(): void {
  if (backendProcess) {
    backendProcess.kill()
    backendProcess = null
  }
}

// ========== HTTP Helper ==========

function backendGet(path: string): Promise<any> {
  return new Promise((resolve, reject) => {
    http.get(`${BACKEND_URL}${path}`, (res) => {
      let data = ''
      res.on('data', (chunk) => data += chunk)
      res.on('end', () => {
        try { resolve(JSON.parse(data)) }
        catch { resolve(data) }
      })
    }).on('error', reject)
  })
}

function backendPut(path: string, body: any): Promise<any> {
  return new Promise((resolve, reject) => {
    const json = JSON.stringify(body)
    const req = http.request(`${BACKEND_URL}${path}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json', 'Content-Length': Buffer.byteLength(json) }
    }, (res) => {
      let data = ''
      res.on('data', (chunk) => data += chunk)
      res.on('end', () => {
        try { resolve(JSON.parse(data)) }
        catch { resolve(data) }
      })
    })
    req.on('error', reject)
    req.write(json)
    req.end()
  })
}

function backendDelete(path: string): Promise<any> {
  return new Promise((resolve, reject) => {
    const req = http.request(`${BACKEND_URL}${path}`, {
      method: 'DELETE',
    }, (res) => {
      let data = ''
      res.on('data', (chunk) => data += chunk)
      res.on('end', () => {
        try { resolve(JSON.parse(data)) }
        catch { resolve(data) }
      })
    })
    req.on('error', reject)
    req.end()
  })
}

// ========== Window Management ==========

let mainWindow: BrowserWindow | null = null
let crashCount = 0
const MAX_CRASH_RECOVERY = 5
let rendererWatchdog: ReturnType<typeof setInterval> | null = null

function createWindow(): void {
  if (mainWindow && !mainWindow.isDestroyed()) {
    try { mainWindow.destroy() } catch {}
  }

  mainWindow = new BrowserWindow({
    width: 1200,
    height: 800,
    minWidth: 900,
    minHeight: 600,
    show: false,
    autoHideMenuBar: true,
    backgroundColor: '#1a1a2e',
    webPreferences: {
      preload: join(__dirname, '../preload/index.js'),
      sandbox: false,
      contextIsolation: true,
      nodeIntegration: false,
      webgl: true,
      webviewTag: true
    }
  })

  mainWindow.on('ready-to-show', () => {
    mainWindow?.show()
  })

  // Close to tray instead of quitting
  mainWindow.on('close', (event) => {
    if (!isQuitting) {
      event.preventDefault()
      mainWindow?.hide()
    }
  })

  // Robust crash recovery: destroy and recreate window
  mainWindow.webContents.on('crashed', (_event, _killed) => {
    crashCount++
    console.log(`[main] Renderer crashed (${crashCount}/${MAX_CRASH_RECOVERY}), recreating window...`)
    if (crashCount <= MAX_CRASH_RECOVERY) {
      setTimeout(() => {
        createWindow()
      }, 2000)
    }
  })

  mainWindow.webContents.on('unresponsive', () => {
    console.log('[main] Renderer unresponsive, reloading...')
    setTimeout(() => {
      mainWindow?.reload()
    }, 3000)
  })

  mainWindow.webContents.on('responsive', () => {
    console.log('[main] Renderer responsive again')
  })

  mainWindow.webContents.on('did-finish-load', () => {
    crashCount = 0
    console.log('[main] Renderer loaded successfully')
  })

  mainWindow.webContents.on('did-fail-load', (_event, errorCode, errorDescription) => {
    console.log(`[main] Renderer failed to load: ${errorCode} ${errorDescription}`)
    crashCount++
    if (crashCount <= MAX_CRASH_RECOVERY) {
      setTimeout(() => createWindow(), 3000)
    }
  })

  // Capture renderer console logs for diagnostics
  // Note: Electron console-message uses positional args (event, level, message, line, sourceId)
  mainWindow.webContents.on('console-message', (_event: any, level: number, message: string, line: number, sourceId: string) => {
    const levelName = ['verbose', 'info', 'warning', 'error'][level] || 'unknown'
    if (level >= 2) {
      console.log(`[renderer:${levelName}] ${message} (${sourceId}:${line})`)
    }
  })

  mainWindow.webContents.on('destroyed', () => {
    console.log('[main] Renderer destroyed')
  })

  mainWindow.webContents.setWindowOpenHandler((details) => {
    shell.openExternal(details.url)
    return { action: 'deny' }
  })

  if (is.dev && process.env['ELECTRON_RENDERER_URL']) {
    mainWindow.loadURL(process.env['ELECTRON_RENDERER_URL'])
  } else {
    mainWindow.loadFile(join(__dirname, '../renderer/index.html'))
  }

  // Start renderer watchdog: ping every 30s to detect silent death
  startRendererWatchdog()
}

function startRendererWatchdog(): void {
  if (rendererWatchdog) clearInterval(rendererWatchdog)
  rendererWatchdog = setInterval(() => {
    if (!mainWindow || mainWindow.isDestroyed()) return
    try {
      // Try to execute JS in renderer to check if it's alive
      mainWindow.webContents.executeJavaScript('true').catch(() => {
        console.log('[watchdog] Renderer unresponsive, attempting recovery...')
        crashCount++
        if (crashCount <= MAX_CRASH_RECOVERY) {
          createWindow()
        }
      })
    } catch {
      // ignore
    }
  }, 30000)
}

// ========== IPC Handlers ==========

function setupScheduler(): void {
  // Memory extraction: every 10 messages (approximate ~5 min)
  scheduler.register('memory-extract', 5 * 60 * 1000, async () => {
    try {
      const stats = await backendGet('/api/memory/stats')
      const lastRun = scheduler.getStatus().find(s => s.name === 'memory-extract')?.lastRun || 0
      await backendPost('/api/evolution/scheduler-status', {
        task_name: 'memory-extract',
        status: 'ok',
        details: `Memories: ${stats.episodic || 0} episodic, ${stats.semantic || 0} semantic`
      })
    } catch (e: any) {
      await backendPost('/api/evolution/scheduler-status', {
        task_name: 'memory-extract', status: 'error', details: e.message
      })
    }
  })

  // Pattern analysis: every 30 minutes
  scheduler.register('pattern-analysis', 30 * 60 * 1000, async () => {
    try {
      const analysis = await backendGet('/api/evolution/analyze?window_minutes=30')
      await backendPost('/api/evolution/scheduler-status', {
        task_name: 'pattern-analysis', status: 'ok',
        details: `Messages: ${analysis.messages}, Tasks: ${analysis.tasks}`
      })
    } catch (e: any) {
      await backendPost('/api/evolution/scheduler-status', {
        task_name: 'pattern-analysis', status: 'error', details: e.message
      })
    }
  })

  // Daily report: every 24 hours
  scheduler.register('daily-report', 24 * 60 * 60 * 1000, async () => {
    try {
      const report = await backendPost('/api/evolution/generate-report?report_type=daily', {})
      console.log('[scheduler] Daily report generated:', report.summary?.substring(0, 80))
      await backendPost('/api/evolution/scheduler-status', {
        task_name: 'daily-report', status: 'ok',
        details: report.summary?.substring(0, 100) || 'Report generated'
      })
    } catch (e: any) {
      await backendPost('/api/evolution/scheduler-status', {
        task_name: 'daily-report', status: 'error', details: e.message
      })
    }
  })

  // Memory consolidation: every 6 hours
  scheduler.register('memory-consolidation', 6 * 60 * 60 * 1000, async () => {
    try {
      const result = await backendPost('/api/evolution/consolidate-memory', {})
      await backendPost('/api/evolution/scheduler-status', {
        task_name: 'memory-consolidation', status: 'ok',
        details: `Decayed: ${result.decay?.decayed_episodic || 0} ep, ${result.decay?.decayed_semantic || 0} sem`
      })
    } catch (e: any) {
      await backendPost('/api/evolution/scheduler-status', {
        task_name: 'memory-consolidation', status: 'error', details: e.message
      })
    }
  })

  // Performance recording: after each task completion (triggered by IPC)
  // This is handled by the task execution flow

  scheduler.start()
}

function registerIpcHandlers(): void {
  ipcMain.handle('get-app-version', () => app.getVersion())
  ipcMain.handle('get-backend-port', () => BACKEND_PORT)
  ipcMain.handle('check-backend', async () => {
    try {
      const res = await backendGet('/api/health')
      return res.status === 'ok'
    } catch { return false }
  })

  // Export / Import
  ipcMain.handle('chat:export', (_, convId) => backendGet(`/api/chat/export/${convId}`))
  ipcMain.handle('chat:export-all', () => backendGet('/api/chat/export-all'))
  ipcMain.handle('chat:import', async () => {
    const result = await dialog.showOpenDialog({
      properties: ['openFile'],
      filters: [{ name: '对话备份', extensions: ['json'] }]
    })
    if (result.canceled || result.filePaths.length === 0) return null
    const fs = require('fs')
    const raw = fs.readFileSync(result.filePaths[0], 'utf-8')
    const data = JSON.parse(raw)
    return await backendPost('/api/chat/import', { data })
  })

  // Generic HTTP methods for custom API calls
  ipcMain.handle('http:get', (_, path: string) => backendGet(path))
  ipcMain.handle('http:post', (_, path: string, body: any) => backendPost(path, body))
  ipcMain.handle('http:del', (_, path: string) => backendDelete(path))

  // Image upload
  ipcMain.handle('chat:pick-and-upload-image', async () => {
    const result = await dialog.showOpenDialog({
      properties: ['openFile'],
      filters: [{ name: 'Images', extensions: ['jpg', 'jpeg', 'png', 'gif', 'webp'] }]
    })
    if (result.canceled || result.filePaths.length === 0) return null
    const filePath = result.filePaths[0]
    return await backendPost('/api/chat/upload-image', { path: filePath })
  })

  // Chat
  ipcMain.handle('chat:list-conversations', () => backendGet('/api/chat/conversations'))
  ipcMain.handle('chat:create-conversation', (_, title) =>
    backendPost('/api/chat/conversations', { title }))
  ipcMain.handle('chat:delete-conversation', (_, id) =>
    backendPost(`/api/chat/conversations/${id}/delete`, {}).then(() => true).catch(() => false))
  ipcMain.handle('chat:get-messages', (_, convId) =>
    backendGet(`/api/chat/conversations/${convId}`).then(r => r.messages || []))
  ipcMain.handle('chat:send-message', async (_, convId, message, model, apiKey, provider) => {
    const res = await backendPost('/api/chat/completions', {
      conversation_id: convId, message, model, api_key: apiKey, provider: provider || 'deepseek'
    })
    return res.content || res.error || 'No response'
  })
  ipcMain.handle('chat:send-message-stream', async (event, convId, message, model, apiKey, provider) => {
    const json = JSON.stringify({
      conversation_id: convId, message, model, api_key: apiKey, provider: provider || 'deepseek'
    })
    const url = `${BACKEND_URL}/api/chat/completions/stream`
    const req = http.request(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'Content-Length': Buffer.byteLength(json) }
    }, (res) => {
      let buffer = ''
      res.on('data', (chunk: Buffer) => {
        buffer += chunk.toString()
        const lines = buffer.split('\n')
        buffer = lines.pop() || ''
        for (const line of lines) {
          if (line.startsWith('data: ')) {
            try {
              const data = JSON.parse(line.slice(6))
              event.sender.send('chat:stream-chunk', data)
            } catch { /* skip malformed */ }
          }
        }
      })
      res.on('end', () => {
        if (buffer.startsWith('data: ')) {
          try {
            const data = JSON.parse(buffer.slice(6))
            event.sender.send('chat:stream-chunk', data)
          } catch { /* skip */ }
        }
        event.sender.send('chat:stream-done')
      })
      res.on('error', (err) => {
        event.sender.send('chat:stream-error', err.message)
      })
    })
    req.on('error', (err) => {
      event.sender.send('chat:stream-error', err.message)
    })
    req.write(json)
    req.end()
  })

  ipcMain.handle('chat:send-message-tool-stream', async (event, convId, message, model, apiKey, provider, images = []) => {
    const json = JSON.stringify({
      conversation_id: convId, message, model, api_key: apiKey, provider: provider || 'deepseek', images
    })
    const url = `${BACKEND_URL}/api/chat/completions/tool-stream`
    const req = http.request(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'Content-Length': Buffer.byteLength(json) }
    }, (res) => {
      let buffer = ''
      res.on('data', (chunk: Buffer) => {
        buffer += chunk.toString()
        const lines = buffer.split('\n')
        buffer = lines.pop() || ''
        for (const line of lines) {
          if (line.startsWith('data: ')) {
            try {
              const data = JSON.parse(line.slice(6))
              event.sender.send('chat:stream-chunk', data)
            } catch { /* skip malformed */ }
          }
        }
      })
      res.on('end', () => {
        if (buffer.startsWith('data: ')) {
          try {
            const data = JSON.parse(buffer.slice(6))
            event.sender.send('chat:stream-chunk', data)
          } catch { /* skip */ }
        }
        event.sender.send('chat:stream-done')
      })
      res.on('error', (err) => {
        event.sender.send('chat:stream-error', err.message)
      })
    })
    req.on('error', (err) => {
      event.sender.send('chat:stream-error', err.message)
    })
    req.write(json)
    req.end()
  })
  ipcMain.handle('chat:get-providers', () => backendGet('/api/chat/providers'))
  ipcMain.handle('chat:get-ollama-models', () => backendGet('/api/chat/ollama-models'))
  ipcMain.handle('chat:get-custom-providers', () => backendGet('/api/chat/custom-providers'))
  ipcMain.handle('chat:add-custom-provider', (_, name, baseUrl, apiKey, models) =>
    backendPost('/api/chat/custom-providers', { name, base_url: baseUrl, api_key: apiKey, models }))
  ipcMain.handle('chat:delete-custom-provider', (_, name) =>
    backendDelete(`/api/chat/custom-providers/${encodeURIComponent(name)}`))

  // Memory
  ipcMain.handle('memory:graph', () => backendGet('/api/memory/graph'))
  ipcMain.handle('memory:stats', () => backendGet('/api/memory/stats'))
  ipcMain.handle('memory:search', (_, query) => backendGet(`/api/memory/search?query=${encodeURIComponent(query)}`))
  ipcMain.handle('memory:add-episodic', (_, summary, details, importance) =>
    backendPost('/api/memory/episodic', { summary, details, importance }))
  ipcMain.handle('memory:list-episodic', (_, limit, offset, days, minImportance) => {
    let path = `/api/memory/episodic?limit=${limit}&offset=${offset}`
    if (days) path += `&days=${days}`
    if (minImportance !== undefined && minImportance !== null) path += `&min_importance=${minImportance}`
    return backendGet(path)
  })
  ipcMain.handle('memory:get-episodic', (_, memId) => backendGet(`/api/memory/episodic/${memId}`))
  ipcMain.handle('memory:update-episodic', (_, memId, data) =>
    backendPost(`/api/memory/episodic/${memId}`, data).catch(() => null))
  ipcMain.handle('memory:delete-episodic', (_, memId) =>
    backendPost(`/api/memory/episodic/${memId}`, {}).then(() => true).catch(() => false))
  ipcMain.handle('memory:delete-semantic', (_, memId) =>
    backendDelete(`/api/memory/semantic/${memId}`).then(() => true).catch(() => false))
  ipcMain.handle('memory:list-semantic', (_, limit, offset, category) => {
    let path = `/api/memory/semantic?limit=${limit}&offset=${offset}`
    if (category) path += `&category=${encodeURIComponent(category)}`
    return backendGet(path)
  })
  ipcMain.handle('memory:get-semantic', (_, memId) => backendGet(`/api/memory/semantic/${memId}`))
  ipcMain.handle('memory:get-semantic-links', (_, memId) => backendGet(`/api/memory/semantic/${memId}/links`))
  ipcMain.handle('memory:get-all-links', (_, limit) => backendGet(`/api/memory/links?limit=${limit || 100}`))
  ipcMain.handle('memory:add-semantic', (_, key, value, category, confidence) =>
    backendPost('/api/memory/semantic', { key, value, category, confidence }))
  ipcMain.handle('memory:extract', (_, role, content, convId) =>
    backendPost('/api/memory/extract', { role, content, conversation_id: convId }))
  ipcMain.handle('memory:consolidate', () => backendPost('/api/memory/consolidate', {}))
  ipcMain.handle('memory:find-similar', (_, threshold) =>
    backendGet(`/api/memory/similar?threshold=${threshold || 0.85}`))
  ipcMain.handle('memory:merge', (_, keepId, mergeId) =>
    backendPost('/api/memory/merge', { keep_id: keepId, merge_id: mergeId }))

  // Day 4: Memory Enhancement
  ipcMain.handle('memory:apply-decay', (_, halfLifeDays) =>
    backendPost(`/api/memory/decay?half_life_days=${halfLifeDays || 30}`, {}))
  ipcMain.handle('memory:boost-importance', (_, memId, boost) =>
    backendPost(`/api/memory/boost/${memId}?boost=${boost || 0.1}`, {}))
  ipcMain.handle('memory:forgotten', (_, threshold, limit) =>
    backendGet(`/api/memory/forgotten?threshold=${threshold || 0.2}&limit=${limit || 20}`))
  ipcMain.handle('memory:create-cross-link', (_, episodicId, semanticId, relation, weight) =>
    backendPost('/api/memory/cross-links', { episodic_id: episodicId, semantic_id: semanticId, relation: relation || 'related', weight: weight || 1.0 }))
  ipcMain.handle('memory:cross-links-episodic', (_, episodicId) =>
    backendGet(`/api/memory/cross-links/episodic/${episodicId}`))
  ipcMain.handle('memory:cross-links-semantic', (_, semanticId) =>
    backendGet(`/api/memory/cross-links/semantic/${semanticId}`))
  ipcMain.handle('memory:all-cross-links', (_, limit) =>
    backendGet(`/api/memory/cross-links?limit=${limit || 100}`))
  ipcMain.handle('memory:recent-evolution', (_, limit) =>
    backendGet(`/api/memory/evolution?limit=${limit || 20}`))
  ipcMain.handle('memory:evolution-history', (_, memoryId, memoryType, limit) => {
    let path = `/api/memory/evolution/${memoryId}?limit=${limit || 50}`
    if (memoryType) path += `&memory_type=${memoryType}`
    return backendGet(path)
  })
  ipcMain.handle('memory:schedule-review', (_, memoryId, memoryType) =>
    backendPost('/api/memory/reviews/schedule', { memory_id: memoryId, memory_type: memoryType }))
  ipcMain.handle('memory:perform-review', (_, memoryId, memoryType, quality) =>
    backendPost('/api/memory/reviews/perform', { memory_id: memoryId, memory_type: memoryType, quality }))
  ipcMain.handle('memory:due-reviews', (_, limit) =>
    backendGet(`/api/memory/reviews/due?limit=${limit || 20}`))
  ipcMain.handle('memory:review-stats', () => backendGet('/api/memory/reviews/stats'))
  ipcMain.handle('memory:detect-conflicts', (_, key, value) =>
    backendPost('/api/memory/conflicts/detect', { key, value }))
  ipcMain.handle('memory:resolve-conflict', (_, conflictId, resolution) =>
    backendPost(`/api/memory/conflicts/${conflictId}/resolve`, { resolution }))
  ipcMain.handle('memory:get-conflicts', (_, unresolvedOnly, limit) =>
    backendGet(`/api/memory/conflicts?unresolved_only=${unresolvedOnly ?? true}&limit=${limit || 20}`))

  // Knowledge
  ipcMain.handle('knowledge:stats', () => backendGet('/api/knowledge/stats'))
  ipcMain.handle('knowledge:search', (_, query, filters) =>
    backendPost('/api/knowledge/search', { query, limit: 20, ...(filters || {}) }))
  ipcMain.handle('knowledge:import-file', async () => {
    const result = await dialog.showOpenDialog({
      properties: ['openFile', 'multiSelections'],
      filters: [
        { name: '文档', extensions: ['md', 'txt', 'pdf', 'html', 'json', 'csv', 'yaml', 'yml'] },
        { name: '所有文件', extensions: ['*'] }
      ]
    })
    if (result.canceled || result.filePaths.length === 0) return { imported: 0, errors: [] }
    const imported: string[] = []
    const errors: string[] = []
    for (const filePath of result.filePaths) {
      try {
        const res = await backendPost('/api/knowledge/import-path', { file_path: filePath })
        if (res.error) errors.push(`${filePath.split('\\').pop()}: ${res.error}`)
        else imported.push(filePath.split('\\').pop())
      } catch (e: any) {
        errors.push(`${filePath.split('\\').pop()}: ${e.message}`)
      }
    }
    return { imported: imported.length, errors, names: imported }
  })
  ipcMain.handle('knowledge:import-text', (_, title, content, source, tags) =>
    backendPost('/api/knowledge/import-text', { title, content, source, tags }))
  ipcMain.handle('knowledge:list-docs', (_, limit, offset) =>
    backendGet(`/api/knowledge/docs?limit=${limit}&offset=${offset}`))
  ipcMain.handle('knowledge:get-doc', (_, docId) =>
    backendGet(`/api/knowledge/docs/${docId}`))
  ipcMain.handle('knowledge:delete-doc', (_, docId) =>
    backendPost(`/api/knowledge/docs/${docId}`, {}).then(() => true).catch(() => false))
  ipcMain.handle('knowledge:add-tag', (_, chunkId, tag) =>
    backendPost('/api/knowledge/tags', { chunk_id: chunkId, tag }))
  ipcMain.handle('knowledge:list-tags', (_, docId) =>
    backendGet(`/api/knowledge/tags${docId ? `?doc_id=${docId}` : ''}`))
  ipcMain.handle('knowledge:remove-tag', (_, chunkId, tag) =>
    backendPost('/api/knowledge/tags/remove', { chunk_id: chunkId, tag }))
  ipcMain.handle('knowledge:batch-import', (_, filePaths) =>
    backendPost('/api/knowledge/batch-import', { file_paths: filePaths }))
  ipcMain.handle('knowledge:reindex', (_, docId) =>
    backendPost('/api/knowledge/reindex', { doc_id: docId || null }))

  // Dashboard
  ipcMain.handle('dashboard:get', () => backendGet('/api/dashboard'))
  ipcMain.handle('dashboard:full', () => backendGet('/api/dashboard/full'))

  // Evolution
  ipcMain.handle('evolution:stats', () => backendGet('/api/evolution/stats'))
  ipcMain.handle('evolution:patterns', () => backendGet('/api/evolution/all-patterns'))
  ipcMain.handle('evolution:errors', () => backendGet('/api/evolution/all-errors'))
  ipcMain.handle('evolution:suggestions', (_, status) => backendGet(`/api/evolution/suggestions${status ? '?status=' + status : ''}`))
  ipcMain.handle('evolution:generate-suggestions', () => backendPost('/api/evolution/generate-suggestions', {}))
  ipcMain.handle('evolution:apply-suggestion', (_, id) => backendPost('/api/evolution/apply-suggestion', { suggestion_id: id }))
  ipcMain.handle('evolution:reject-suggestion', (_, id) => backendPost('/api/evolution/reject-suggestion', { suggestion_id: id }))
  ipcMain.handle('evolution:analyze', (_, windowMinutes) => backendGet(`/api/evolution/analyze?window_minutes=${windowMinutes || 60}`))

  // Day 11: Error Learning
  ipcMain.handle('evolution:error-analysis', () => backendGet('/api/evolution/error-analysis'))
  ipcMain.handle('evolution:error-summary', () => backendGet('/api/evolution/error-summary'))

  // Day 11: Memory Consolidation
  ipcMain.handle('evolution:consolidate-memory', () => backendPost('/api/evolution/consolidate-memory', {}))
  ipcMain.handle('evolution:memory-report', () => backendGet('/api/evolution/memory-report'))
  ipcMain.handle('evolution:apply-decay', () => backendPost('/api/evolution/apply-decay', {}))

  // Day 11: Performance Optimization
  ipcMain.handle('evolution:performance-summary', () => backendGet('/api/evolution/performance-summary'))
  ipcMain.handle('evolution:slow-operations', (_, thresholdMs) => backendGet(`/api/evolution/slow-operations?threshold_ms=${thresholdMs || 5000}`))
  ipcMain.handle('evolution:optimization-suggestions', () => backendGet('/api/evolution/optimization-suggestions'))

  ipcMain.handle('skills:list', () => backendGet('/api/skills'))
  ipcMain.handle('skills:get', (_, id) => backendGet(`/api/skills/${id}`))
  ipcMain.handle('skills:create', (_, data) => backendPost('/api/skills', data))
  ipcMain.handle('skills:update', (_, id, data) => backendPut(`/api/skills/${id}`, data))
  ipcMain.handle('skills:delete', (_, id) => backendDelete(`/api/skills/${id}`))
  ipcMain.handle('skills:execute', (_, id, params) => backendPost(`/api/skills/${id}/execute`, { params }))
  ipcMain.handle('skills:record-from-task', (_, taskId) => backendPost(`/api/skills/record-from-task/${taskId}`, {}))
  ipcMain.handle('settings:get', () => backendGet('/api/settings'))
  // Tasks (Agent Engine)
  ipcMain.handle('tasks:list', () => backendGet('/api/tasks'))
  ipcMain.handle('tasks:get', (_, id) => backendGet(`/api/tasks/${id}`))
  ipcMain.handle('tasks:create', (_, data) => backendPost('/api/tasks', data))
  ipcMain.handle('tasks:delete', (_, id) => backendDelete(`/api/tasks/${id}`))
  ipcMain.handle('tasks:execute', (_, id, goal) => backendPost(`/api/tasks/${id}/execute`, { goal }))
  ipcMain.handle('tasks:cancel', (_, id) => backendPost(`/api/tasks/${id}/cancel`, {}))
  ipcMain.handle('tasks:stream-steps', (event, taskId) => {
    const url = `${BACKEND_URL}/api/tasks/${taskId}/steps/stream`
    const req = http.get(url, (res) => {
      let buffer = ''
      res.on('data', (chunk: Buffer) => {
        buffer += chunk.toString()
        const lines = buffer.split('\n')
        buffer = lines.pop() || ''
        for (const line of lines) {
          if (line.startsWith('data: ')) {
            const payload = line.slice(6)
            if (payload === '[DONE]') {
              event.sender.send('tasks:stream-done')
              return
            }
            try {
              const data = JSON.parse(payload)
              event.sender.send('tasks:stream-step', data)
            } catch { /* skip */ }
          }
        }
      })
      res.on('end', () => event.sender.send('tasks:stream-done'))
      res.on('error', () => event.sender.send('tasks:stream-done'))
    })
    req.on('error', () => event.sender.send('tasks:stream-done'))
  })

  // Evolution Scheduler
  ipcMain.handle('scheduler:status', () => scheduler.getStatus())
  ipcMain.handle('scheduler:run-now', (_, name) => scheduler.runNow(name))

  // Evolution Reports
  ipcMain.handle('evolution:generate-report', (_, reportType) => backendPost(`/api/evolution/generate-report?report_type=${reportType || 'daily'}`, {}))
  ipcMain.handle('evolution:get-reports', (_, reportType, limit) => {
    let path = `/api/evolution/reports?limit=${limit || 20}`
    if (reportType) path += `&report_type=${reportType}`
    return backendGet(path)
  })
  ipcMain.handle('evolution:get-report', (_, reportId) => backendGet(`/api/evolution/reports/${reportId}`))

  // Evolution Feedback
  ipcMain.handle('evolution:record-feedback', (_, data) => backendPost('/api/evolution/feedback', data))
  ipcMain.handle('evolution:get-feedback', (_, feedbackType, limit) => {
    let path = `/api/evolution/feedback?limit=${limit || 50}`
    if (feedbackType) path += `&feedback_type=${feedbackType}`
    return backendGet(path)
  })
  ipcMain.handle('evolution:get-feedback-stats', () => backendGet('/api/evolution/feedback/stats'))

  // Evolution Scheduler Status
  ipcMain.handle('evolution:get-scheduler-status', () => backendGet('/api/evolution/scheduler-status'))

  // ========== System API ==========
  ipcMain.handle('system:info', () => backendGet('/api/system/info'))
  ipcMain.handle('system:processes', (_, sortBy, limit) => backendGet(`/api/system/processes?sort_by=${sortBy || 'cpu'}&limit=${limit || 50}`))
  ipcMain.handle('system:process-action', (_, pid, action) => backendPost('/api/system/processes/action', { pid, action }))
  ipcMain.handle('system:exec', (_, command, timeout, workdir) => backendPost('/api/system/exec', { command, timeout: timeout || 30, workdir }))
  ipcMain.handle('system:file-read', (_, path, encoding, maxBytes) => backendPost('/api/system/file/read', { path, encoding: encoding || 'utf-8', max_bytes: maxBytes || 102400 }))
  ipcMain.handle('system:file-write', (_, path, content, encoding) => backendPost('/api/system/file/write', { path, content, encoding: encoding || 'utf-8' }))
  ipcMain.handle('system:file-list', (_, path, pattern) => backendPost('/api/system/file/list', { path, pattern }))
  ipcMain.handle('system:file-delete', (_, path) => backendPost('/api/system/file/delete', { path }))
  ipcMain.handle('system:open', (_, path) => backendPost('/api/system/open', { path }))
  ipcMain.handle('system:clipboard-get', () => backendGet('/api/system/clipboard'))
  ipcMain.handle('system:clipboard-set', (_, content) => backendPost('/api/system/clipboard', { content }))
  ipcMain.handle('system:screenshot', () => backendPost('/api/system/screenshot', {}))
  ipcMain.handle('system:env', () => backendGet('/api/system/env'))
  ipcMain.handle('system:tools', () => backendGet('/api/system/tools'))
  ipcMain.handle('system:tool-execute', (_, name, args) => backendPost('/api/system/tools/execute', { name, args: args || {} }))

  // TTS
  ipcMain.handle('tts:voices', () => backendGet('/api/tts/voices'))
  ipcMain.handle('tts:synthesize', (_, text, voice) => backendPost('/api/tts/synthesize', { text, voice: voice || 'zh-CN-XiaoxiaoNeural' }))

  // ASR (语音识别)
  ipcMain.handle('asr:transcribe', (_, audioBase64, modelSize, language) =>
    backendPost('/api/asr/transcribe', { audio_base64: audioBase64, model_size: modelSize || 'small', language: language || 'zh' }))
  ipcMain.handle('asr:models', () => backendGet('/api/asr/models'))
  ipcMain.handle('asr:status', () => backendGet('/api/asr/status'))
  ipcMain.handle('asr:load', (_, modelSize) => backendPost('/api/asr/load', { model_size: modelSize || 'small' }))

  ipcMain.handle('settings:set', (_, key, value) => {
    // Send as raw string, not JSON.stringify'd
    return new Promise((resolve, reject) => {
      const req = http.request(`${BACKEND_URL}/api/settings/${encodeURIComponent(key)}`, {
        method: 'POST',
        headers: { 'Content-Type': 'text/plain' }
      }, (res) => {
        let data = ''
        res.on('data', (chunk) => data += chunk)
        res.on('end', () => {
          try { resolve(JSON.parse(data)) }
          catch { resolve(data) }
        })
      })
      req.on('error', () => resolve({}))
      req.write(value)
      req.end()
    })
  })
}

// ========== System Tray ==========

let tray: Tray | null = null
let isQuitting = false

function createTray(): void {
  // Create a 16x16 tray icon
  const icon = nativeImage.createEmpty()
  // Use a simple colored square as fallback icon
  const size = 16
  const canvas = Buffer.alloc(size * size * 4, 0)
  // Fill with accent color (blue-ish)
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      const i = (y * size + x) * 4
      canvas[i] = 0x4a      // R
      canvas[i + 1] = 0x9e  // G
      canvas[i + 2] = 0xff  // B
      canvas[i + 3] = 0xff  // A
    }
  }
  const trayIcon = nativeImage.createFromBuffer(canvas, { width: size, height: size })

  tray = new Tray(trayIcon)
  tray.setToolTip('Lynx AI')

  const contextMenu = Menu.buildFromTemplate([
    {
      label: '显示窗口',
      click: () => {
        if (mainWindow && !mainWindow.isDestroyed()) {
          mainWindow.show()
          mainWindow.focus()
        }
      }
    },
    {
      label: '隐藏窗口',
      click: () => {
        if (mainWindow && !mainWindow.isDestroyed()) {
          mainWindow.hide()
        }
      }
    },
    { type: 'separator' },
    {
      label: '退出',
      click: () => {
        isQuitting = true
        scheduler.stop()
        stopBackend()
        app.quit()
      }
    }
  ])

  tray.setContextMenu(contextMenu)

  // Double-click tray icon to show window
  tray.on('double-click', () => {
    if (mainWindow && !mainWindow.isDestroyed()) {
      mainWindow.show()
      mainWindow.focus()
    }
  })
}

// ========== App Lifecycle ==========

// Let Electron auto-detect best renderer (GPU if available, software fallback)
// Explicit GPU disable causes black screen on some Windows configurations
// Crash recovery handles any renderer process failures

// Catch uncaught exceptions in main process
process.on('uncaughtException', (error) => {
  console.error('[main] Uncaught exception:', error.message, error.stack)
})

process.on('unhandledRejection', (reason) => {
  console.error('[main] Unhandled rejection:', reason)
})

app.whenReady().then(() => {
  electronApp.setAppUserModelId('com.aolongzhizun.lynx-ai')

  app.on('browser-window-created', (_, window) => {
    optimizer.watchWindowShortcuts(window)
  })

  registerIpcHandlers()
  startBackend()
  createWindow()
  createTray()

  // Wait for backend to be ready, then start scheduler
  const waitForBackend = setInterval(async () => {
    try {
      const res = await backendGet('/api/health')
      if (res.status === 'ok') {
        clearInterval(waitForBackend)
        console.log('[scheduler] Backend ready, starting evolution scheduler')
        setupScheduler()
      }
    } catch { /* backend not ready yet */ }
  }, 1000)

  // Timeout after 30 seconds
  setTimeout(() => clearInterval(waitForBackend), 30000)

  app.on('activate', function () {
    if (BrowserWindow.getAllWindows().length === 0) createWindow()
  })
})

app.on('window-all-closed', () => {
  // Don't quit if we're recovering from a renderer crash
  if (crashCount > 0 && crashCount <= MAX_CRASH_RECOVERY) {
    console.log('[main] Window closed during crash recovery, waiting for recreate...')
    return
  }
  scheduler.stop()
  stopBackend()
  if (process.platform !== 'darwin') {
    app.quit()
  }
})

app.on('before-quit', () => {
  // Run one final memory consolidation before quit
  backendPost('/api/evolution/consolidate-memory', {}).catch(() => {})
  scheduler.stop()
  stopBackend()
})
