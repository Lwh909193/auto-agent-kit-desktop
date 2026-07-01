import { useState } from 'react'
import { API } from '../api'

export function SearchPanel() {
  const [query, setQuery] = useState('')
  const [results, setResults] = useState<any[]>([])
  const [loading, setLoading] = useState(false)
  const [engines, setEngines] = useState('sogou,360search')
  const [total, setTotal] = useState(0)
  const [activeEngines, setActiveEngines] = useState<string[]>([])
  const [error, setError] = useState('')

  const doSearch = async () => {
    if (!query.trim()) return
    setLoading(true)
    setError('')
    try {
      const params = new URLSearchParams({ q: query, limit: '10' })
      if (engines) params.set('engines', engines)
      const data = await API.get('/api/search/query?' + params.toString())
      setResults(data.results || [])
      setTotal(data.total || 0)
      setActiveEngines(data.engines || [])
    } catch (e: any) {
      setError(String(e))
      setResults([])
    } finally {
      setLoading(false)
    }
  }

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter') doSearch()
  }

  return (
    <div className="panel">
      <div className="panel-header">
        <h2>🔍 搜索</h2>
        <div className="panel-actions">
          <span className="status-dot online" title="SearXNG 本地搜索" />
          <span style={{ fontSize: 12, color: '#888' }}>本地 SearXNG</span>
        </div>
      </div>

      <div className="search-bar">
        <div className="search-row">
          <input
            type="text"
            className="search-input"
            value={query}
            onChange={e => setQuery(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="输入搜索关键词..."
            disabled={loading}
          />
          <button className="btn" onClick={doSearch} disabled={loading || !query.trim()}>
            {loading ? '搜索中...' : '搜索'}
          </button>
        </div>
        <div className="search-options">
          <label>引擎:</label>
          <input
            type="text"
            className="input-sm"
            value={engines}
            onChange={e => setEngines(e.target.value)}
            placeholder="sogou,360search,baidu"
            style={{ width: 200 }}
          />
          <span className="search-hint">逗号分隔，留空用默认</span>
        </div>
      </div>

      {error && (
        <div className="card" style={{ borderLeft: '3px solid #e74c3c' }}>
          <p style={{ color: '#e74c3c' }}>❌ {error}</p>
        </div>
      )}

      {total > 0 && (
        <div className="search-meta">
          找到 {total} 条结果
          {activeEngines.length > 0 && (
            <span> | 引擎: {activeEngines.join(', ')}</span>
          )}
        </div>
      )}

      <div className="search-results">
        {results.map((r, i) => (
          <div key={i} className="search-result-card">
            <div className="search-result-title">
              <a href={r.url} target="_blank" rel="noopener noreferrer">
                {r.title || '(无标题)'}
              </a>
            </div>
            <div className="search-result-url">{r.url}</div>
            <div className="search-result-content">{r.content || '(无摘要)'}</div>
            <div className="search-result-engine">
              <span className="engine-badge">{r.engine}</span>
            </div>
          </div>
        ))}
      </div>

      {!loading && !error && total === 0 && query && (
        <div className="card" style={{ textAlign: 'center', padding: 40 }}>
          <p style={{ color: '#888' }}>没有找到结果，试试其他关键词或引擎</p>
        </div>
      )}
    </div>
  )
}
