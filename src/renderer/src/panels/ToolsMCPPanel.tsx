import { useState, useEffect } from 'react'
import { API } from '../api'

export function ToolsMCPPanel() {
  const [tab, setTab] = useState<'tools' | 'mcp'>('tools')

  return (
    <div className="panel">
      <div className="system-toolbar">
        <button className={`tab-btn ${tab === 'tools' ? 'active' : ''}`} onClick={() => setTab('tools')}>🔧 系统工具</button>
        <button className={`tab-btn ${tab === 'mcp' ? 'active' : ''}`} onClick={() => setTab('mcp')}>🔌 MCP 工具</button>
      </div>
      {tab === 'tools' && <ToolsSubPanel />}
      {tab === 'mcp' && <MCPSubPanel />}
    </div>
  )
}

// ========== 系统工具子面板 ==========
function ToolsSubPanel() {
  const [tools, setTools] = useState<any[]>([])
  const [selectedTool, setSelectedTool] = useState<string>('')
  const [args, setArgs] = useState<string>('')
  const [result, setResult] = useState<any>(null)
  const [loading, setLoading] = useState(false)
  const [activeToolTab, setActiveToolTab] = useState<'list' | 'run'>('list')

  useEffect(() => {
    API.getTools().then(r => setTools(r.tools || []))
  }, [])

  const runTool = async () => {
    if (!selectedTool) return
    setLoading(true)
    setResult(null)
    try {
      let parsedArgs = {}
      if (args.trim()) {
        try { parsedArgs = JSON.parse(args.trim()) }
        catch { parsedArgs = { input: args.trim() } }
      }
      const r = await API.executeTool(selectedTool, parsedArgs)
      setResult(r)
    } catch (e: any) {
      setResult({ ok: false, error: String(e) })
    }
    setLoading(false)
  }

  const tool = tools.find(t => t.name === selectedTool)

  return (
    <div className="tools-panel">
      <div className="system-toolbar">
        <button className={`tab-btn ${activeToolTab === 'list' ? 'active' : ''}`}
          onClick={() => setActiveToolTab('list')}>工具列表 ({tools.length})</button>
        <button className={`tab-btn ${activeToolTab === 'run' ? 'active' : ''}`}
          onClick={() => setActiveToolTab('run')}>执行工具</button>
      </div>

      {activeToolTab === 'list' && (
        <div className="tool-list">
          <h3>可用工具</h3>
          <div className="tool-grid">
            {tools.map((t: any) => (
              <div key={t.name} className="tool-card" onClick={() => {
                setSelectedTool(t.name)
                setActiveToolTab('run')
              }}>
                <div className="tool-card-name">{t.name}</div>
                <div className="tool-card-desc">{t.description}</div>
                {t.parameters?.properties && (
                  <div className="tool-card-params">
                    参数: {Object.keys(t.parameters.properties).join(', ')}
                  </div>
                )}
              </div>
            ))}
            {tools.length === 0 && <div className="empty-state">加载中...</div>}
          </div>
        </div>
      )}

      {activeToolTab === 'run' && (
        <div className="tool-run">
          <h3>执行工具</h3>
          <div className="tool-select-row">
            <select value={selectedTool} onChange={e => setSelectedTool(e.target.value)}
              className="select-lg">
              <option value="">选择工具...</option>
              {tools.map((t: any) => (
                <option key={t.name} value={t.name}>{t.name}</option>
              ))}
            </select>
          </div>

          {tool && (
            <div className="tool-detail">
              <div className="tool-detail-desc">{tool.description}</div>
              {tool.parameters?.properties && Object.keys(tool.parameters.properties).length > 0 && (
                <div className="tool-params-info">
                  <h4>参数 (JSON 格式)</h4>
                  <div className="tool-params-list">
                    {Object.entries(tool.parameters.properties).map(([key, val]: any) => (
                      <div key={key} className="tool-param-item">
                        <span className="param-name">{key}</span>
                        <span className="param-type">{val.type}</span>
                        {tool.parameters.required?.includes(key) && <span className="param-required">必填</span>}
                        <div className="param-desc">{val.description}</div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
              <div className="tool-args-row">
                <textarea value={args} onChange={e => setArgs(e.target.value)}
                  placeholder='输入参数 JSON，例如 {"query": "test"}'
                  className="input-textarea" rows={4} />
              </div>
              <button className="btn" onClick={runTool} disabled={loading || !selectedTool}>
                {loading ? '执行中...' : '执行'}
              </button>
            </div>
          )}

          {result && (
            <div className="tool-result">
              <h4>执行结果</h4>
              <div className="tool-result-status">
                {result.ok ? '✅ 成功' : '❌ 失败'}
                {result.error && <span className="error-text">: {result.error}</span>}
              </div>
              <pre className="tool-result-json">{JSON.stringify(result.result || result, null, 2)}</pre>
            </div>
          )}
        </div>
      )}
    </div>
  )
}

// ========== MCP 子面板 ==========
function MCPSubPanel() {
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
    <div>
      <div className="panel-header" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 12 }}>
        <h3>MCP 服务器管理</h3>
        <div style={{ display: 'flex', gap: 6 }}>
          <button className="btn btn-sm" onClick={connectAll}>全部连接</button>
          <button className="btn btn-sm" onClick={loadData}>刷新</button>
          <button className="btn btn-primary btn-sm" onClick={() => setShowAdd(!showAdd)}>
            {showAdd ? '取消' : '+ 添加'}
          </button>
        </div>
      </div>

      {showAdd && (
        <div className="card mb-2" style={{ padding: 12, background: 'var(--bg2)', borderRadius: 'var(--radius)', marginBottom: 12 }}>
          <h4 style={{ marginBottom: 8 }}>添加 MCP 服务器</h4>
          <div className="form-row" style={{ marginBottom: 6 }}>
            <label style={{ minWidth: 60, display: 'inline-block' }}>名称</label>
            <input className="input-sm" value={newServer.name} onChange={e => setNewServer({...newServer, name: e.target.value})} placeholder="例如: filesystem" />
          </div>
          <div className="form-row" style={{ marginBottom: 6 }}>
            <label style={{ minWidth: 60, display: 'inline-block' }}>传输方式</label>
            <select className="input-sm" value={newServer.transport} onChange={e => setNewServer({...newServer, transport: e.target.value})}>
              <option value="stdio">stdio</option>
              <option value="sse">SSE</option>
            </select>
          </div>
          {newServer.transport === 'stdio' ? (
            <>
              <div className="form-row" style={{ marginBottom: 6 }}>
                <label style={{ minWidth: 60, display: 'inline-block' }}>命令</label>
                <input className="input-sm" value={newServer.command} onChange={e => setNewServer({...newServer, command: e.target.value})} placeholder="例如: npx" />
              </div>
              <div className="form-row" style={{ marginBottom: 6 }}>
                <label style={{ minWidth: 60, display: 'inline-block' }}>参数</label>
                <input className="input-sm" value={newServer.args} onChange={e => setNewServer({...newServer, args: e.target.value})} placeholder="用空格分隔" />
              </div>
              <div className="form-row" style={{ marginBottom: 6 }}>
                <label style={{ minWidth: 60, display: 'inline-block' }}>环境变量</label>
                <input className="input-sm" value={newServer.env} onChange={e => setNewServer({...newServer, env: e.target.value})} placeholder='{"API_KEY": "xxx"}' />
              </div>
            </>
          ) : (
            <div className="form-row" style={{ marginBottom: 6 }}>
              <label style={{ minWidth: 60, display: 'inline-block' }}>SSE URL</label>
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
          <div className="card mb-2" style={{ marginBottom: 12 }}>
            <h4 style={{ marginBottom: 8 }}>连接状态</h4>
            {status.length === 0 ? (
              <div className="empty">暂无 MCP 服务器配置</div>
            ) : (
              <div style={{ overflowX: 'auto' }}>
                <table className="table" style={{ width: '100%', borderCollapse: 'collapse' }}>
                  <thead>
                    <tr style={{ borderBottom: '1px solid var(--border)' }}>
                      <th style={{ textAlign: 'left', padding: '4px 8px' }}>名称</th>
                      <th style={{ textAlign: 'left', padding: '4px 8px' }}>传输</th>
                      <th style={{ textAlign: 'left', padding: '4px 8px' }}>状态</th>
                      <th style={{ textAlign: 'left', padding: '4px 8px' }}>工具数</th>
                      <th style={{ textAlign: 'left', padding: '4px 8px' }}>操作</th>
                    </tr>
                  </thead>
                  <tbody>
                    {status.map((s: any) => (
                      <tr key={s.name} style={{ borderBottom: '1px solid var(--border)' }}>
                        <td style={{ padding: '4px 8px' }}>{s.name}</td>
                        <td style={{ padding: '4px 8px' }}>{s.transport}</td>
                        <td style={{ padding: '4px 8px' }}>
                          <span className={`status-dot ${s.connected ? 'online' : 'offline'}`} />
                          {s.connected ? '已连接' : '未连接'}
                        </td>
                        <td style={{ padding: '4px 8px' }}>{s.tool_count}</td>
                        <td style={{ padding: '4px 8px' }}>
                          {!s.connected && (
                            <button className="btn btn-xs" onClick={() => connectServer(s.name)}>连接</button>
                          )}
                          <button className="btn btn-xs btn-danger" onClick={() => deleteServer(s.name)} style={{ marginLeft: 4 }}>删除</button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>

          <div className="card">
            <h4 style={{ marginBottom: 8 }}>可用 MCP 工具 ({tools.length})</h4>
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
