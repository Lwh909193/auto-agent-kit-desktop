import { useState, useEffect, useRef } from 'react'
import { Conversation, Message, MemoryStats, KnowledgeStats, DashboardData, Skill, Task } from '../types'
import { API } from '../api'
export function SubAgentPanel() {
  const [agents, setAgents] = useState<any[]>([])
  const [loading, setLoading] = useState(false)
  const [stats, setStats] = useState<any>(null)
  const [showSpawn, setShowSpawn] = useState(false)
  const [spawnForm, setSpawnForm] = useState({ name: '', goal: '', mode: 'reasoning' })
  const [expandedId, setExpandedId] = useState<string | null>(null)

  const loadAgents = async () => {
    setLoading(true)
    try {
      const res = await API.get('/api/subagents/agents?limit=50')
      if (res?.agents) setAgents(res.agents)
      const s = await API.get('/api/subagents/stats')
      setStats(s)
    } catch (e) { console.error(e) }
    setLoading(false)
  }

  useEffect(() => { loadAgents(); const iv = setInterval(loadAgents, 5000); return () => clearInterval(iv) }, [])

  const handleSpawn = async () => {
    if (!spawnForm.name || !spawnForm.goal) return
    try {
      await API.post('/api/subagents/spawn', spawnForm)
      setSpawnForm({ name: '', goal: '', mode: 'reasoning' })
      setShowSpawn(false)
      loadAgents()
    } catch (e) { console.error(e) }
  }

  const handleCancel = async (id: string) => {
    try { await API.post(`/api/subagents/agents/${id}/cancel`); loadAgents() }
    catch (e) { console.error(e) }
  }

  const statusIcon = (s: string) => {
    switch (s) {
      case 'running': return '🔄'
      case 'completed': return '✅'
      case 'failed': return '❌'
      case 'cancelled': return '⏹️'
      default: return '⏳'
    }
  }

  return (
    <div className="panel">
      <div className="panel-header">
        <h2>🤖 并行子代理</h2>
        <div className="panel-actions">
          {stats && <span className="badge">运行中 {stats.running || 0} / 最大 {stats.max_concurrent || 5}</span>}
          <button className="btn btn-sm" onClick={loadAgents} disabled={loading}>🔄 刷新</button>
          <button className="btn btn-sm btn-primary" onClick={() => setShowSpawn(!showSpawn)}>➕ 新建</button>
        </div>
      </div>

      {showSpawn && (
        <div className="spawn-form" style={{ padding: '12px', background: 'var(--bg2)', borderRadius: 'var(--radius)', marginBottom: '12px' }}>
          <div className="desktop-row">
            <label>名称</label>
            <input className="input-lg" value={spawnForm.name} onChange={e => setSpawnForm({...spawnForm, name: e.target.value})} placeholder="子代理名称" />
          </div>
          <div className="desktop-row">
            <label>目标</label>
            <input className="input-lg" value={spawnForm.goal} onChange={e => setSpawnForm({...spawnForm, goal: e.target.value})} placeholder="要完成的任务" />
          </div>
          <div className="desktop-row">
            <label>模式</label>
            <select className="input-sm" value={spawnForm.mode} onChange={e => setSpawnForm({...spawnForm, mode: e.target.value})}>
              <option value="reasoning">推理</option>
              <option value="search">搜索</option>
              <option value="code">代码</option>
              <option value="browse">浏览</option>
            </select>
            <button className="btn btn-sm btn-primary" onClick={handleSpawn}>🚀 启动</button>
            <button className="btn btn-sm" onClick={() => setShowSpawn(false)}>取消</button>
          </div>
        </div>
      )}

      <div className="window-list">
        {agents.length === 0 && !loading && <div className="desktop-hint">暂无子代理，点击「新建」创建一个</div>}
        {agents.map(a => (
          <div key={a.id} className="window-card" onClick={() => setExpandedId(expandedId === a.id ? null : a.id)}>
            <div className="window-title">
              {statusIcon(a.status)} {a.name}
              <span style={{ float: 'right', fontSize: '12px', color: 'var(--fg2)' }}>
                {a.duration_ms ? `${(a.duration_ms / 1000).toFixed(1)}s` : ''}
              </span>
            </div>
            <div className="window-meta">
              <span>模式: {a.mode}</span>
              <span>状态: {a.status}</span>
              <span>ID: {a.id}</span>
            </div>
            <div className="window-meta" style={{ marginTop: '4px' }}>{a.goal}</div>
            {a.status === 'running' && (
              <button className="window-action" onClick={e => { e.stopPropagation(); handleCancel(a.id) }}>取消</button>
            )}
            {expandedId === a.id && a.result && (
              <div className="ocr-result" style={{ marginTop: '8px', maxHeight: '200px' }}>
                {typeof a.result === 'string' ? a.result : JSON.stringify(a.result, null, 2)}
              </div>
            )}
            {expandedId === a.id && a.error && (
              <div className="ocr-result" style={{ marginTop: '8px', color: 'var(--danger)' }}>
                ❌ {a.error}
              </div>
            )}
          </div>
        ))}
      </div>

      {stats && (
        <div className="desktop-hint" style={{ marginTop: '12px' }}>
          总计 {stats.total} 个 | 运行中 {stats.running} | 平均耗时 {(stats.avg_duration_ms / 1000).toFixed(1)}s
        </div>
      )}
    </div>
  )
}

