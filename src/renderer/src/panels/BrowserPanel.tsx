import { useState, useEffect, useRef } from 'react'
import { Conversation, Message, MemoryStats, KnowledgeStats, DashboardData, Skill, Task } from '../types'
import { API } from '../api'
export function BrowserPanel() {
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
    if (e.key === 'Enter') {
      navigate((e.target as HTMLInputElement).value)
    }
  }

  // 用 useEffect 绑定 webview 事件（避免 TS JSX 类型问题）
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
          <input
            className="browser-url-input"
            value={url}
            onChange={e => setUrl(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="输入网址..."
          />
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

