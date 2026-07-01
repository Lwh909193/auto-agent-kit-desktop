import { useState, useEffect, useRef } from 'react'
import { Conversation, Message, MemoryStats, KnowledgeStats, DashboardData, Skill, Task } from '../types'
import { API } from '../api'
export function ToolsPanel() {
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

