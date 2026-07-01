import { useState, useEffect, useRef } from 'react'
import { Conversation, Message, MemoryStats, KnowledgeStats, DashboardData, Skill, Task } from '../types'
import { API } from '../api'
export function DashboardPanel() {
  const [data, setData] = useState<any>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    API.getDashboardFull().then(d => {
      setData(d)
      setLoading(false)
    }).catch(() => setLoading(false))
  }, [])

  if (loading) return <div className="panel"><div className="empty">加载中...</div></div>
  if (!data) return <div className="panel"><div className="empty">无法加载仪表板数据</div></div>

  const mem = data.memory || {}
  const kn = data.knowledge || {}
  const evo = data.evolution || {}
  const sys = data.system || {}
  const dash = data.dashboard || {}
  const recent = data.recent_activity || []

  const successPct = ((dash.success_rate || 0) * 100).toFixed(0)
  const successClass = Number(successPct) >= 90 ? 'ov-stat--ok' : Number(successPct) >= 70 ? 'ov-stat--warn' : 'ov-stat--danger'

  return (
    <div className="panel ov-panel">
      {/* === Top Stat Pills (ClawPanel style) === */}
      <div className="ov-topbar">
        <div className="ov-stat-pill"><span className="ov-stat-icon">📋</span><span className="ov-stat-label">今日任务</span><strong className="ov-stat-value">{dash.tasks_today || 0}</strong></div>
        <div className="ov-stat-pill"><span className="ov-stat-icon">💬</span><span className="ov-stat-label">今日消息</span><strong className="ov-stat-value">{dash.messages_today || 0}</strong></div>
        <div className="ov-stat-pill"><span className="ov-stat-icon">🧠</span><span className="ov-stat-label">今日记忆</span><strong className="ov-stat-value">{dash.memories_today || 0}</strong></div>
        <div className={`ov-stat-pill ${successClass}`}><span className="ov-stat-icon">✅</span><span className="ov-stat-label">成功率</span><strong className="ov-stat-value">{successPct}%</strong></div>
        <div className="ov-stat-pill"><span className="ov-stat-icon">🔧</span><span className="ov-stat-label">技能使用</span><strong className="ov-stat-value">{dash.skill_usage || 0}</strong></div>
      </div>

      <div className="ov-grid">
        {/* === Memory Card === */}
        <div className="ov-card">
          <div className="ov-card-title">🧠 记忆系统</div>
          <div className="ov-card-sub">{mem.total || 0} 条记忆 · {mem.evolution_events || 0} 次进化</div>
          <div className="ov-card-body">
            <div className="ov-mem-bars">
              <div className="ov-mem-bar">
                <span className="ov-mem-label">情景</span>
                <div className="ov-mem-track">
                  <div className="ov-mem-fill ov-mem-fill-epi" style={{width: Math.min(100, (mem.episodic || 0) / Math.max(1, mem.total || 1) * 100) + '%'}}></div>
                </div>
                <span className="ov-mem-val">{mem.episodic || 0}</span>
              </div>
              <div className="ov-mem-bar">
                <span className="ov-mem-label">语义</span>
                <div className="ov-mem-track">
                  <div className="ov-mem-fill ov-mem-fill-sem" style={{width: Math.min(100, (mem.semantic || 0) / Math.max(1, mem.total || 1) * 100) + '%'}}></div>
                </div>
                <span className="ov-mem-val">{mem.semantic || 0}</span>
              </div>
              <div className="ov-mem-bar">
                <span className="ov-mem-label">程序</span>
                <div className="ov-mem-track">
                  <div className="ov-mem-fill ov-mem-fill-pro" style={{width: Math.min(100, (mem.procedural || 0) / Math.max(1, mem.total || 1) * 100) + '%'}}></div>
                </div>
                <span className="ov-mem-val">{mem.procedural || 0}</span>
              </div>
            </div>
            <div className="ov-mem-meta">
              <span>链接: <strong>{mem.cross_links || 0}</strong></span>
              {mem.unresolved_conflicts > 0 && <span className="ov-danger">冲突: {mem.unresolved_conflicts}</span>}
            </div>
          </div>
        </div>

        {/* === Knowledge Card === */}
        <div className="ov-card">
          <div className="ov-card-title">📚 知识库</div>
          <div className="ov-card-sub">{kn.fts_available ? '全文搜索可用' : '基础搜索'}</div>
          <div className="ov-card-body">
            <div className="ov-big-nums">
              <div className="ov-big-num"><span className="ov-big-val">{kn.docs || 0}</span><span className="ov-big-label">文档</span></div>
              <div className="ov-big-num"><span className="ov-big-val">{kn.chunks || 0}</span><span className="ov-big-label">分块</span></div>
              <div className="ov-big-num"><span className="ov-big-val">{kn.tags || 0}</span><span className="ov-big-label">标签</span></div>
            </div>
            {kn.docs_by_type && Object.keys(kn.docs_by_type).length > 0 && (
              <div className="ov-type-chart">
                <div className="ov-type-title">文档类型</div>
                <div className="ov-type-bars">
                  {Object.entries(kn.docs_by_type).slice(0, 6).map(([type, cnt]: [string, any]) => {
                    const maxCnt = Math.max(...Object.values(kn.docs_by_type) as number[], 1)
                    return (
                      <div key={type} className="ov-type-bar">
                        <span className="ov-type-ext">{type}</span>
                        <div className="ov-type-track">
                          <div className="ov-type-fill" style={{width: (cnt as number) / maxCnt * 100 + '%'}}></div>
                        </div>
                        <span className="ov-type-cnt">{cnt}</span>
                      </div>
                    )
                  })}
                </div>
              </div>
            )}
          </div>
        </div>

        {/* === Evolution Card === */}
        <div className="ov-card">
          <div className="ov-card-title">🌱 进化系统</div>
          <div className="ov-card-sub">{evo.pending_suggestions > 0 ? `${evo.pending_suggestions} 个待处理` : '一切正常'}</div>
          <div className="ov-card-body">
            <div className="ov-big-nums">
              <div className="ov-big-num"><span className="ov-big-val">{evo.patterns || 0}</span><span className="ov-big-label">模式</span></div>
              <div className="ov-big-num"><span className="ov-big-val">{evo.errors || 0}</span><span className="ov-big-label">错误</span></div>
              <div className="ov-big-num"><span className="ov-big-val">{evo.suggestions || 0}</span><span className="ov-big-label">建议</span></div>
              <div className="ov-big-num"><span className="ov-big-val">{evo.metrics || 0}</span><span className="ov-big-label">指标</span></div>
            </div>
          </div>
        </div>

        {/* === System Card === */}
        <div className="ov-card">
          <div className="ov-card-title">🖥️ 系统资源</div>
          <div className="ov-card-sub">{sys.uptime_days !== undefined ? `运行 ${sys.uptime_days}d ${sys.uptime_hours}h` : '本地系统'}</div>
          <div className="ov-card-body">
            <div className="ov-sys-gauges">
              <div className="ov-gauge">
                <span className="ov-gauge-label">CPU</span>
                <div className="ov-gauge-track">
                  <div className="ov-gauge-fill" style={{
                    width: (sys.cpu_percent || 0) + '%',
                    background: (sys.cpu_percent || 0) > 80 ? 'var(--danger)' : (sys.cpu_percent || 0) > 50 ? '#f0a030' : 'var(--accent)'
                  }}></div>
                </div>
                <span className="ov-gauge-val">{(sys.cpu_percent || 0).toFixed(0)}%</span>
              </div>
              <div className="ov-gauge">
                <span className="ov-gauge-label">内存</span>
                <div className="ov-gauge-track">
                  <div className="ov-gauge-fill" style={{
                    width: (sys.memory_percent || 0) + '%',
                    background: (sys.memory_percent || 0) > 80 ? 'var(--danger)' : (sys.memory_percent || 0) > 50 ? '#f0a030' : '#4fc3f7'
                  }}></div>
                </div>
                <span className="ov-gauge-val">{(sys.memory_percent || 0).toFixed(0)}%</span>
              </div>
              <div className="ov-gauge">
                <span className="ov-gauge-label">磁盘</span>
                <div className="ov-gauge-track">
                  <div className="ov-gauge-fill" style={{
                    width: (sys.disk_percent || 0) + '%',
                    background: (sys.disk_percent || 0) > 80 ? 'var(--danger)' : (sys.disk_percent || 0) > 50 ? '#f0a030' : '#81c784'
                  }}></div>
                </div>
                <span className="ov-gauge-val">{(sys.disk_percent || 0).toFixed(0)}%</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* === Recent Activity === */}
      {recent.length > 0 && (
        <div className="ov-card ov-card-full">
          <div className="ov-card-title">📜 最近活动</div>
          <div className="ov-card-sub">最近 {recent.length} 条记录</div>
          <div className="ov-card-body">
            <div className="ov-activity-list">
              {recent.slice(0, 15).map((ev: any, i: number) => (
                <div key={i} className="ov-activity-item">
                  <span className="ov-activity-type">{ev.type}</span>
                  <span className="ov-activity-desc">{ev.description || ''}</span>
                  <span className="ov-activity-time">{ev.time || ''}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

