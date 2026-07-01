import { useState, useEffect, useRef } from 'react'
import { API } from '../api'

export function TasksSubAgentPanel() {
  const [tab, setTab] = useState<'tasks' | 'subagents'>('tasks')

  return (
    <div className="panel">
      <div className="system-toolbar">
        <button className={`tab-btn ${tab === 'tasks' ? 'active' : ''}`} onClick={() => setTab('tasks')}>📋 任务</button>
        <button className={`tab-btn ${tab === 'subagents' ? 'active' : ''}`} onClick={() => setTab('subagents')}>🤖 子代理</button>
      </div>
      {tab === 'tasks' && <TasksSubPanel />}
      {tab === 'subagents' && <SubAgentSubPanel />}
    </div>
  )
}

// ========== 任务子面板 ==========
function TasksSubPanel() {
  const [tasks, setTasks] = useState<any[]>([])
  const [loading, setLoading] = useState(false)
  const [showCreate, setShowCreate] = useState(false)
  const [newTask, setNewTask] = useState({ name: '', description: '', steps: '' })
  const [executing, setExecuting] = useState<string | null>(null)
  const [taskLog, setTaskLog] = useState<any>(null)

  const loadTasks = async () => {
    setLoading(true)
    try {
      const r = await API.get('/api/tasks')
      setTasks(r?.tasks || r || [])
    } catch (e) {
      console.error('加载任务失败:', e)
    }
    setLoading(false)
  }

  useEffect(() => { loadTasks() }, [])

  const createTask = async () => {
    if (!newTask.name.trim()) return
    try {
      const steps = newTask.steps.split('\n').filter(Boolean).map((s: string) => ({ action: s.trim() }))
      await API.post('/api/tasks', {
        name: newTask.name,
        description: newTask.description,
        steps,
      })
      setShowCreate(false)
      setNewTask({ name: '', description: '', steps: '' })
      loadTasks()
    } catch (e) {
      console.error('创建任务失败:', e)
    }
  }

  const executeTask = async (taskId: string) => {
    setExecuting(taskId)
    setTaskLog(null)
    try {
      const r = await API.post(`/api/tasks/${taskId}/execute`, {})
      setTaskLog(r)
    } catch (e) {
      setTaskLog({ error: String(e) })
    }
    setExecuting(null)
  }

  const deleteTask = async (taskId: string) => {
    if (!confirm('确定删除此任务？')) return
    try {
      await API.del(`/api/tasks/${taskId}`)
      loadTasks()
    } catch (e) {
      console.error('删除失败:', e)
    }
  }

  return (
    <div>
      <div className="panel-header" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 12 }}>
        <h3>任务管理</h3>
        <button className="btn btn-primary btn-sm" onClick={() => setShowCreate(!showCreate)}>
          {showCreate ? '取消' : '+ 创建任务'}
        </button>
      </div>

      {showCreate && (
        <div className="card mb-2" style={{ padding: 12, background: 'var(--bg2)', borderRadius: 'var(--radius)', marginBottom: 12 }}>
          <h4 style={{ marginBottom: 8 }}>创建新任务</h4>
          <div className="form-row" style={{ marginBottom: 6 }}>
            <label style={{ minWidth: 60, display: 'inline-block' }}>名称</label>
            <input className="input-sm" value={newTask.name} onChange={e => setNewTask({...newTask, name: e.target.value})} placeholder="任务名称" />
          </div>
          <div className="form-row" style={{ marginBottom: 6 }}>
            <label style={{ minWidth: 60, display: 'inline-block' }}>描述</label>
            <input className="input-sm" value={newTask.description} onChange={e => setNewTask({...newTask, description: e.target.value})} placeholder="可选描述" />
          </div>
          <div className="form-row" style={{ marginBottom: 6 }}>
            <label style={{ minWidth: 60, display: 'inline-block', verticalAlign: 'top' }}>步骤</label>
            <textarea className="input-textarea" value={newTask.steps} onChange={e => setNewTask({...newTask, steps: e.target.value})}
              placeholder="每行一个步骤&#10;例如:&#10;搜索最新AI新闻&#10;总结要点&#10;生成报告"
              rows={5} style={{ flex: 1 }} />
          </div>
          <button className="btn btn-primary mt-1" onClick={createTask}>保存</button>
        </div>
      )}

      {loading ? (
        <div className="loading">加载中...</div>
      ) : tasks.length === 0 ? (
        <div className="empty-state">暂无任务，点击上方按钮创建</div>
      ) : (
        <div className="task-list">
          {tasks.map((task: any) => (
            <div key={task.id || task.name} className="card" style={{ marginBottom: 8, padding: 12 }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                <div>
                  <h4 style={{ margin: 0 }}>{task.name}</h4>
                  {task.description && <div className="text-muted" style={{ fontSize: 12, marginTop: 2 }}>{task.description}</div>}
                </div>
                <div style={{ display: 'flex', gap: 4 }}>
                  <button className="btn btn-sm" onClick={() => executeTask(task.id)} disabled={executing === task.id}>
                    {executing === task.id ? '执行中...' : '执行'}
                  </button>
                  <button className="btn btn-sm btn-danger" onClick={() => deleteTask(task.id)}>删除</button>
                </div>
              </div>
              {task.steps && task.steps.length > 0 && (
                <div style={{ marginTop: 8, fontSize: 12, color: 'var(--text-muted)' }}>
                  步骤 ({task.steps.length}): {task.steps.map((s: any) => s.action || s).join(' → ')}
                </div>
              )}
              {task.status && (
                <div className="mt-1" style={{ fontSize: 12 }}>
                  状态: <span className={`status-dot ${task.status === 'completed' ? 'online' : task.status === 'running' ? 'busy' : 'offline'}`} /> {task.status}
                </div>
              )}
            </div>
          ))}
        </div>
      )}

      {taskLog && (
        <div className="card mt-2" style={{ padding: 12, marginTop: 12 }}>
          <h4 style={{ marginBottom: 8 }}>执行日志</h4>
          {taskLog.error ? (
            <div className="error-text">错误: {taskLog.error}</div>
          ) : (
            <pre className="log-viewer" style={{ maxHeight: 300, overflow: 'auto', fontSize: 12, background: 'var(--bg2)', padding: 8, borderRadius: 'var(--radius)' }}>
              {JSON.stringify(taskLog, null, 2)}
            </pre>
          )}
        </div>
      )}
    </div>
  )
}

// ========== 子代理子面板 ==========
function SubAgentSubPanel() {
  const [agents, setAgents] = useState<any[]>([])
  const [loading, setLoading] = useState(false)
  const [showCreate, setShowCreate] = useState(false)
  const [newAgent, setNewAgent] = useState({ name: '', task: '', model: '', mode: 'run' })
  const [agentLog, setAgentLog] = useState<any>(null)
  const [selectedAgent, setSelectedAgent] = useState<string | null>(null)
  const pollRef = useRef<any>(null)

  const loadAgents = async () => {
    try {
      const r = await API.get('/api/sub-agents')
      setAgents(r?.agents || r || [])
    } catch (e) {
      console.error('加载子代理失败:', e)
    }
  }

  useEffect(() => {
    setLoading(true)
    loadAgents().then(() => setLoading(false))
    return () => { if (pollRef.current) clearInterval(pollRef.current) }
  }, [])

  const createAgent = async () => {
    if (!newAgent.name.trim() || !newAgent.task.trim()) return
    try {
      await API.post('/api/sub-agents', {
        name: newAgent.name,
        task: newAgent.task,
        model: newAgent.model || undefined,
        mode: newAgent.mode,
      })
      setShowCreate(false)
      setNewAgent({ name: '', task: '', model: '', mode: 'run' })
      loadAgents()
    } catch (e) {
      console.error('创建子代理失败:', e)
    }
  }

  const viewAgentLog = async (agentId: string) => {
    setSelectedAgent(agentId)
    try {
      const r = await API.get(`/api/sub-agents/${agentId}`)
      setAgentLog(r)
    } catch (e) {
      setAgentLog({ error: String(e) })
    }
  }

  const deleteAgent = async (agentId: string) => {
    if (!confirm('确定删除此子代理？')) return
    try {
      await API.del(`/api/sub-agents/${agentId}`)
      if (selectedAgent === agentId) { setSelectedAgent(null); setAgentLog(null) }
      loadAgents()
    } catch (e) {
      console.error('删除失败:', e)
    }
  }

  return (
    <div>
      <div className="panel-header" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 12 }}>
        <h3>子代理管理</h3>
        <div style={{ display: 'flex', gap: 6 }}>
          <button className="btn btn-sm" onClick={loadAgents}>刷新</button>
          <button className="btn btn-primary btn-sm" onClick={() => setShowCreate(!showCreate)}>
            {showCreate ? '取消' : '+ 创建'}
          </button>
        </div>
      </div>

      {showCreate && (
        <div className="card mb-2" style={{ padding: 12, background: 'var(--bg2)', borderRadius: 'var(--radius)', marginBottom: 12 }}>
          <h4 style={{ marginBottom: 8 }}>创建子代理</h4>
          <div className="form-row" style={{ marginBottom: 6 }}>
            <label style={{ minWidth: 60, display: 'inline-block' }}>名称</label>
            <input className="input-sm" value={newAgent.name} onChange={e => setNewAgent({...newAgent, name: e.target.value})} placeholder="子代理名称" />
          </div>
          <div className="form-row" style={{ marginBottom: 6 }}>
            <label style={{ minWidth: 60, display: 'inline-block', verticalAlign: 'top' }}>任务</label>
            <textarea className="input-textarea" value={newAgent.task} onChange={e => setNewAgent({...newAgent, task: e.target.value})}
              placeholder="描述子代理要完成的任务" rows={4} style={{ flex: 1 }} />
          </div>
          <div className="form-row" style={{ marginBottom: 6 }}>
            <label style={{ minWidth: 60, display: 'inline-block' }}>模型</label>
            <input className="input-sm" value={newAgent.model} onChange={e => setNewAgent({...newAgent, model: e.target.value})} placeholder="留空使用默认模型" />
          </div>
          <div className="form-row" style={{ marginBottom: 6 }}>
            <label style={{ minWidth: 60, display: 'inline-block' }}>模式</label>
            <select className="input-sm" value={newAgent.mode} onChange={e => setNewAgent({...newAgent, mode: e.target.value})}>
              <option value="run">run（一次性）</option>
              <option value="chat">chat（对话）</option>
            </select>
          </div>
          <button className="btn btn-primary mt-1" onClick={createAgent}>创建</button>
        </div>
      )}

      {loading ? (
        <div className="loading">加载中...</div>
      ) : agents.length === 0 ? (
        <div className="empty-state">暂无子代理，点击上方按钮创建</div>
      ) : (
        <div className="agent-list">
          {agents.map((agent: any) => (
            <div key={agent.id} className="card" style={{ marginBottom: 8, padding: 12 }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                <div>
                  <h4 style={{ margin: 0 }}>{agent.name}</h4>
                  <div className="text-muted" style={{ fontSize: 12, marginTop: 2 }}>{agent.task?.substring(0, 100)}</div>
                </div>
                <div style={{ display: 'flex', gap: 4 }}>
                  <button className="btn btn-sm" onClick={() => viewAgentLog(agent.id)}>详情</button>
                  <button className="btn btn-sm btn-danger" onClick={() => deleteAgent(agent.id)}>删除</button>
                </div>
              </div>
              <div style={{ marginTop: 6, display: 'flex', gap: 12, fontSize: 12 }}>
                <span>状态: <span className={`status-dot ${agent.status === 'completed' ? 'online' : agent.status === 'running' ? 'busy' : 'offline'}`} /> {agent.status || 'pending'}</span>
                {agent.model && <span>模型: {agent.model}</span>}
                {agent.mode && <span>模式: {agent.mode}</span>}
              </div>
            </div>
          ))}
        </div>
      )}

      {agentLog && (
        <div className="card mt-2" style={{ padding: 12, marginTop: 12 }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8 }}>
            <h4 style={{ margin: 0 }}>子代理详情</h4>
            <button className="btn btn-xs" onClick={() => { setSelectedAgent(null); setAgentLog(null) }}>关闭</button>
          </div>
          <pre className="log-viewer" style={{ maxHeight: 400, overflow: 'auto', fontSize: 12, background: 'var(--bg2)', padding: 8, borderRadius: 'var(--radius)' }}>
            {JSON.stringify(agentLog, null, 2)}
          </pre>
        </div>
      )}
    </div>
  )
}
