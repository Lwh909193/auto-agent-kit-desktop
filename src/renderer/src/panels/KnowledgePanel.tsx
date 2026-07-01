import { useState, useEffect, useRef } from 'react'
import { Conversation, Message, MemoryStats, KnowledgeStats, DashboardData, Skill, Task } from '../types'
import { API } from '../api'
export function KnowledgePanel() {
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

