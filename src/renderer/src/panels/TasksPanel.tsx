import { useState, useEffect, useRef } from 'react'
import { Conversation, Message, MemoryStats, KnowledgeStats, DashboardData, Skill, Task } from '../types'
import { API } from '../api'
export function TasksPanel() {
  const [tasks, setTasks] = useState<any[]>([])
  const [selectedTask, setSelectedTask] = useState<any | null>(null)
  const [creating, setCreating] = useState(false)
  const [title, setTitle] = useState('')
  const [desc, setDesc] = useState('')
  const [executing, setExecuting] = useState(false)
  const [streamSteps, setStreamSteps] = useState<any[]>([])
  const [showCreate, setShowCreate] = useState(false)

  const loadTasks = () => { API.getTasks().then(setTasks) }
  useEffect(() => { loadTasks() }, [])

  const statusLabel = (s: string) => {
    const map: Record<string, string> = { pending: '待处理', running: '运行中', completed: '已完成', failed: '失败' }
    return map[s] || s
  }

  const createTask = async () => {
    if (!title.trim()) return
    await API.createTask({ title: title.trim(), description: desc.trim() })
    setTitle('')
    setDesc('')
    setShowCreate(false)
    loadTasks()
  }

  const selectTask = async (t: any) => {
    const detail = await API.getTask(t.id)
    setSelectedTask(detail)
    setStreamSteps([])
  }

  const executeTask = async () => {
    if (!selectedTask) return
    setExecuting(true)
    setStreamSteps([])

    API.onTaskStreamStep((data: any) => {
      setStreamSteps(prev => {
        if (data.type === 'step' || data.type === 'step_update') {
          const exists = prev.find(s => s.step?.id === data.step?.id)
          if (exists) return prev.map(s => s.step?.id === data.step?.id ? data : s)
          return [...prev, data]
        }
        if (data.type === 'init') return prev
        if (data.type === 'done') {
          setExecuting(false)
          API.removeTaskStreamListeners()
          loadTasks()
          API.getTask(selectedTask.id).then(setSelectedTask)
        }
        return prev
      })
    })
    API.onTaskStreamDone(() => {
      setExecuting(false)
      API.removeTaskStreamListeners()
      loadTasks()
      API.getTask(selectedTask.id).then(setSelectedTask)
    })

    API.streamTaskSteps(selectedTask.id)

    try {
      await API.executeTask(selectedTask.id)
    } catch (e: any) {
      setExecuting(false)
      API.removeTaskStreamListeners()
    }
  }

  const cancelTask = async () => {
    if (!selectedTask) return
    await API.cancelTask(selectedTask.id)
    setExecuting(false)
    loadTasks()
    API.getTask(selectedTask.id).then(setSelectedTask)
  }

  const deleteTask = async (id: number) => {
    await API.deleteTask(id)
    if (selectedTask?.id === id) setSelectedTask(null)
    loadTasks()
  }

  const stepIcon = (s: string) => {
    const map: Record<string, string> = { pending: '🟠', in_progress: '🔵', completed: '\u2705', failed: '\u274C', skipped: '\u23ED\uFE0F' }
    return map[s] || '\u26AA'
  }

  return (
    <div className="panel">
      <div className="panel-toolbar">
        <h3>Agent 任务引擎</h3>
        <div className="toolbar-actions">
          <button className="btn-sm" onClick={() => setShowCreate(!showCreate)}>
            {showCreate ? '\u2716 取消' : '+ 新建任务'}
          </button>
          <button className="btn-sm" onClick={loadTasks}>🔄 刷新</button>
        </div>
      </div>

      {showCreate && (
        <div className="create-task-form">
          <input
            className="input"
            placeholder="任务标题（例如：分析 Python 自动化趋势）"
            value={title}
            onChange={e => setTitle(e.target.value)}
            onKeyDown={e => e.key === 'Enter' && createTask()}
          />
          <input
            className="input"
            placeholder="任务描述（可选）"
            value={desc}
            onChange={e => setDesc(e.target.value)}
          />
          <button className="btn-sm" onClick={createTask} disabled={!title.trim()}>
            创建任务
          </button>
        </div>
      )}

      <div className="task-split">
        <div className="task-list-panel">
          <h4>任务列表 ({tasks.length})</h4>
          <div className="task-list">
            {tasks.map(t => (
              <div
                key={t.id}
                className={`task-item ${selectedTask?.id === t.id ? 'active' : ''}`}
                onClick={() => selectTask(t)}
              >
                <div className="task-title">{t.title}</div>
                <div className="task-meta">
                  <span className={`status-${t.status}`}>{statusLabel(t.status)}</span>
                  <span className="task-time">{new Date(t.created_at * 1000).toLocaleString()}</span>
                </div>
              </div>
            ))}
            {tasks.length === 0 && <div className="empty">暂无任务，点击上方新建</div>}
          </div>
        </div>

        <div className="task-detail-panel">
          {selectedTask ? (
            <>
              <div className="task-detail-header">
                <h4>{selectedTask.title}</h4>
                <div className="task-detail-meta">
                  <span className={`status-${selectedTask.status}`}>
                    {statusLabel(selectedTask.status)}
                  </span>
                  {selectedTask.description && <span>{selectedTask.description}</span>}
                  <span className="task-time">
                    {new Date(selectedTask.created_at * 1000).toLocaleString()}
                  </span>
                </div>
              </div>

              <div className="task-controls">
                {selectedTask.status === 'pending' && (
                  <button className="btn-sm btn-primary" onClick={executeTask} disabled={executing}>
                    {executing ? '\u23F3 执行中...' : '\u25B6 执行任务'}
                  </button>
                )}
                {selectedTask.status === 'running' && (
                  <button className="btn-sm btn-danger" onClick={cancelTask}>
                    \u2716 取消执行
                  </button>
                )}
                <button className="btn-sm" onClick={() => deleteTask(selectedTask.id)}>
                  🗑 删除
                </button>
              </div>

              <div className="task-steps">
                <h5>执行步骤</h5>
                {selectedTask.steps && selectedTask.steps.length > 0 ? (
                  <div className="steps-list">
                    {selectedTask.steps.map((step: any, i: number) => {
                      const streamUpdate = streamSteps.find(s => s.step?.id === step.id || s.step?.step_index === step.step_index)
                      const currentStep = streamUpdate?.step || step
                      return (
                        <div key={step.id || i} className={`step-item step-${currentStep.status}`}>
                          <div className="step-icon">{stepIcon(currentStep.status)}</div>
                          <div className="step-content">
                            <div className="step-desc">{currentStep.description}</div>
                            <div className="step-meta">
                              <span className={`status-${currentStep.status}`}>{statusLabel(currentStep.status)}</span>
                              {currentStep.tool_used && <span className="step-tool">{currentStep.tool_used}</span>}
                              {currentStep.duration_ms > 0 && <span>{currentStep.duration_ms.toFixed(0)}ms</span>}
                            </div>
                            {currentStep.result && (
                              <details className="step-details">
                                <summary>查看结果</summary>
                                <pre className="step-result">{typeof currentStep.result === 'string' ? currentStep.result : JSON.stringify(currentStep.result, null, 2)}</pre>
                              </details>
                            )}
                            {currentStep.error && (
                              <div className="step-error">{currentStep.error}</div>
                            )}
                          </div>
                        </div>
                      )
                    })}
                  </div>
                ) : (
                  <div className="empty">
                    {selectedTask.status === 'pending'
                      ? '点击执行按钮自动分解步骤'
                      : '暂无步骤信息'}
                  </div>
                )}
              </div>

              {streamSteps.length > 0 && (
                <div className="execution-log">
                  <h5>执行日志</h5>
                  <div className="log-entries">
                    {streamSteps.map((entry, i) => (
                      <div key={i} className="log-entry">
                        <span className="log-time">[{new Date().toLocaleTimeString()}]</span>
                        <span className={`log-type log-${entry.type || 'info'}`}>{entry.type || 'info'}</span>
                        <span className="log-msg">
                          {entry.step?.description || entry.status || JSON.stringify(entry).slice(0, 100)}
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </>
          ) : (
            <div className="empty-state">
              <div className="empty-icon">🤖</div>
              <p>选择一个任务查看详情，或新建一个任务开始使用 Agent 引擎</p>
              <p className="hint">Agent 引擎会自动将目标分解为步骤并逐步执行</p>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

