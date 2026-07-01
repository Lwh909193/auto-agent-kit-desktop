import { useState, useEffect, useRef } from 'react'
import { Conversation, Message, MemoryStats, KnowledgeStats, DashboardData, Skill, Task } from '../types'
import { API } from '../api'
export function MCPPanel() {
  const [servers, setServers] = useState<any[]>([])
  const [status, setStatus] = useState<any[]>([])
  const [tools, setTools] = useState<any[]>([])
  const [loading, setLoading] = useState(false)
  const [showAdd, setShowAdd] = useState(false)
  const [newServer, setNewServer] = useState({ name: '', transport: 'stdio', command: '', args: '', url: '', env: '' })

  const loadData = async () => {
    setLoading(true)
    try {
      const [s, st, t] = await Promise.all([
        API.get('/api/mcp/servers'),
        API.get('/api/mcp/status'),
        API.get('/api/mcp/tools'),
      ])
      setServers(s || [])
      setStatus(st?.servers || [])
      setTools(t?.tools || [])
    } catch (e) {
      console.error('加载 MCP 数据失败:', e)
    }
    setLoading(false)
  }

  useEffect(() => { loadData() }, [])

  const addServer = async () => {
    try {
      const args = newServer.args ? newServer.args.split(' ').filter(Boolean) : []
      let env: any = {}
      if (newServer.env) {
        try { env = JSON.parse(newServer.env) } catch { env = {} }
      }
      await API.post('/api/mcp/servers', {
        name: newServer.name,
        transport: newServer.transport,
        command: newServer.command,
        args,
        url: newServer.url,
        env,
      })
      setShowAdd(false)
      setNewServer({ name: '', transport: 'stdio', command: '', args: '', url: '', env: '' })
      loadData()
    } catch (e) {
      console.error('添加 MCP 服务器失败:', e)
    }
  }

  const deleteServer = async (name: string) => {
    if (!confirm(`确定删除 MCP 服务器 "${name}"？`)) return
    try {
      await API.del(`/api/mcp/servers/${encodeURIComponent(name)}`)
      loadData()
    } catch (e) {
      console.error('删除失败:', e)
    }
  }

  const connectServer = async (name: string) => {
    try {
      await API.post(`/api/mcp/servers/${encodeURIComponent(name)}/connect`, {})
      loadData()
    } catch (e) {
      console.error('连接失败:', e)
    }
  }

  const connectAll = async () => {
    try {
      await API.post('/api/mcp/connect-all', {})
      loadData()
    } catch (e) {
      console.error('批量连接失败:', e)
    }
  }

  return (
    <div className="panel">
      <div className="panel-header">
        <h2>🔌 MCP 服务器管理</h2>
        <div className="panel-actions">
          <button className="btn btn-sm" onClick={connectAll}>全部连接</button>
          <button className="btn btn-sm" onClick={loadData}>刷新</button>
          <button className="btn btn-primary btn-sm" onClick={() => setShowAdd(!showAdd)}>
            {showAdd ? '取消' : '+ 添加'}
          </button>
        </div>
      </div>

      {showAdd && (
        <div className="card mb-2">
          <h4>添加 MCP 服务器</h4>
          <div className="form-row">
            <label>名称</label>
            <input className="input-sm" value={newServer.name} onChange={e => setNewServer({...newServer, name: e.target.value})} placeholder="例如: filesystem" />
          </div>
          <div className="form-row">
            <label>传输方式</label>
            <select className="input-sm" value={newServer.transport} onChange={e => setNewServer({...newServer, transport: e.target.value})}>
              <option value="stdio">stdio</option>
              <option value="sse">SSE</option>
            </select>
          </div>
          {newServer.transport === 'stdio' ? (
            <>
              <div className="form-row">
                <label>命令</label>
                <input className="input-sm" value={newServer.command} onChange={e => setNewServer({...newServer, command: e.target.value})} placeholder="例如: npx" />
              </div>
              <div className="form-row">
                <label>参数</label>
                <input className="input-sm" value={newServer.args} onChange={e => setNewServer({...newServer, args: e.target.value})} placeholder="用空格分隔，例如: -y @modelcontextprotocol/server-filesystem /path" />
              </div>
              <div className="form-row">
                <label>环境变量 (JSON)</label>
                <input className="input-sm" value={newServer.env} onChange={e => setNewServer({...newServer, env: e.target.value})} placeholder='{"API_KEY": "xxx"}' />
              </div>
            </>
          ) : (
            <div className="form-row">
              <label>SSE URL</label>
              <input className="input-sm" value={newServer.url} onChange={e => setNewServer({...newServer, url: e.target.value})} placeholder="http://localhost:3001/mcp" />
            </div>
          )}
          <button className="btn btn-primary mt-1" onClick={addServer}>保存</button>
        </div>
      )}

      {loading ? (
        <div className="loading">加载中...</div>
      ) : (
        <>
          {/* 连接状态 */}
          <div className="card mb-2">
            <h4>连接状态</h4>
            {status.length === 0 ? (
              <div className="empty">暂无 MCP 服务器配置</div>
            ) : (
              <table className="table">
                <thead>
                  <tr>
                    <th>名称</th>
                    <th>传输</th>
                    <th>状态</th>
                    <th>工具数</th>
                    <th>操作</th>
                  </tr>
                </thead>
                <tbody>
                  {status.map((s: any) => (
                    <tr key={s.name}>
                      <td>{s.name}</td>
                      <td>{s.transport}</td>
                      <td>
                        <span className={`status-dot ${s.connected ? 'online' : 'offline'}`} />
                        {s.connected ? '已连接' : '未连接'}
                      </td>
                      <td>{s.tool_count}</td>
                      <td>
                        {!s.connected && (
                          <button className="btn btn-xs" onClick={() => connectServer(s.name)}>连接</button>
                        )}
                        <button className="btn btn-xs btn-danger" onClick={() => deleteServer(s.name)}>删除</button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>

          {/* 可用工具 */}
          <div className="card">
            <h4>可用 MCP 工具 ({tools.length})</h4>
            {tools.length === 0 ? (
              <div className="empty">暂无可用工具，请先连接 MCP 服务器</div>
            ) : (
              <div className="tool-grid">
                {tools.map((t: any, i: number) => (
                  <div key={i} className="tool-card">
                    <div className="tool-card-header">
                      <span className="tool-badge">{t.mcp_server}</span>
                      <code>{t.name}</code>
                    </div>
                    <div className="tool-card-desc">{t.description || '无描述'}</div>
                    {t.inputSchema?.properties && (
                      <div className="tool-card-params">
                        <small>参数: {Object.keys(t.inputSchema.properties).join(', ')}</small>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        </>
      )}
    </div>
  )
}

