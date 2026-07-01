import { useState, useEffect, useRef } from 'react'
import { API } from '../api'

// ========== 搜索子面板 ==========
function SearchSubPanel() {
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
    <div className="panel-section">
      <div className="panel-header">
        <h3>🔍 搜索</h3>
        <div className="panel-actions">
          <span className="status-dot online" title="SearXNG 本地搜索" />
          <span style={{ fontSize: 12, color: '#888' }}>本地 SearXNG</span>
        </div>
      </div>

      <div className="search-bar">
        <div className="search-row">
          <input type="text" className="search-input" value={query}
            onChange={e => setQuery(e.target.value)} onKeyDown={handleKeyDown}
            placeholder="输入搜索关键词..." disabled={loading} />
          <button className="btn" onClick={doSearch} disabled={loading || !query.trim()}>
            {loading ? '搜索中...' : '搜索'}
          </button>
        </div>
        <div className="search-options">
          <label>引擎:</label>
          <input type="text" className="input-sm" value={engines}
            onChange={e => setEngines(e.target.value)} placeholder="sogou,360search,baidu"
            style={{ width: 200 }} />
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
          {activeEngines.length > 0 && <span> | 引擎: {activeEngines.join(', ')}</span>}
        </div>
      )}

      <div className="search-results">
        {results.map((r, i) => (
          <div key={i} className="search-result-card">
            <div className="search-result-title">
              <a href={r.url} target="_blank" rel="noopener noreferrer">{r.title || '(无标题)'}</a>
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

// ========== 网页浏览子面板 ==========
function BrowserSubPanel() {
  const [url, setUrl] = useState('https://www.google.com')
  const [history, setHistory] = useState<string[]>(['https://www.google.com'])
  const [historyIdx, setHistoryIdx] = useState(0)
  const [loading, setLoading] = useState(false)
  const [pageTitle, setPageTitle] = useState('')
  const webviewRef = useRef<any>(null)

  const navigate = (targetUrl: string) => {
    let finalUrl = targetUrl
    if (!finalUrl.startsWith('http://') && !finalUrl.startsWith('https://')) {
      finalUrl = 'https://' + finalUrl
    }
    setUrl(finalUrl)
    setLoading(true)
    const newHistory = history.slice(0, historyIdx + 1)
    newHistory.push(finalUrl)
    setHistory(newHistory)
    setHistoryIdx(newHistory.length - 1)
  }

  const goBack = () => {
    if (historyIdx > 0) {
      const newIdx = historyIdx - 1
      setHistoryIdx(newIdx)
      setUrl(history[newIdx])
    }
  }

  const goForward = () => {
    if (historyIdx < history.length - 1) {
      const newIdx = historyIdx + 1
      setHistoryIdx(newIdx)
      setUrl(history[newIdx])
    }
  }

  const refresh = () => {
    setUrl(prev => prev + '')
    setLoading(true)
  }

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter') navigate((e.target as HTMLInputElement).value)
  }

  useEffect(() => {
    const wv = webviewRef.current
    if (!wv) return
    const onNavigate = (e: any) => { setUrl(e.url); setPageTitle(e.url); setLoading(false) }
    const onNavigateInPage = (e: any) => { setUrl(e.url) }
    const onTitleUpdate = (e: any) => { setPageTitle(e.title) }
    const onStopLoading = () => { setLoading(false) }
    wv.addEventListener('did-navigate', onNavigate)
    wv.addEventListener('did-navigate-in-page', onNavigateInPage)
    wv.addEventListener('page-title-updated', onTitleUpdate)
    wv.addEventListener('did-stop-loading', onStopLoading)
    return () => {
      wv.removeEventListener('did-navigate', onNavigate)
      wv.removeEventListener('did-navigate-in-page', onNavigateInPage)
      wv.removeEventListener('page-title-updated', onTitleUpdate)
      wv.removeEventListener('did-stop-loading', onStopLoading)
    }
  }, [])

  return (
    <div className="browser-panel">
      <div className="browser-toolbar">
        <button className="browser-btn" onClick={goBack} disabled={historyIdx <= 0} title="后退">◀</button>
        <button className="browser-btn" onClick={goForward} disabled={historyIdx >= history.length - 1} title="前进">▶</button>
        <button className="browser-btn" onClick={refresh} title="刷新">🔄</button>
        <div className="browser-url-bar">
          <input className="browser-url-input" value={url}
            onChange={e => setUrl(e.target.value)} onKeyDown={handleKeyDown}
            placeholder="输入网址..." />
          {loading && <span className="browser-loading">加载中...</span>}
        </div>
        {pageTitle && <span className="browser-title">{pageTitle}</span>}
      </div>
      <div className="browser-content">
        <webview ref={webviewRef} src={url} className="browser-webview" allowpopups />
      </div>
    </div>
  )
}

// ========== 主面板 ==========
export function SearchBrowserPanel() {
  const [subTab, setSubTab] = useState<'search' | 'browser'>('search')

  return (
    <div className="panel">
      <div className="tab-bar-sm" style={{marginBottom:12}}>
        <button className={`tab-sm ${subTab === 'search' ? 'active' : ''}`}
          onClick={() => setSubTab('search')}>🔍 搜索</button>
        <button className={`tab-sm ${subTab === 'browser' ? 'active' : ''}`}
          onClick={() => setSubTab('browser')}>🌐 网页</button>
      </div>
      {subTab === 'search' ? <SearchSubPanel /> : <BrowserSubPanel />}
    </div>
  )
}
