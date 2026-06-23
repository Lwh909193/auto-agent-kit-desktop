import { useState, useEffect, useRef } from 'react'
import './assets/index.css'

// ========== Types ==========
interface Conversation {
  id: number; title: string; model: string; created_at: string
}
interface Message {
  id: number; role: string; content: string; created_at: string
}
interface MemoryStats {
  episodic: number; semantic: number; procedural: number; links: number
}
interface KnowledgeStats {
  docs: number; chunks: number; tags?: number; fts_available: boolean
  by_type?: Record<string, number>
}
interface DashboardData {
  tasks_today: number; messages_today: number; memories_today: number
  success_rate: number; skill_usage: number; recent_metrics: Record<string, number>
}
interface Skill {
  id: number; name: string; description: string; category: string; enabled: boolean; usage_count: number
}
interface Task {
  id: number; title: string; status: string; created_at: string
}

// ========== API ==========
const API = window.api

// ========== Tab Component ==========
function TabButton({ label, active, onClick }: { label: string; active: boolean; onClick: () => void }) {
  return <button className={`tab-btn ${active ? 'active' : ''}`} onClick={onClick}>{label}</button>
}

// ========== Chat Panel ==========
function ChatPanel() {
  const [convs, setConvs] = useState<Conversation[]>([])
  const [activeConv, setActiveConv] = useState<number | null>(null)
  const [messages, setMessages] = useState<Message[]>([])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [newTitle, setNewTitle] = useState('')
  const [streamContent, setStreamContent] = useState('')
  const [providers, setProviders] = useState<Record<string, any>>({})
  const [selectedProvider, setSelectedProvider] = useState('deepseek')
  const [selectedModel, setSelectedModel] = useState('deepseek-chat')
  const [apiKey, setApiKey] = useState('')
  const [ollamaModels, setOllamaModels] = useState<string[]>([])
  const msgEnd = useRef<HTMLDivElement>(null)
  const streamRef = useRef('') // Track latest stream content across closures

  useEffect(() => {
    API.getConversations().then(setConvs)
    API.getProviders().then(p => {
      setProviders(p)
      if (p.deepseek) setSelectedModel(p.deepseek.models[0] || 'deepseek-chat')
    })
    API.getOllamaModels().then(r => setOllamaModels(r.models || []))
  }, [])
  useEffect(() => { msgEnd.current?.scrollIntoView({ behavior: 'smooth' }) }, [messages, streamContent])

  useEffect(() => {
    if (activeConv) API.getMessages(activeConv).then(setMessages)
    else setMessages([])
  }, [activeConv])

  // Stream listeners — use ref to avoid stale closure
  useEffect(() => {
    API.onStreamChunk((data) => {
      if (data.content) {
        streamRef.current += data.content
        setStreamContent(streamRef.current)
      }
      if (data.error) {
        streamRef.current += `\n[错误: ${data.error}]`
        setStreamContent(streamRef.current)
        setLoading(false)
      }
      if (data.done) {
        // data.done path — finalize message
        const finalContent = streamRef.current
        if (finalContent) {
          setMessages(prev => [...prev, {
            id: Date.now(), role: 'assistant',
            content: finalContent,
            created_at: new Date().toISOString()
          }])
        }
        setStreamContent('')
        streamRef.current = ''
        setLoading(false)
        API.getConversations().then(setConvs)
      }
    })
    API.onStreamDone(() => {
      // Stream done path — only add if not already handled by data.done
      const finalContent = streamRef.current
      if (finalContent) {
        setMessages(prev => [...prev, {
          id: Date.now(), role: 'assistant',
          content: finalContent,
          created_at: new Date().toISOString()
        }])
      }
      setStreamContent('')
      streamRef.current = ''
      setLoading(false)
      API.getConversations().then(setConvs)
    })
    API.onStreamError((err) => {
      setLoading(false)
      streamRef.current += `\n[连接错误: ${err}]`
      setStreamContent(streamRef.current)
    })
    return () => { API.removeStreamListeners() }
  }, [activeConv]) // Only re-bind when conversation changes

  const createConv = async () => {
    if (!newTitle.trim()) return
    const c = await API.createConversation(newTitle.trim())
    setConvs(prev => [...prev, c])
    setActiveConv(c.id)
    setNewTitle('')
  }

  const sendMsg = async () => {
    if (!input.trim() || !activeConv || loading) return
    const msg = input.trim()
    setInput('')
    setMessages(prev => [...prev, { id: Date.now(), role: 'user', content: msg, created_at: new Date().toISOString() }])
    setStreamContent('')
    setLoading(true)
    API.sendMessageStream(activeConv, msg, selectedModel, apiKey, selectedProvider)
  }

  const handleProviderChange = (p: string) => {
    setSelectedProvider(p)
    const cfg = providers[p]
    if (cfg && cfg.models && cfg.models.length > 0) {
      setSelectedModel(cfg.models[0])
    } else if (p === 'ollama' && ollamaModels.length > 0) {
      setSelectedModel(ollamaModels[0])
    }
  }

  return (
    <div className="chat-panel">
      <div className="chat-sidebar">
        <div className="chat-sidebar-header">
          <input value={newTitle} onChange={e => setNewTitle(e.target.value)}
            placeholder="新对话标题..." className="input-sm"
            onKeyDown={e => e.key === 'Enter' && createConv()} />
          <button className="btn-sm" onClick={createConv}>+</button>
        </div>
        <div className="conv-list">
          {convs.map(c => (
            <div key={c.id} className={`conv-item ${activeConv === c.id ? 'active' : ''}`}
              onClick={() => setActiveConv(c.id)}>
              <div className="conv-title">{c.title}</div>
              <div className="conv-meta">{c.model || '默认'}</div>
            </div>
          ))}
        </div>
      </div>
      <div className="chat-main">
        {activeConv ? (
          <>
            <div className="chat-toolbar">
              <select value={selectedProvider} onChange={e => handleProviderChange(e.target.value)}
                className="select-sm">
                {Object.keys(providers).map(p => (
                  <option key={p} value={p}>{p}</option>
                ))}
              </select>
              <select value={selectedModel} onChange={e => setSelectedModel(e.target.value)}
                className="select-sm">
                {(providers[selectedProvider]?.models || []).map((m: string) => (
                  <option key={m} value={m}>{m}</option>
                ))}
                {selectedProvider === 'ollama' && ollamaModels.map((m: string) => (
                  <option key={m} value={m}>{m}</option>
                ))}
              </select>
              <input value={apiKey} onChange={e => setApiKey(e.target.value)}
                placeholder="API Key (可选)" className="input-sm" type="password" />
            </div>
            <div className="messages">
              {messages.map(m => (
                <div key={m.id} className={`msg ${m.role}`}>
                  <div className="msg-role">{m.role === 'user' ? '你' : 'AI'}</div>
                  <div className="msg-content">{m.content}</div>
                </div>
              ))}
              {loading && (
                <div className="msg assistant">
                  <div className="msg-role">AI</div>
                  <div className="msg-content">{streamContent || '思考中...'}</div>
                </div>
              )}
              <div ref={msgEnd} />
            </div>
            <div className="input-bar">
              <input value={input} onChange={e => setInput(e.target.value)}
                placeholder="输入消息..." className="input-lg"
                onKeyDown={e => e.key === 'Enter' && sendMsg()} disabled={loading} />
              <button className="btn" onClick={sendMsg} disabled={loading}>发送</button>
            </div>
          </>
        ) : (
          <div className="empty-state">选择或创建一个对话开始</div>
        )}
      </div>
    </div>
  )
}

// ========== Memory Panel ==========
function MemoryPanel() {
  const [stats, setStats] = useState<MemoryStats | null>(null)
  const [query, setQuery] = useState('')
  const [results, setResults] = useState<any>(null)
  const [summary, setSummary] = useState('')
  const [details, setDetails] = useState('')
  const [importance, setImportance] = useState(0.5)
  const [activeTab, setActiveTab] = useState<'search' | 'timeline' | 'episodic' | 'semantic' | 'add'>('search')
  const [episodicList, setEpisodicList] = useState<any[]>([])
  const [semanticList, setSemanticList] = useState<any[]>([])
  const [selectedMem, setSelectedMem] = useState<any | null>(null)
  const [selectedLinks, setSelectedLinks] = useState<any[]>([])
  const [consolidating, setConsolidating] = useState(false)
  const [extracting, setExtracting] = useState(false)
  const [extractText, setExtractText] = useState('')
  const [extractResult, setExtractResult] = useState<any>(null)
  const [similarPairs, setSimilarPairs] = useState<any[]>([])
  const [semKey, setSemKey] = useState('')
  const [semValue, setSemValue] = useState('')
  const [semCategory, setSemCategory] = useState('general')
  const [sortBy, setSortBy] = useState<'time' | 'importance'>('time')

  useEffect(() => {
    API.getMemoryStats().then(setStats)
    loadEpisodic()
    loadSemantic()
  }, [])

  const loadEpisodic = async () => {
    const list = await API.listEpisodicMemory(50, 0, undefined, undefined)
    setEpisodicList(list)
  }

  const loadSemantic = async () => {
    const list = await API.listSemanticMemory(50, 0, undefined)
    setSemanticList(list)
  }

  const search = async () => {
    if (!query.trim()) return
    const r = await API.searchMemory(query.trim())
    setResults(r)
  }

  const addMemory = async () => {
    if (!summary.trim()) return
    await API.addEpisodicMemory(summary.trim(), details.trim(), importance)
    setSummary(''); setDetails(''); setImportance(0.5)
    API.getMemoryStats().then(setStats)
    loadEpisodic()
  }

  const addSemantic = async () => {
    if (!semKey.trim() || !semValue.trim()) return
    await API.addSemanticMemory(semKey.trim(), semValue.trim(), semCategory, 1.0)
    setSemKey(''); setSemValue(''); setSemCategory('general')
    API.getMemoryStats().then(setStats)
    loadSemantic()
  }

  const viewEpisodic = async (id: number) => {
    const mem = await API.getEpisodicMemory(id)
    setSelectedMem(mem)
    setSelectedLinks([])
  }

  const viewSemantic = async (id: number) => {
    const mem = await API.getSemanticMemory(id)
    const links = await API.getSemanticLinks(id)
    setSelectedMem(mem)
    setSelectedLinks(links)
  }

  const doConsolidate = async () => {
    setConsolidating(true)
    const result = await API.consolidateMemory()
    setConsolidating(false)
    API.getMemoryStats().then(setStats)
    loadEpisodic()
    loadSemantic()
    setExtractResult({ type: 'consolidate', data: result })
  }

  const doExtract = async () => {
    if (!extractText.trim()) return
    setExtracting(true)
    const result = await API.extractMemory('assistant', extractText.trim())
    setExtracting(false)
    setExtractResult(result)
    API.getMemoryStats().then(setStats)
    loadEpisodic()
    loadSemantic()
  }

  const doFindSimilar = async () => {
    const pairs = await API.findSimilarMemories(0.85)
    setSimilarPairs(pairs)
  }

  const doMerge = async (keepId: number, mergeId: number) => {
    await API.mergeMemories(keepId, mergeId)
    setSimilarPairs([])
    API.getMemoryStats().then(setStats)
    loadSemantic()
  }

  const deleteMem = async (id: number, type: string) => {
    if (type === 'episodic') {
      await API.deleteEpisodicMemory(id)
      loadEpisodic()
    }
    setSelectedMem(null)
    API.getMemoryStats().then(setStats)
  }

  const formatTime = (ts: number) => {
    const d = new Date(ts * 1000)
    return `${d.getMonth()+1}/${d.getDate()} ${d.getHours().toString().padStart(2,'0')}:${d.getMinutes().toString().padStart(2,'0')}`
  }

  return (
    <div className="panel">
      <div className="panel-section">
        <h3>记忆统计</h3>
        {stats && (
          <div className="stats-grid">
            <div className="stat-card">情景: {stats.episodic}</div>
            <div className="stat-card">语义: {stats.semantic}</div>
            <div className="stat-card">程序: {stats.procedural}</div>
            <div className="stat-card">关联: {stats.links}</div>
          </div>
        )}
      </div>

      <div className="tab-bar-sm">
        <button className={'tab-sm' + (activeTab === 'search' ? ' active' : '')} onClick={() => setActiveTab('search')}>搜索</button>
        <button className={'tab-sm' + (activeTab === 'timeline' ? ' active' : '')} onClick={() => setActiveTab('timeline')}>时间线</button>
        <button className={'tab-sm' + (activeTab === 'episodic' ? ' active' : '')} onClick={() => setActiveTab('episodic')}>情景记忆</button>
        <button className={'tab-sm' + (activeTab === 'semantic' ? ' active' : '')} onClick={() => setActiveTab('semantic')}>语义记忆</button>
        <button className={'tab-sm' + (activeTab === 'add' ? ' active' : '')} onClick={() => setActiveTab('add')}>管理</button>
      </div>

      {/* Detail view overlay */}
      {selectedMem && (
        <div className="detail-view">
          <div className="detail-header">
            <h4>{selectedMem.summary || selectedMem.key || selectedMem.name}</h4>
            <button className="btn-sm" onClick={() => setSelectedMem(null)}>关闭</button>
          </div>
          <div className="detail-body">
            <p><strong>类型:</strong> {selectedMem.summary ? '情景' : selectedMem.key ? '语义' : '程序'}</p>
            {selectedMem.importance !== undefined && <p><strong>重要性:</strong> {selectedMem.importance.toFixed(2)}</p>}
            {selectedMem.confidence !== undefined && <p><strong>置信度:</strong> {selectedMem.confidence.toFixed(2)}</p>}
            {selectedMem.category && <p><strong>分类:</strong> {selectedMem.category}</p>}
            {selectedMem.details && <p><strong>详情:</strong> {selectedMem.details}</p>}
            {selectedMem.value && <p><strong>内容:</strong> {selectedMem.value}</p>}
            {selectedMem.created_at && <p><strong>创建:</strong> {formatTime(selectedMem.created_at)}</p>}
            {selectedMem.access_count !== undefined && <p><strong>访问:</strong> {selectedMem.access_count}次</p>}
            {selectedMem.event_time && <p><strong>事件时间:</strong> {formatTime(selectedMem.event_time)}</p>}
            {selectedMem.tags && <p><strong>标签:</strong> {JSON.parse(selectedMem.tags || '[]').join(', ')}</p>}
            {selectedMem.steps && <p><strong>步骤:</strong> {selectedMem.steps}</p>}
          </div>
          {selectedLinks.length > 0 && (
            <div className="detail-links">
              <h5>关联记忆 ({selectedLinks.length})</h5>
              {selectedLinks.map((link, i) => (
                <div key={i} className="link-item">
                  <span className="link-target">{link.target_key}</span>
                  <span className="link-weight">({(link.weight * 100).toFixed(0)}%)</span>
                </div>
              ))}
            </div>
          )}
          <div className="detail-actions">
            <button className="btn-sm btn-danger" onClick={() => deleteMem(selectedMem.id, selectedMem.summary ? 'episodic' : 'semantic')}>删除</button>
          </div>
        </div>
      )}

      {activeTab === 'search' && (
        <div className="panel-section">
          <h3>搜索记忆</h3>
          <div className="input-row">
            <input value={query} onChange={e => setQuery(e.target.value)}
              placeholder="搜索记忆..." className="input-lg"
              onKeyDown={e => e.key === 'Enter' && search()} />
            <button className="btn" onClick={search}>搜索</button>
          </div>
          {results && (
            <div className="results">
              {results.episodic?.length > 0 && (
                <div><h4>情景记忆</h4>{results.episodic.map((r: any, i: number) => (
                  <div key={i} className="result-item clickable" onClick={() => viewEpisodic(r.id)}>
                    {r.summary} <span className="tag">{r.importance?.toFixed(2)}</span>
                  </div>
                ))}</div>
              )}
              {results.semantic?.length > 0 && (
                <div><h4>语义记忆</h4>{results.semantic.map((r: any, i: number) => (
                  <div key={i} className="result-item clickable" onClick={() => viewSemantic(r.id)}>
                    {r.key}: {r.value?.substring(0, 80)}...
                  </div>
                ))}</div>
              )}
              {(!results.episodic?.length && !results.semantic?.length) && <div className="empty">无结果</div>}
            </div>
          )}
        </div>
      )}

      {activeTab === 'timeline' && (
        <div className="panel-section">
          <h3>记忆时间线</h3>
          <div className="timeline">
            {(() => {
              const allMems = [
                ...episodicList.map((m: any) => ({ ...m, _type: 'episodic' })),
                ...semanticList.map((m: any) => ({ ...m, _type: 'semantic', _label: m.key })),
              ]
              allMems.sort((a, b) => (b.event_time || b.created_at || 0) - (a.event_time || a.created_at || 0))
              const groups: Record<string, any[]> = {}
              allMems.forEach(m => {
                const d = new Date((m.event_time || m.created_at || 0) * 1000)
                const key = `${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}`
                if (!groups[key]) groups[key] = []
                groups[key].push(m)
              })
              return Object.entries(groups).map(([date, mems]) => (
                <div key={date} className="timeline-day">
                  <div className="timeline-date">{date}</div>
                  {mems.map((mem: any, i: number) => (
                    <div key={i} className="timeline-item clickable"
                      onClick={() => mem._type === 'episodic' ? viewEpisodic(mem.id) : viewSemantic(mem.id)}>
                      <div className="timeline-dot" style={{background: mem._type === 'episodic' ? 'var(--accent)' : 'var(--accent2, #4fc3f7)'}} />
                      <div className="timeline-content">
                        <div className="timeline-title">{mem.summary || mem.key || mem.name}</div>
                        <div className="timeline-meta">
                          <span className="tag">{mem._type === 'episodic' ? '情景' : '语义'}</span>
                          {mem.importance !== undefined && <span className="tag">重要性: {mem.importance.toFixed(2)}</span>}
                          {mem.confidence !== undefined && <span className="tag">置信度: {mem.confidence.toFixed(2)}</span>}
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              ))
            })()}
            {episodicList.length === 0 && semanticList.length === 0 && <div className="empty">暂无记忆</div>}
          </div>
        </div>
      )}

      {activeTab === 'episodic' && (
        <div className="panel-section">
          <h3>情景记忆列表</h3>
          <div className="input-row" style={{marginBottom:8}}>
            <span style={{fontSize:13,color:'var(--fg2)'}}>排序:</span>
            <select value={sortBy} onChange={e => setSortBy(e.target.value as any)} className="select-sm">
              <option value="time">按时间</option>
              <option value="importance">按重要性</option>
            </select>
          </div>
          <div className="doc-list">
            {[...episodicList]
              .sort((a, b) => sortBy === 'importance'
                ? (b.importance || 0) - (a.importance || 0)
                : (b.event_time || b.created_at || 0) - (a.event_time || a.created_at || 0))
              .map((mem, i) => (
              <div key={i} className="doc-item clickable" onClick={() => viewEpisodic(mem.id)}>
                <div className="doc-title">{mem.summary}</div>
                <div className="doc-meta">
                  重要性: {mem.importance?.toFixed(2)} | {formatTime(mem.event_time)}
                  {mem.tags && JSON.parse(mem.tags || '[]').length > 0 && ` | 标签: ${JSON.parse(mem.tags).join(', ')}`}
                </div>
              </div>
            ))}
            {episodicList.length === 0 && <div className="empty">暂无情景记忆</div>}
          </div>
        </div>
      )}

      {activeTab === 'semantic' && (
        <div className="panel-section">
          <h3>语义记忆列表</h3>
          <div className="doc-list">
            {semanticList.map((mem, i) => (
              <div key={i} className="doc-item clickable" onClick={() => viewSemantic(mem.id)}>
                <div className="doc-title">{mem.key}</div>
                <div className="doc-meta">
                  置信度: {mem.confidence?.toFixed(2)} | 分类: {mem.category} | 访问: {mem.access_count}次
                </div>
              </div>
            ))}
            {semanticList.length === 0 && <div className="empty">暂无语义记忆</div>}
          </div>
        </div>
      )}

      {activeTab === 'add' && (
        <>
          <div className="panel-section">
            <h3>添加情景记忆</h3>
            <input value={summary} onChange={e => setSummary(e.target.value)} placeholder="摘要..." className="input-lg" />
            <textarea value={details} onChange={e => setDetails(e.target.value)} placeholder="详细内容..." className="textarea" rows={2} />
            <div className="input-row">
              <label>重要性: {importance.toFixed(1)}</label>
              <input type="range" min="0" max="1" step="0.1" value={importance}
                onChange={e => setImportance(parseFloat(e.target.value))} />
              <button className="btn" onClick={addMemory}>保存</button>
            </div>
          </div>

          <div className="panel-section">
            <h3>添加语义记忆</h3>
            <div className="input-row">
              <input value={semKey} onChange={e => setSemKey(e.target.value)} placeholder="键名..." className="input-lg" />
              <select value={semCategory} onChange={e => setSemCategory(e.target.value)} className="select-sm">
                <option value="general">通用</option>
                <option value="extracted">提取</option>
                <option value="consolidated">整合</option>
                <option value="preference">偏好</option>
                <option value="knowledge">知识</option>
              </select>
            </div>
            <textarea value={semValue} onChange={e => setSemValue(e.target.value)} placeholder="内容..." className="textarea" rows={2} />
            <button className="btn" onClick={addSemantic}>保存语义记忆</button>
          </div>

          <div className="panel-section">
            <h3>记忆提取</h3>
            <textarea value={extractText} onChange={e => setExtractText(e.target.value)}
              placeholder="粘贴 AI 回复内容以自动提取关键事实..." className="textarea" rows={3} />
            <button className="btn" onClick={doExtract} disabled={extracting}>
              {extracting ? '提取中...' : '提取记忆'}
            </button>
            {extractResult && extractResult.type !== 'consolidate' && (
              <div className="extract-result">
                <p>情景记忆: {extractResult.episodic ? '✅' : '❌'}</p>
                <p>语义记忆: {extractResult.semantic?.length || 0} 条</p>
                <p>重要性: {extractResult.importance?.toFixed(2)}</p>
              </div>
            )}
          </div>

          <div className="panel-section">
            <h3>记忆整合</h3>
            <div className="input-row">
              <button className="btn" onClick={doConsolidate} disabled={consolidating}>
                {consolidating ? '整合中...' : '执行整合'}
              </button>
              <button className="btn" onClick={doFindSimilar}>检测相似记忆</button>
            </div>
            {extractResult?.type === 'consolidate' && (
              <div className="extract-result">
                <p>整合: {extractResult.data.consolidated} 条</p>
                <p>归档: {extractResult.data.archived} 条</p>
                <p>合并: {extractResult.data.merged} 对</p>
              </div>
            )}
            {similarPairs.length > 0 && (
              <div className="similar-pairs">
                <h4>相似记忆对 ({similarPairs.length})</h4>
                {similarPairs.map((pair, i) => (
                  <div key={i} className="similar-item">
                    <div className="similar-text">
                      <strong>{pair.source.key}</strong> ↔ <strong>{pair.target.key}</strong>
                      <span className="tag">{(pair.similarity * 100).toFixed(0)}%</span>
                    </div>
                    <button className="btn-sm" onClick={() => doMerge(pair.source.id, pair.target.id)}>合并</button>
                  </div>
                ))}
              </div>
            )}
            {similarPairs.length === 0 && activeTab === 'add' && (
              <p className="hint">点击「检测相似记忆」查找可合并的记忆对</p>
            )}
          </div>
        </>
      )}
    </div>
  )
}

// ========== Knowledge Panel ==========
function KnowledgePanel() {
  const [stats, setStats] = useState<KnowledgeStats | null>(null)
  const [query, setQuery] = useState('')
  const [results, setResults] = useState<any[] | null>(null)
  const [docs, setDocs] = useState<any[]>([])
  const [selectedDoc, setSelectedDoc] = useState<any | null>(null)
  const [importing, setImporting] = useState(false)
  const [importMsg, setImportMsg] = useState('')
  const [showTextImport, setShowTextImport] = useState(false)
  const [textTitle, setTextTitle] = useState('')
  const [textContent, setTextContent] = useState('')
  const [textTags, setTextTags] = useState('')
  const [textImporting, setTextImporting] = useState(false)
  const [activeTab, setActiveTab] = useState<'search' | 'docs' | 'stats'>('search')
  const [tags, setTags] = useState<any[]>([])
  const [newTag, setNewTag] = useState('')
  const [reindexing, setReindexing] = useState(false)
  const [searchQuery, setSearchQuery] = useState('')
  const [filterType, setFilterType] = useState('')
  const [filterTag, setFilterTag] = useState('')
  const [showFilters, setShowFilters] = useState(false)

  useEffect(() => {
    API.getKnowledgeStats().then(setStats)
    loadDocs()
    loadTags()
  }, [])

  const loadDocs = async () => {
    const d = await API.listKnowledgeDocs(50, 0)
    setDocs(d)
  }

  const loadTags = async () => {
    try {
      const t = await API.listKnowledgeTags()
      setTags(t || [])
    } catch { setTags([]) }
  }

  const search = async () => {
    if (!query.trim()) return
    setSearchQuery(query.trim())
    const filters: any = {}
    if (filterType) filters.doc_type = filterType
    if (filterTag) filters.tag = filterTag
    const r = await API.searchKnowledge(query.trim(), filters)
    const resultsList = r.results || r
    setResults(resultsList)
  }

  const importFile = async () => {
    setImporting(true)
    setImportMsg('')
    try {
      const result = await API.importKnowledgeFile()
      if (result.imported > 0) {
        setImportMsg(`✅ 成功导入 ${result.imported} 个文件`)
        loadDocs()
        API.getKnowledgeStats().then(setStats)
      } else if (result.errors?.length > 0) {
        setImportMsg(`❌ 导入失败: ${result.errors.join('; ')}`)
      } else {
        setImportMsg('已取消')
      }
    } catch (e: any) {
      setImportMsg(`❌ 导入出错: ${e.message}`)
    }
    setImporting(false)
  }

  const importText = async () => {
    if (!textTitle.trim() || !textContent.trim()) return
    setTextImporting(true)
    try {
      const tags = textTags.split(',').map(t => t.trim()).filter(Boolean)
      await API.importKnowledgeText(textTitle.trim(), textContent.trim(), 'manual', tags)
      setTextTitle(''); setTextContent(''); setTextTags('')
      setShowTextImport(false)
      loadDocs()
      API.getKnowledgeStats().then(setStats)
      setImportMsg('✅ 文本导入成功')
    } catch (e: any) {
      setImportMsg(`❌ 导入失败: ${e.message}`)
    }
    setTextImporting(false)
  }

  const viewDoc = async (id: number) => {
    const doc = await API.getKnowledgeDoc(id)
    setSelectedDoc(doc)
  }

  const deleteDoc = async (id: number) => {
    await API.deleteKnowledgeDoc(id)
    setSelectedDoc(null)
    loadDocs()
    API.getKnowledgeStats().then(setStats)
  }

  const addTag = async () => {
    if (!newTag.trim() || !selectedDoc?.chunks?.length) return
    for (const chunk of selectedDoc.chunks) {
      await API.addKnowledgeTag(chunk.id, newTag.trim())
    }
    setNewTag('')
    loadTags()
  }

  const doReindex = async () => {
    setReindexing(true)
    try {
      const r = await API.reindexKnowledge()
      setImportMsg(`✅ 重新索引完成: ${r.reindexed} 个分块`)
    } catch (e: any) {
      setImportMsg(`❌ 重新索引失败: ${e.message}`)
    }
    setReindexing(false)
  }

  const highlightCode = (code: string, lang?: string) => {
    // Basic syntax highlighting for common languages
    let h = code
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
    // Keywords
    const keywords = lang === 'python' ? '\\b(def|class|import|from|return|if|else|elif|for|while|try|except|with|as|async|await|True|False|None|in|not|and|or|is|lambda|yield|raise|pass|break|continue|self|print|len|range|dict|list|set|str|int|float|bool|type|super|global|nonlocal)\\b'
      : lang === 'javascript' || lang === 'typescript' || lang === 'ts' || lang === 'js' ? '\\b(const|let|var|function|return|if|else|for|while|try|catch|async|await|import|export|from|class|extends|new|this|true|false|null|undefined|typeof|instanceof|throw|switch|case|break|continue|default|in|of|yield|delete|void|with|do|map|filter|reduce|forEach|Promise|console|require|module)\\b'
      : '\\b(def|class|import|return|if|else|for|while|try|catch|const|let|var|function|true|false|null|async|await|new|this|from|export|in|not|and|or)\\b'
    h = h.replace(new RegExp(keywords, 'g'), '<span style="color:#cba6f7">$1</span>')
    // Strings
    h = h.replace(/("[^"]*"|'[^']*'|`[^`]*`)/g, '<span style="color:#a6e3a1">$1</span>')
    // Numbers
    h = h.replace(/\b(\d+\.?\d*)\b/g, '<span style="color:#fab387">$1</span>')
    // Comments
    h = h.replace(/(#.*$|\/\/.*$|\/\*[\s\S]*?\*\/)/gm, '<span style="color:#6c7086">$1</span>')
    return h
  }

  const renderContent = (text: string) => {
    if (!text) return ''
    let html = text
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/```(\w*)\n?([\s\S]*?)```/g, (_, lang, code) => {
        return `<pre><code>${highlightCode(code, lang)}</code></pre>`
      })
      .replace(/`([^`]+)`/g, '<code>$1</code>')
      .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
      .replace(/^### (.+)$/gm, '<h4>$1</h4>')
      .replace(/^## (.+)$/gm, '<h3>$1</h3>')
      .replace(/^# (.+)$/gm, '<h2>$1</h2>')
      .replace(/\n/g, '<br/>')
    if (searchQuery) {
      const re = new RegExp(`(${searchQuery.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')})`, 'gi')
      html = html.replace(re, '<mark>$1</mark>')
    }
    return html
  }

  return (
    <div className="panel">
      <div className="panel-section">
        <h3>知识库统计</h3>
        {stats && (<>
          <div className="stats-grid">
            <div className="stat-card">文档: {stats.docs}</div>
            <div className="stat-card">分块: {stats.chunks}</div>
            <div className="stat-card">标签: {stats.tags || 0}</div>
            <div className="stat-card">全文搜索: {stats.fts_available ? '✅' : '❌'}</div>
          </div>
          {stats.by_type && Object.keys(stats.by_type).length > 0 && (
            <div className="type-breakdown" style={{marginTop:8,display:'flex',gap:4,flexWrap:'wrap'}}>
              {Object.entries(stats.by_type).map(([type, count]) => (
                <span key={type} className="tag">{type}: {count as number}</span>
              ))}
            </div>
          )}
        </>)}
      </div>

      <div className="panel-section">
        <h3>导入文档</h3>
        <div className="input-row">
          <button className="btn" onClick={importFile} disabled={importing}>
            {importing ? '导入中...' : '📁 选择文件'}
          </button>
          <button className="btn" onClick={() => setShowTextImport(!showTextImport)}>
            {showTextImport ? '✕ 取消' : '📝 粘贴文本'}
          </button>
          <button className="btn" onClick={doReindex} disabled={reindexing}>
            {reindexing ? '索引中...' : '🔄 重建索引'}
          </button>
        </div>
        {importMsg && <div className="import-msg">{importMsg}</div>}

        {showTextImport && (
          <div className="text-import-form">
            <input value={textTitle} onChange={e => setTextTitle(e.target.value)}
              placeholder="文档标题" className="input-lg" />
            <textarea value={textContent} onChange={e => setTextContent(e.target.value)}
              placeholder="粘贴文档内容..." className="textarea" rows={6} />
            <input value={textTags} onChange={e => setTextTags(e.target.value)}
              placeholder="标签（逗号分隔）" className="input-lg" />
            <button className="btn" onClick={importText} disabled={textImporting}>
              {textImporting ? '导入中...' : '导入文本'}
            </button>
          </div>
        )}
      </div>

      <div className="panel-section">
        <div className="tab-bar-sm">
          <button className={`tab-sm ${activeTab === 'search' ? 'active' : ''}`}
            onClick={() => setActiveTab('search')}>搜索</button>
          <button className={`tab-sm ${activeTab === 'docs' ? 'active' : ''}`}
            onClick={() => setActiveTab('docs')}>文档列表 ({docs.length})</button>
          <button className={`tab-sm ${activeTab === 'stats' ? 'active' : ''}`}
            onClick={() => setActiveTab('stats')}>标签 ({tags.length})</button>
        </div>

        {activeTab === 'search' && (
          <>
            <div className="input-row">
              <input value={query} onChange={e => setQuery(e.target.value)}
                placeholder="搜索知识库..." className="input-lg"
                onKeyDown={e => e.key === 'Enter' && search()} />
              <button className="btn" onClick={search}>搜索</button>
              <button className="btn-sm" onClick={() => setShowFilters(!showFilters)}>
                {showFilters ? '✕ 收起' : '⚙ 筛选'}
              </button>
            </div>
            {showFilters && (
              <div className="filter-bar" style={{display:'flex',gap:8,flexWrap:'wrap',marginBottom:8,padding:8,background:'var(--bg2)',borderRadius:6}}>
                <select value={filterType} onChange={e => setFilterType(e.target.value)} className="select-sm">
                  <option value="">全部类型</option>
                  {stats?.by_type && Object.keys(stats.by_type).map(t => (
                    <option key={t} value={t}>{t}</option>
                  ))}
                </select>
                <input value={filterTag} onChange={e => setFilterTag(e.target.value)}
                  placeholder="标签筛选..." className="input-sm" style={{width:120}} />
                {(filterType || filterTag) && (
                  <button className="btn-sm" onClick={() => { setFilterType(''); setFilterTag(''); }}>清除</button>
                )}
              </div>
            )}
            {results && (
              <div className="results">
                {results.length > 0 ? results.map((r: any, i: number) => (
                  <div key={i} className="result-item clickable" onClick={() => viewDoc(r.doc_id)}>
                    <div className="result-title">{r.doc_title || r.heading || '片段'}</div>
                    <div className="result-text" dangerouslySetInnerHTML={{
                      __html: renderContent(r.content?.substring(0, 300))
                    }} />
                    <div className="result-meta">
                      <span className="tag">{r.doc_type || '未知'}</span>
                      得分: {r.bm25_score?.toFixed(3) || r.score?.toFixed(3)}
                      {r.doc_source && ` | 来源: ${r.doc_source}`}
                    </div>
                  </div>
                )) : <div className="empty">无结果</div>}
              </div>
            )}
          </>
        )}

        {activeTab === 'docs' && (
          <div className="doc-list">
            {docs.length > 0 ? docs.map((d: any) => (
              <div key={d.id} className={`doc-item ${selectedDoc?.id === d.id ? 'active' : ''}`}
                onClick={() => viewDoc(d.id)}>
                <div className="doc-title">{d.title}</div>
                <div className="doc-meta">
                  <span className="tag">{d.doc_type || d.source || '未知'}</span>
                  <span className="tag">{d.chunk_count || 0} 分块</span>
                  <span className="tag">{d.size ? `${(d.size / 1024).toFixed(1)}KB` : ''}</span>
                </div>
              </div>
            )) : <div className="empty">暂无文档</div>}
          </div>
        )}

        {activeTab === 'stats' && (
          <div className="tags-section">
            <h4>标签列表</h4>
            <div className="tags-cloud" style={{display:'flex',gap:6,flexWrap:'wrap',padding:'8px 0'}}>
              {tags.length > 0 ? tags.map((t: any, i: number) => (
                <span key={i} className="tag" style={{fontSize:Math.min(16,12+(t.count||1)*2)+'px'}}>
                  {t.tag} ({t.count || 1})
                </span>
              )) : <div className="empty">暂无标签</div>}
            </div>
            {selectedDoc && (
              <div className="add-tag-row" style={{display:'flex',gap:8,marginTop:8}}>
                <input value={newTag} onChange={e => setNewTag(e.target.value)}
                  placeholder="添加标签到当前文档..." className="input-lg"
                  onKeyDown={e => e.key === 'Enter' && addTag()} />
                <button className="btn-sm" onClick={addTag}>添加</button>
              </div>
            )}
          </div>
        )}
      </div>

      {selectedDoc && (
        <div className="panel-section doc-viewer">
          <div className="doc-viewer-header">
            <h3>{selectedDoc.title}</h3>
            <div className="input-row">
              <span className="tag">{selectedDoc.doc_type || selectedDoc.source}</span>
              <button className="btn-sm" onClick={() => setSelectedDoc(null)}>关闭</button>
              <button className="btn-sm btn-danger" onClick={() => deleteDoc(selectedDoc.id)}>删除</button>
            </div>
          </div>
          <div className="doc-viewer-content">
            {selectedDoc.chunks?.map((chunk: any, i: number) => (
              <div key={i} className="chunk-item">
                <div className="chunk-num">#{i + 1} {chunk.heading ? `— ${chunk.heading}` : ''}</div>
                <div className="chunk-text" dangerouslySetInnerHTML={{
                  __html: renderContent(chunk.content)
                }} />
              </div>
            ))}
            {(!selectedDoc.chunks || selectedDoc.chunks.length === 0) && <div className="empty">无分块内容</div>}
          </div>
        </div>
      )}
    </div>
  )
}

// ========== Skills Panel ==========
function SkillsPanel() {
  const [skills, setSkills] = useState<any[]>([])
  const [selectedSkill, setSelectedSkill] = useState<any>(null)
  const [showCreate, setShowCreate] = useState(false)
  const [editSkill, setEditSkill] = useState<any>(null)
  const [execResult, setExecResult] = useState<string>('')
  const [execParams, setExecParams] = useState('')
  const [executing, setExecuting] = useState(false)
  const [skillTab, setSkillTab] = useState<'list' | 'create'>('list')

  // Create/Edit form state
  const [formName, setFormName] = useState('')
  const [formDesc, setFormDesc] = useState('')
  const [formCode, setFormCode] = useState('')
  const [formCategory, setFormCategory] = useState('general')

  const loadSkills = () => API.getSkills().then(setSkills)
  useEffect(() => { loadSkills() }, [])

  const openCreate = () => {
    setEditSkill(null)
    setFormName(''); setFormDesc(''); setFormCode(''); setFormCategory('general')
    setSkillTab('create')
  }

  const openEdit = (s: any) => {
    setEditSkill(s)
    setFormName(s.name); setFormDesc(s.description || ''); setFormCode(s.code || ''); setFormCategory(s.category || 'general')
    setSkillTab('create')
  }

  const saveSkill = async () => {
    if (!formName.trim()) return
    if (editSkill) {
      await API.updateSkill(editSkill.id, { name: formName, description: formDesc, code: formCode, category: formCategory })
    } else {
      await API.createSkill({ name: formName, description: formDesc, code: formCode, category: formCategory })
    }
    setSkillTab('list')
    loadSkills()
  }

  const deleteSkill = async (id: number) => {
    if (!confirm('确定删除此技能？')) return
    await API.deleteSkill(id)
    setSelectedSkill(null)
    loadSkills()
  }

  const executeSkill = async (id: number) => {
    setExecuting(true)
    setExecResult('')
    try {
      let params: any = {}
      if (execParams.trim()) {
        try { params = JSON.parse(execParams) } catch { params = { query: execParams } }
      }
      const r = await API.executeSkill(id, params)
      setExecResult(r.result || r.error || '无输出')
    } catch (e: any) {
      setExecResult(`执行失败: ${e.message || e}`)
    }
    setExecuting(false)
  }

  const recordFromTask = async () => {
    const taskId = prompt('输入任务 ID 以录制技能:')
    if (!taskId) return
    try {
      const r = await API.recordSkillFromTask(parseInt(taskId))
      if (r.error) { alert(r.error); return }
      alert(`技能已录制: ${r.name} (ID: ${r.id})`)
      loadSkills()
    } catch (e: any) {
      alert(`录制失败: ${e.message || e}`)
    }
  }

  return (
    <div className="panel">
      <div className="panel-section">
        <div className="input-row" style={{marginBottom:8}}>
          <h3 style={{margin:0}}>技能工坊 ({skills.length})</h3>
          <button className="btn" onClick={openCreate}>+ 新建</button>
          <button className="btn-sm" onClick={recordFromTask}>从任务录制</button>
        </div>

        {skillTab === 'create' && (
          <div className="skill-editor">
            <h4>{editSkill ? '编辑技能' : '新建技能'}</h4>
            <div className="form-group">
              <label>名称</label>
              <input value={formName} onChange={e => setFormName(e.target.value)} placeholder="技能名称" className="input-lg" />
            </div>
            <div className="form-group">
              <label>描述</label>
              <input value={formDesc} onChange={e => setFormDesc(e.target.value)} placeholder="技能描述" className="input-lg" />
            </div>
            <div className="form-group">
              <label>分类</label>
              <select value={formCategory} onChange={e => setFormCategory(e.target.value)} className="select-sm">
                <option value="general">通用</option>
                <option value="search">搜索</option>
                <option value="text">文本</option>
                <option value="file">文件</option>
                <option value="execution">执行</option>
                <option value="knowledge">知识库</option>
                <option value="memory">记忆</option>
                <option value="recorded">录制</option>
              </select>
            </div>
            <div className="form-group">
              <label>代码 (Python)</label>
              <textarea value={formCode} onChange={e => setFormCode(e.target.value)}
                placeholder='# 技能代码，params 包含输入参数'
                rows={8} className="code-input" />
            </div>
            <div className="input-row">
              <button className="btn" onClick={saveSkill}>保存</button>
              <button className="btn-sm" onClick={() => setSkillTab('list')}>取消</button>
            </div>
          </div>
        )}

        {skillTab === 'list' && (
          <>
            <div className="skills-grid">
              {skills.map(s => (
                <div key={s.id} className={`skill-card ${s.enabled ? '' : 'disabled'} ${selectedSkill?.id === s.id ? 'active' : ''}`}
                  onClick={() => setSelectedSkill(selectedSkill?.id === s.id ? null : s)}>
                  <div className="skill-name">{s.name}</div>
                  <div className="skill-desc">{s.description}</div>
                  <div className="skill-meta">
                    <span className="tag">{s.category}</span>
                    <span>使用: {s.usage_count || 0}次</span>
                    <span className={s.enabled ? 'status-on' : 'status-off'}>{s.enabled ? '启用' : '禁用'}</span>
                  </div>
                </div>
              ))}
              {skills.length === 0 && <div className="empty">暂无技能</div>}
            </div>

            {selectedSkill && (
              <div className="skill-detail">
                <h4>{selectedSkill.name}</h4>
                <div className="skill-detail-meta">
                  <span className="tag">{selectedSkill.category}</span>
                  <span className="tag">{selectedSkill.source === 'builtin' ? '内置' : '用户'}</span>
                  <span className="tag">v{selectedSkill.version}</span>
                  <span className="tag">使用 {selectedSkill.usage_count || 0} 次</span>
                </div>
                <p style={{color:'var(--fg2)',fontSize:13}}>{selectedSkill.description}</p>

                <div className="form-group">
                  <label>执行参数 (JSON)</label>
                  <input value={execParams} onChange={e => setExecParams(e.target.value)}
                    placeholder='{"query": "搜索内容"} 或直接输入文本' className="input-lg" />
                </div>
                <div className="input-row">
                  <button className="btn" onClick={() => executeSkill(selectedSkill.id)} disabled={executing}>
                    {executing ? '执行中...' : '▶ 执行'}
                  </button>
                  {selectedSkill.source !== 'builtin' && (
                    <>
                      <button className="btn-sm" onClick={() => openEdit(selectedSkill)}>编辑</button>
                      <button className="btn-sm btn-danger" onClick={() => deleteSkill(selectedSkill.id)}>删除</button>
                    </>
                  )}
                </div>

                {execResult && (
                  <div className="exec-result">
                    <label>执行结果</label>
                    <pre style={{background:'var(--bg2)',padding:8,borderRadius:4,fontSize:13,whiteSpace:'pre-wrap',wordBreak:'break-all'}}>{execResult}</pre>
                  </div>
                )}

                <details style={{marginTop:8}}>
                  <summary style={{cursor:'pointer',color:'var(--fg2)',fontSize:13}}>查看代码</summary>
                  <pre style={{marginTop:4}}><code>{selectedSkill.code || '# 无代码'}</code></pre>
                </details>
              </div>
            )}
          </>
        )}
      </div>
    </div>
  )
}

// ========== Tasks Panel (Agent Engine) ==========
function TasksPanel() {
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

// ========== Dashboard Panel ==========
function DashboardPanel() {
  const [data, setData] = useState<DashboardData | null>(null)

  useEffect(() => { API.getDashboard().then(setData) }, [])

  return (
    <div className="panel">
      <div className="panel-section">
        <h3>仪表板</h3>
        {data ? (
          <>
            <div className="stats-grid">
              <div className="stat-card highlight">今日任务: {data.tasks_today}</div>
              <div className="stat-card highlight">今日消息: {data.messages_today}</div>
              <div className="stat-card highlight">今日记忆: {data.memories_today}</div>
              <div className="stat-card highlight">成功率: {(data.success_rate * 100).toFixed(0)}%</div>
              <div className="stat-card highlight">技能使用: {data.skill_usage}</div>
            </div>
            {Object.keys(data.recent_metrics).length > 0 && (
              <div className="panel-section">
                <h4>最近指标</h4>
                <div className="metrics-list">
                  {Object.entries(data.recent_metrics).map(([k, v]) => (
                    <div key={k} className="metric-item">{k}: {typeof v === 'number' ? v.toFixed(2) : v}</div>
                  ))}
                </div>
              </div>
            )}
          </>
        ) : <div className="empty">加载中...</div>}
      </div>
    </div>
  )
}

// ========== Evolution Panel ==========
function EvolutionPanel() {
  const [stats, setStats] = useState<any>(null)
  const [patterns, setPatterns] = useState<any[]>([])
  const [errors, setErrors] = useState<any[]>([])
  const [suggestions, setSuggestions] = useState<any[]>([])
  const [analysis, setAnalysis] = useState<any>(null)
  const [subTab, setSubTab] = useState('stats')
  const [loading, setLoading] = useState('')
  const [message, setMessage] = useState('')

  // Day 11: Error Learning
  const [errorAnalyses, setErrorAnalyses] = useState<any[]>([])
  const [errorSummary, setErrorSummary] = useState<any>(null)

  // Day 11: Memory Consolidation
  const [memoryReport, setMemoryReport] = useState<any>(null)
  const [consolidating, setConsolidating] = useState(false)

  // Day 11: Performance
  const [perfSummary, setPerfSummary] = useState<any>(null)
  const [slowOps, setSlowOps] = useState<any>(null)
  const [optSuggestions, setOptSuggestions] = useState<any[]>([])

  // Day 12: Evolution Scheduler
  const [schedulerStatus, setSchedulerStatus] = useState<any[]>([])

  // Day 12: Evolution Reports
  const [reports, setReports] = useState<any[]>([])
  const [selectedReport, setSelectedReport] = useState<any>(null)

  // Day 12: Evolution Feedback
  const [feedbackList, setFeedbackList] = useState<any[]>([])
  const [feedbackStats, setFeedbackStats] = useState<any>(null)
  const [newFeedbackType, setNewFeedbackType] = useState('suggestion')
  const [newFeedbackContent, setNewFeedbackContent] = useState('')
  const [newFeedbackRating, setNewFeedbackRating] = useState(3)

  const loadAll = () => {
    API.getEvolutionStats().then(setStats)
    API.getEvolutionPatterns().then(setPatterns)
    API.getEvolutionErrors().then(setErrors)
    API.getEvolutionSuggestions('pending').then(setSuggestions)
    API.analyzeEvolutionActivity(60).then(setAnalysis)
  }

  const loadErrorLearning = () => {
    API.getErrorAnalysis().then(setErrorAnalyses)
    API.getErrorSummary().then(setErrorSummary)
  }

  const loadMemoryReport = () => {
    API.getMemoryReport().then(setMemoryReport)
  }

  const loadPerformance = () => {
    API.getPerformanceSummary().then(setPerfSummary)
    API.getSlowOperations(5000).then(setSlowOps)
    API.getOptimizationSuggestions().then(setOptSuggestions)
  }

  const loadScheduler = () => {
    API.getEvolutionSchedulerStatus().then(setSchedulerStatus)
  }

  const loadReports = (reportType?: string) => {
    API.getEvolutionReports(reportType, 20).then(setReports)
  }

  const loadFeedback = (feedbackType?: string) => {
    API.getEvolutionFeedback(feedbackType, 50).then(setFeedbackList)
    API.getEvolutionFeedbackStats().then(setFeedbackStats)
  }

  const handleRunSchedulerTask = async (name: string) => {
    setLoading('sched-' + name)
    try {
      await API.runSchedulerTask(name)
      setMessage('已触发: ' + name)
      loadScheduler()
    } catch (e: any) {
      setMessage('触发失败: ' + (e.message || e))
    }
    setLoading('')
  }

  const handleGenerateReport = async (reportType: string) => {
    setLoading('report-' + reportType)
    try {
      const result = await API.generateEvolutionReport(reportType)
      setMessage('报告已生成: ' + (result.id || ''))
      loadReports()
    } catch (e: any) {
      setMessage('生成失败: ' + (e.message || e))
    }
    setLoading('')
  }

  const handleViewReport = async (id: number) => {
    try {
      const r = await API.getEvolutionReport(id)
      setSelectedReport(r)
    } catch (e: any) {
      setMessage('加载报告失败')
    }
  }

  const handleSubmitFeedback = async () => {
    if (!newFeedbackContent.trim()) return
    setLoading('feedback')
    try {
      await API.recordEvolutionFeedback({
        feedback_type: newFeedbackType,
        content: newFeedbackContent,
        rating: newFeedbackRating
      })
      setMessage('反馈已记录')
      setNewFeedbackContent('')
      loadFeedback()
    } catch (e: any) {
      setMessage('提交失败: ' + (e.message || e))
    }
    setLoading('')
  }

  useEffect(loadAll, [])

  const handleGenerate = async () => {
    setLoading('generating')
    setMessage('')
    try {
      const result = await API.generateEvolutionSuggestions()
      setMessage(`生成了 ${result.length} 个新建议`)
      loadAll()
    } catch (e: any) {
      setMessage('生成失败: ' + (e.message || e))
    }
    setLoading('')
  }

  const handleApply = async (id: number) => {
    setLoading('apply-' + id)
    try {
      const result = await API.applyEvolutionSuggestion(id)
      if (result.error) {
        setMessage('应用失败: ' + result.error)
      } else {
        setMessage('已应用: ' + result.name)
        loadAll()
      }
    } catch (e: any) {
      setMessage('应用失败: ' + (e.message || e))
    }
    setLoading('')
  }

  const handleReject = async (id: number) => {
    setLoading('reject-' + id)
    try {
      await API.rejectEvolutionSuggestion(id)
      setMessage('已拒绝')
      loadAll()
    } catch (e: any) {
      setMessage('操作失败')
    }
    setLoading('')
  }

  const handleConsolidate = async () => {
    setConsolidating(true)
    setMessage('')
    try {
      const result = await API.consolidateMemoryFull()
      setMessage('记忆整合完成: 衰减 ' + (result.decay?.decayed_episodic || 0) + ' 条情景 + ' + (result.decay?.decayed_semantic || 0) + ' 条语义, 合并 ' + (result.merged || 0) + ' 条')
      loadMemoryReport()
    } catch (e: any) {
      setMessage('整合失败: ' + (e.message || e))
    }
    setConsolidating(false)
  }

  const handleDecay = async () => {
    try {
      const result = await API.applyImportanceDecay()
      setMessage('重要性衰减: 情景 ' + (result.decayed_episodic || 0) + ' 条, 语义 ' + (result.decayed_semantic || 0) + ' 条')
      loadMemoryReport()
    } catch (e: any) {
      setMessage('衰减失败: ' + (e.message || e))
    }
  }

  const formatTime = (ts: number) => {
    const d = new Date(ts * 1000)
    return d.toLocaleString('zh-CN', { hour: '2-digit', minute: '2-digit' })
  }

  const formatDate = (ts: number) => {
    const d = new Date(ts * 1000)
    return d.toLocaleDateString('zh-CN', { month: 'short', day: 'numeric' })
  }

  return (
    <div className="panel">
      <div className="panel-toolbar">
        <button className={`tab-btn ${subTab === 'stats' ? 'active' : ''}`} onClick={() => setSubTab('stats')}>概览</button>
        <button className={`tab-btn ${subTab === 'patterns' ? 'active' : ''}`} onClick={() => setSubTab('patterns')}>模式</button>
        <button className={`tab-btn ${subTab === 'errors' ? 'active' : ''}`} onClick={() => setSubTab('errors')}>错误</button>
        <button className={`tab-btn ${subTab === 'suggestions' ? 'active' : ''}`} onClick={() => setSubTab('suggestions')}>
          建议 {suggestions.length > 0 ? `(${suggestions.length})` : ''}
        </button>
        <button className={`tab-btn ${subTab === 'error-learning' ? 'active' : ''}`} onClick={() => { setSubTab('error-learning'); loadErrorLearning() }}>错误学习</button>
        <button className={`tab-btn ${subTab === 'memory' ? 'active' : ''}`} onClick={() => { setSubTab('memory'); loadMemoryReport() }}>记忆整合</button>
        <button className={`tab-btn ${subTab === 'performance' ? 'active' : ''}`} onClick={() => { setSubTab('performance'); loadPerformance() }}>性能优化</button>
        <button className={`tab-btn ${subTab === 'scheduler' ? 'active' : ''}`} onClick={() => { setSubTab('scheduler'); loadScheduler() }}>调度器</button>
        <button className={`tab-btn ${subTab === 'reports' ? 'active' : ''}`} onClick={() => { setSubTab('reports'); loadReports() }}>报告</button>
        <button className={`tab-btn ${subTab === 'feedback' ? 'active' : ''}`} onClick={() => { setSubTab('feedback'); loadFeedback() }}>反馈</button>
      </div>

      {message && <div className="msg">{message}</div>}

      {/* Overview */}
      {subTab === 'stats' && (
        <div className="panel-section">
          <div className="stats-grid">
            <div className="stat-card">模式: {stats?.patterns || 0}</div>
            <div className="stat-card">错误: {stats?.error_patterns || 0}</div>
            <div className="stat-card">指标: {stats?.metrics || 0}</div>
            <div className="stat-card">建议: {stats?.suggestions || 0}</div>
            <div className="stat-card highlight">待审批: {stats?.pending || 0}</div>
            <div className="stat-card">已应用: {stats?.applied || 0}</div>
          </div>

          {analysis && (
            <div className="panel-section">
              <h4>最近活动分析 (60分钟)</h4>
              <div className="stats-grid">
                <div className="stat-card">消息: {analysis.messages}</div>
                <div className="stat-card">任务: {analysis.tasks}</div>
                <div className="stat-card">记忆: {analysis.memories}</div>
                <div className="stat-card">错误: {analysis.recent_errors}</div>
              </div>
              {Object.keys(analysis.tool_usage || {}).length > 0 && (
                <div className="panel-section">
                  <h4>工具使用分布</h4>
                  <div className="metrics-list">
                    {Object.entries(analysis.tool_usage).map(([tool, count]) => (
                      <div key={tool} className="metric-item">{tool}: {count}次</div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}

          <button className="btn-primary" onClick={handleGenerate} disabled={loading === 'generating'}>
            {loading === 'generating' ? '生成中...' : '生成技能建议'}
          </button>
        </div>
      )}

      {/* Patterns */}
      {subTab === 'patterns' && (
        <div className="panel-section">
          <h4>使用模式 ({patterns.length})</h4>
          {patterns.length === 0 ? (
            <div className="empty">暂无模式数据，使用应用后会自动记录</div>
          ) : (
            <div className="pattern-list">
              {patterns.map((p: any) => (
                <div key={p.id} className="pattern-item">
                  <div className="pattern-header">
                    <span className="pattern-type">{p.pattern_type}</span>
                    <span className="pattern-freq">{p.frequency}次</span>
                  </div>
                  <div className="pattern-data">
                    {typeof p.pattern_data === 'object'
                      ? JSON.stringify(p.pattern_data).slice(0, 100)
                      : String(p.pattern_data).slice(0, 100)}
                  </div>
                  <div className="pattern-time">最后: {formatTime(p.last_seen)}</div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Errors */}
      {subTab === 'errors' && (
        <div className="panel-section">
          <h4>错误模式 ({errors.length})</h4>
          {errors.length === 0 ? (
            <div className="empty">暂无错误记录</div>
          ) : (
            <div className="error-list">
              {errors.map((e: any) => (
                <div key={e.id} className="error-item">
                  <div className="error-header">
                    <span className="error-type">{e.error_type}</span>
                    <span className="error-freq">{e.frequency}次</span>
                  </div>
                  <div className="error-context">{e.context?.slice(0, 100)}</div>
                  {e.resolution && <div className="error-resolution">方案: {e.resolution}</div>}
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Suggestions */}
      {subTab === 'suggestions' && (
        <div className="panel-section">
          <div className="section-header">
            <h4>技能建议</h4>
            <button className="btn-primary" onClick={handleGenerate} disabled={loading === 'generating'}>
              {loading === 'generating' ? '生成中...' : '重新生成'}
            </button>
          </div>
          {suggestions.length === 0 ? (
            <div className="empty">暂无待审批建议，点击"生成技能建议"开始</div>
          ) : (
            <div className="suggestion-list">
              {suggestions.map((s: any) => (
                <div key={s.id} className="suggestion-item">
                  <div className="suggestion-header">
                    <span className="suggestion-name">{s.name}</span>
                    <span className="suggestion-type">{s.type}</span>
                    <span className="suggestion-freq">{s.frequency}次</span>
                  </div>
                  <div className="suggestion-desc">{s.description}</div>
                  <details className="suggestion-code">
                    <summary>查看代码</summary>
                    <pre><code>{s.code}</code></pre>
                  </details>
                  <div className="suggestion-actions">
                    <button
                      className="btn-primary"
                      onClick={() => handleApply(s.id)}
                      disabled={loading === 'apply-' + s.id}
                    >
                      {loading === 'apply-' + s.id ? '应用中...' : '接受并创建技能'}
                    </button>
                    <button
                      className="btn-danger"
                      onClick={() => handleReject(s.id)}
                      disabled={loading === 'reject-' + s.id}
                    >
                      拒绝
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Error Learning (Day 11) */}
      {subTab === 'error-learning' && (
        <div className="panel-section">
          <div className="section-header">
            <h4>错误学习分析</h4>
            <button className="btn" onClick={loadErrorLearning}>刷新</button>
          </div>

          {errorSummary && (
            <div className="stats-grid">
              <div className="stat-card">错误模式: {errorSummary.total_patterns}</div>
              <div className="stat-card">不同类型: {errorSummary.distinct_types}</div>
              <div className="stat-card">总频率: {errorSummary.total_frequency}</div>
            </div>
          )}

          {errorSummary?.top_errors && errorSummary.top_errors.length > 0 && (
            <div className="panel-section">
              <h4>Top 5 高频错误</h4>
              <div className="metrics-list">
                {errorSummary.top_errors.map((e: any, i: number) => (
                  <div key={i} className="metric-item">
                    <span className="error-type">{e.error_type}</span>
                    <span className="error-freq">{e.total_freq}次</span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {errorAnalyses.length === 0 ? (
            <div className="empty">暂无错误分析数据。使用应用时出现错误后会自动学习。</div>
          ) : (
            <div className="panel-section">
              <h4>深度分析 ({errorAnalyses.length})</h4>
              <div className="error-list">
                {errorAnalyses.map((ea: any, i: number) => (
                  <div key={i} className="error-item">
                    <div className="error-header">
                      <span className="error-type">{ea.error_type}</span>
                      <span className="error-freq">{ea.total_frequency}次</span>
                    </div>
                    <div className="error-context">
                      首次: {formatDate(ea.first_seen)} | 最近: {formatDate(ea.last_seen)}
                    </div>
                    {ea.best_resolution && (
                      <div className="error-resolution">最佳方案: {ea.best_resolution}</div>
                    )}
                    {ea.prevention && (
                      <div className="error-prevention">
                        <strong>预防建议:</strong> {ea.prevention}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {/* Memory Consolidation (Day 11) */}
      {subTab === 'memory' && (
        <div className="panel-section">
          <div className="section-header">
            <h4>记忆整合</h4>
            <div className="btn-group">
              <button className="btn-primary" onClick={handleConsolidate} disabled={consolidating}>
                {consolidating ? '整合中...' : '运行完整整合'}
              </button>
              <button className="btn" onClick={handleDecay}>应用衰减</button>
              <button className="btn" onClick={loadMemoryReport}>刷新</button>
            </div>
          </div>

          {memoryReport && (
            <>
              <div className="stats-grid">
                <div className="stat-card">今日新增情景: {memoryReport.new_today?.episodic || 0}</div>
                <div className="stat-card">今日新增语义: {memoryReport.new_today?.semantic || 0}</div>
                <div className="stat-card">总情景: {memoryReport.total?.episodic || 0}</div>
                <div className="stat-card">总语义: {memoryReport.total?.semantic || 0}</div>
                <div className="stat-card">语义链接: {memoryReport.total?.links || 0}</div>
                <div className="stat-card">高重要性: {memoryReport.high_importance || 0}</div>
              </div>

              <div className="panel-section">
                <h4>活跃度</h4>
                <div className="stats-grid">
                  <div className="stat-card">本周活跃情景: {memoryReport.active_week?.episodic || 0}</div>
                  <div className="stat-card">本周活跃语义: {memoryReport.active_week?.semantic || 0}</div>
                </div>
              </div>

              <div className="panel-section">
                <h4>低价值记忆</h4>
                <div className="stats-grid">
                  <div className="stat-card warning">低重要性情景: {memoryReport.low_value?.episodic || 0}</div>
                  <div className="stat-card warning">低置信度语义: {memoryReport.low_value?.semantic || 0}</div>
                </div>
                {memoryReport.consolidation_needed && (
                  <div className="msg warning">
                    建议运行记忆整合以清理低价值记忆
                  </div>
                )}
              </div>
            </>
          )}

          {!memoryReport && (
            <div className="empty">点击"刷新"加载记忆报告</div>
          )}
        </div>
      )}

      {/* Performance Optimization (Day 11) */}
      {subTab === 'performance' && (
        <div className="panel-section">
          <div className="section-header">
            <h4>性能优化</h4>
            <button className="btn" onClick={loadPerformance}>刷新</button>
          </div>

          {perfSummary && (
            <>
              <div className="stats-grid">
                <div className="stat-card">平均步骤耗时: {perfSummary.avg_step_duration_ms}ms</div>
                <div className="stat-card">最大步骤耗时: {perfSummary.max_step_duration_ms}ms</div>
                <div className="stat-card">总操作数: {perfSummary.total_operations}</div>
                <div className={`stat-card ${perfSummary.success_rate < 80 ? 'warning' : ''}`}>
                  成功率: {perfSummary.success_rate}%
                </div>
              </div>

              {perfSummary.metric_trends && perfSummary.metric_trends.length > 0 && (
                <div className="panel-section">
                  <h4>指标趋势</h4>
                  <div className="metrics-list">
                    {perfSummary.metric_trends.map((m: any, i: number) => (
                      <div key={i} className="metric-item">
                        <span className="metric-name">{m.name}</span>
                        <span>平均: {m.avg_val?.toFixed(2)}</span>
                        <span>最小: {m.min_val?.toFixed(2)}</span>
                        <span>最大: {m.max_val?.toFixed(2)}</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </>
          )}

          {slowOps && slowOps.slow_steps && slowOps.slow_steps.length > 0 && (
            <div className="panel-section">
              <h4>{'慢操作 (> ' + slowOps.threshold_ms + 'ms)'}</h4>
              <div className="error-list">
                {slowOps.slow_steps.map((s: any, i: number) => (
                  <div key={i} className="error-item">
                    <div className="error-header">
                      <span className="error-type">{s.description?.slice(0, 50) || '步骤 ' + s.id}</span>
                      <span className="error-freq">{s.duration_ms}ms</span>
                    </div>
                    <div className="error-context">工具: {s.tool_used || 'N/A'}</div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {optSuggestions.length > 0 && (
            <div className="panel-section">
              <h4>优化建议 ({optSuggestions.length})</h4>
              <div className="suggestion-list">
                {optSuggestions.map((s: any, i: number) => (
                  <div key={i} className={`suggestion-item severity-${s.severity}`}>
                    <div className="suggestion-header">
                      <span className={`severity-tag ${s.severity}`}>{s.severity === 'high' ? '高' : s.severity === 'medium' ? '中' : '低'}</span>
                      <span className="suggestion-name">{s.target}</span>
                      <span className="suggestion-type">{s.type}</span>
                    </div>
                    <div className="suggestion-desc">{s.issue}</div>
                    <div className="error-resolution">建议: {s.suggestion}</div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {!perfSummary && !slowOps && optSuggestions.length === 0 && (
            <div className="empty">暂无性能数据。执行任务后会自动收集性能指标。</div>
          )}
        </div>
      )}

      {/* Evolution Scheduler (Day 12) */}
      {subTab === 'scheduler' && (
        <div className="panel-section">
          <div className="section-header">
            <h4>进化调度器</h4>
            <button className="btn" onClick={loadScheduler}>刷新</button>
          </div>

          {schedulerStatus.length === 0 ? (
            <div className="empty">暂无调度器状态。调度器在应用启动后自动运行。</div>
          ) : (
            <div className="scheduler-list">
              {schedulerStatus.map((task: any, i: number) => (
                <div key={i} className="scheduler-item">
                  <div className="scheduler-header">
                    <span className="scheduler-name">{task.name}</span>
                    <span className={`status-${task.enabled ? 'completed' : 'failed'}`}>
                      {task.enabled ? '已启用' : '已禁用'}
                    </span>
                  </div>
                  <div className="scheduler-meta">
                    <span>间隔: {task.interval}ms</span>
                    <span>上次运行: {task.last_run ? formatTime(task.last_run) : '从未'}</span>
                    <span>运行次数: {task.run_count || 0}</span>
                  </div>
                  {task.last_error && (
                    <div className="error-resolution">上次错误: {task.last_error}</div>
                  )}
                  <div className="scheduler-actions">
                    <button
                      className="btn"
                      onClick={() => handleRunSchedulerTask(task.name)}
                      disabled={loading === 'sched-' + task.name}
                    >
                      {loading === 'sched-' + task.name ? '触发中...' : '立即运行'}
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Evolution Reports (Day 12) */}
      {subTab === 'reports' && (
        <div className="panel-section">
          <div className="section-header">
            <h4>进化报告</h4>
            <div className="btn-group">
              <button className="btn" onClick={() => handleGenerateReport('daily')} disabled={loading === 'report-daily'}>
                {loading === 'report-daily' ? '生成中...' : '生成日报'}
              </button>
              <button className="btn" onClick={() => handleGenerateReport('weekly')} disabled={loading === 'report-weekly'}>
                {loading === 'report-weekly' ? '生成中...' : '生成周报'}
              </button>
              <button className="btn" onClick={() => loadReports()}>刷新</button>
            </div>
          </div>

          {selectedReport && (
            <div className="panel-section">
              <div className="section-header">
                <h4>报告详情</h4>
                <button className="btn" onClick={() => setSelectedReport(null)}>关闭</button>
              </div>
              <div className="report-detail">
                <div className="report-meta">
                  <span>类型: {selectedReport.report_type}</span>
                  <span>生成时间: {formatDate(selectedReport.created_at)}</span>
                  <span>周期: {selectedReport.period_start ? formatDate(selectedReport.period_start) : '-'} ~ {selectedReport.period_end ? formatDate(selectedReport.period_end) : '-'}</span>
                </div>
                <div className="report-content">
                  {typeof selectedReport.content === 'object'
                    ? Object.entries(selectedReport.content).map(([k, v]) => (
                        <div key={k} className="report-field">
                          <strong>{k}:</strong> {typeof v === 'object' ? JSON.stringify(v) : String(v)}
                        </div>
                      ))
                    : <pre>{String(selectedReport.content)}</pre>
                  }
                </div>
              </div>
            </div>
          )}

          {reports.length === 0 ? (
            <div className="empty">暂无报告。点击"生成日报"或"生成周报"创建第一份报告。</div>
          ) : (
            <div className="report-list">
              {reports.map((r: any) => (
                <div key={r.id} className="report-item" onClick={() => handleViewReport(r.id)}>
                  <div className="report-item-header">
                    <span className="report-type-tag">{r.report_type === 'daily' ? '日报' : '周报'}</span>
                    <span className="report-date">{formatDate(r.created_at)}</span>
                  </div>
                  <div className="report-summary">
                    {typeof r.content === 'object'
                      ? Object.keys(r.content).slice(0, 5).join(', ')
                      : String(r.content).slice(0, 100)}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Evolution Feedback (Day 12) */}
      {subTab === 'feedback' && (
        <div className="panel-section">
          <div className="section-header">
            <h4>用户反馈</h4>
            <button className="btn" onClick={() => loadFeedback()}>刷新</button>
          </div>

          {feedbackStats && (
            <div className="stats-grid">
              <div className="stat-card">总反馈: {feedbackStats.total || 0}</div>
              <div className="stat-card">平均评分: {feedbackStats.avg_rating?.toFixed(1) || '-'}</div>
              <div className="stat-card">建议: {feedbackStats.by_type?.suggestion || 0}</div>
              <div className="stat-card">错误: {feedbackStats.by_type?.error || 0}</div>
              <div className="stat-card">功能: {feedbackStats.by_type?.feature || 0}</div>
              <div className="stat-card">其他: {feedbackStats.by_type?.other || 0}</div>
            </div>
          )}

          <div className="panel-section">
            <h4>提交反馈</h4>
            <div className="feedback-form">
              <div className="input-row">
                <select value={newFeedbackType} onChange={e => setNewFeedbackType(e.target.value)} className="input-sm" style={{ width: 120 }}>
                  <option value="suggestion">建议</option>
                  <option value="error">错误</option>
                  <option value="feature">功能</option>
                  <option value="other">其他</option>
                </select>
                <div className="rating-stars">
                  {[1, 2, 3, 4, 5].map(s => (
                    <span key={s} className={`star ${s <= newFeedbackRating ? 'star-active' : ''}`}
                      onClick={() => setNewFeedbackRating(s)}>{s <= newFeedbackRating ? '★' : '☆'}</span>
                  ))}
                </div>
              </div>
              <textarea value={newFeedbackContent} onChange={e => setNewFeedbackContent(e.target.value)}
                placeholder="输入反馈内容..." className="feedback-input" rows={3} />
              <button className="btn-primary" onClick={handleSubmitFeedback} disabled={loading === 'feedback'}>
                {loading === 'feedback' ? '提交中...' : '提交反馈'}
              </button>
            </div>
          </div>

          {feedbackList.length === 0 ? (
            <div className="empty">暂无反馈记录。</div>
          ) : (
            <div className="feedback-list">
              {feedbackList.map((fb: any, i: number) => (
                <div key={i} className="feedback-item">
                  <div className="feedback-header">
                    <span className="feedback-type-tag">{fb.feedback_type}</span>
                    <span className="feedback-rating">{'★'.repeat(fb.rating || 0)}{'☆'.repeat(5 - (fb.rating || 0))}</span>
                    <span className="feedback-time">{formatDate(fb.created_at)}</span>
                  </div>
                  <div className="feedback-content">{fb.content}</div>
                  {fb.applied && <div className="feedback-applied">已应用</div>}
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  )
}

// ========== Settings Panel ==========
function SettingsPanel() {
  const [settings, setSettings] = useState<Record<string, string>>({})
  const [ollamaModels, setOllamaModels] = useState<string[]>([])
  const [ollamaStatus, setOllamaStatus] = useState<'checking' | 'online' | 'offline'>('checking')
  const [editKey, setEditKey] = useState('')
  const [editValue, setEditValue] = useState('')

  useEffect(() => {
    API.getSettings().then(setSettings)
    API.getOllamaModels().then(r => {
      const models = r.models || []
      setOllamaModels(models)
      setOllamaStatus(models.length > 0 ? 'online' : 'offline')
    }).catch(() => setOllamaStatus('offline'))
  }, [])

  const addSetting = async () => {
    if (!editKey.trim()) return
    await API.setSetting(editKey.trim(), editValue)
    setSettings(prev => ({ ...prev, [editKey.trim()]: editValue }))
    setEditKey(''); setEditValue('')
  }

  return (
    <div className="panel">
      <div className="panel-section">
        <h3>模型配置</h3>
        <div className="settings-card">
          <div className="settings-row">
            <span className="settings-label">Ollama 状态</span>
            <span className={`status-${ollamaStatus === 'online' ? 'completed' : 'failed'}`}>
              {ollamaStatus === 'checking' ? '检测中...' : ollamaStatus === 'online' ? '在线' : '离线'}
            </span>
          </div>
          {ollamaModels.length > 0 && (
            <div className="settings-row">
              <span className="settings-label">本地模型 ({ollamaModels.length})</span>
              <div className="model-tags">
                {ollamaModels.map(m => <span key={m} className="tag">{m}</span>)}
              </div>
            </div>
          )}
          {ollamaStatus === 'offline' && (
            <div className="settings-hint">
              Ollama 未运行。下载安装: <code>https://ollama.com</code>，然后运行 <code>ollama pull qwen2.5:7b</code>
            </div>
          )}
        </div>
      </div>

      <div className="panel-section">
        <h3>API 提供商</h3>
        <div className="settings-card">
          <div className="settings-row"><span className="settings-label">DeepSeek</span><span>api.deepseek.com</span></div>
          <div className="settings-row"><span className="settings-label">SiliconFlow</span><span>api.siliconflow.cn</span></div>
          <div className="settings-row"><span className="settings-label">OpenAI</span><span>api.openai.com</span></div>
          <div className="settings-row"><span className="settings-label">Ollama (本地)</span><span>127.0.0.1:11434</span></div>
        </div>
      </div>

      <div className="panel-section">
        <h3>自定义设置</h3>
        <div className="input-row">
          <input value={editKey} onChange={e => setEditKey(e.target.value)}
            placeholder="键" className="input-sm" style={{ width: 150 }} />
          <input value={editValue} onChange={e => setEditValue(e.target.value)}
            placeholder="值" className="input-lg" />
          <button className="btn" onClick={addSetting}>添加</button>
        </div>
        <div className="settings-list">
          {Object.entries(settings).map(([k, v]) => (
            <div key={k} className="settings-row">
              <span className="settings-label">{k}</span>
              <span className="settings-value">{String(v).substring(0, 100)}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}

// ========== App Root ==========
function App() {
  const [tab, setTab] = useState('chat')
  const [backendOk, setBackendOk] = useState(false)

  useEffect(() => {
    API.getBackendStatus().then(setBackendOk)
    const interval = setInterval(() => API.getBackendStatus().then(setBackendOk), 10000)
    return () => clearInterval(interval)
  }, [])

  return (
    <div className="app">
      <header className="app-header">
        <div className="app-title">
          <span className="logo">🦞</span>
          AutoAgentKit Desktop
        </div>
        <div className="app-status">
          <span className={`status-dot ${backendOk ? 'online' : 'offline'}`} />
          {backendOk ? '后端在线' : '后端离线'}
        </div>
      </header>

      <nav className="tab-bar">
        <TabButton label="💬 对话" active={tab === 'chat'} onClick={() => setTab('chat')} />
        <TabButton label="🧠 记忆" active={tab === 'memory'} onClick={() => setTab('memory')} />
        <TabButton label="📚 知识库" active={tab === 'knowledge'} onClick={() => setTab('knowledge')} />
        <TabButton label="🔧 技能" active={tab === 'skills'} onClick={() => setTab('skills')} />
        <TabButton label="📋 任务" active={tab === 'tasks'} onClick={() => setTab('tasks')} />
        <TabButton label="📊 仪表板" active={tab === 'dashboard'} onClick={() => setTab('dashboard')} />
        <TabButton label="🌱 进化" active={tab === 'evolution'} onClick={() => setTab('evolution')} />
        <TabButton label="⚙️ 设置" active={tab === 'settings'} onClick={() => setTab('settings')} />
      </nav>

      <main className="app-main">
        {tab === 'chat' && <ChatPanel />}
        {tab === 'memory' && <MemoryPanel />}
        {tab === 'knowledge' && <KnowledgePanel />}
        {tab === 'skills' && <SkillsPanel />}
        {tab === 'tasks' && <TasksPanel />}
        {tab === 'dashboard' && <DashboardPanel />}
        {tab === 'evolution' && <EvolutionPanel />}
        {tab === 'settings' && <SettingsPanel />}
      </main>
    </div>
  )
}

export default App
