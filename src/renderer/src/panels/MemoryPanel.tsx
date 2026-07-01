import { useState, useEffect, useRef } from 'react'
import { Conversation, Message, MemoryStats, KnowledgeStats, DashboardData, Skill, Task } from '../types'
import { API } from '../api'
export function MemoryPanel() {
  const [stats, setStats] = useState<MemoryStats | null>(null)
  const [query, setQuery] = useState('')
  const [results, setResults] = useState<any>(null)
  const [summary, setSummary] = useState('')
  const [details, setDetails] = useState('')
  const [importance, setImportance] = useState(0.5)
  const [activeTab, setActiveTab] = useState<'search' | 'timeline' | 'episodic' | 'semantic' | 'add' | 'evolution'>('search')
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
  const [evolutionTab, setEvolutionTab] = useState<'log' | 'reviews' | 'cross' | 'conflicts'>('log')
  const [evolutionLog, setEvolutionLog] = useState<any[]>([])
  const [dueReviews, setDueReviews] = useState<any[]>([])
  const [reviewStats, setReviewStats] = useState<any>(null)
  const [crossLinks, setCrossLinks] = useState<any[]>([])
  const [conflicts, setConflicts] = useState<any[]>([])
  const [forgottenMems, setForgottenMems] = useState<any[]>([])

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
    } else if (type === 'semantic') {
      await API.deleteSemanticMemory(id)
      loadSemantic()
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
            {stats.cross_type_links !== undefined && <div className="stat-card">跨类型: {stats.cross_type_links}</div>}
            {stats.evolution_events !== undefined && <div className="stat-card">进化: {stats.evolution_events}</div>}
            {stats.unresolved_conflicts !== undefined && <div className="stat-card" style={{color: stats.unresolved_conflicts > 0 ? 'var(--danger)' : undefined}}>冲突: {stats.unresolved_conflicts}</div>}
          </div>
        )}
      </div>

      <div className="tab-bar-sm">
        <button className={'tab-sm' + (activeTab === 'search' ? ' active' : '')} onClick={() => setActiveTab('search')}>搜索</button>
        <button className={'tab-sm' + (activeTab === 'timeline' ? ' active' : '')} onClick={() => setActiveTab('timeline')}>时间线</button>
        <button className={'tab-sm' + (activeTab === 'episodic' ? ' active' : '')} onClick={() => setActiveTab('episodic')}>情景记忆</button>
        <button className={'tab-sm' + (activeTab === 'semantic' ? ' active' : '')} onClick={() => setActiveTab('semantic')}>语义记忆</button>
        <button className={'tab-sm' + (activeTab === 'add' ? ' active' : '')} onClick={() => setActiveTab('add')}>管理</button>
        <button className={'tab-sm' + (activeTab === 'evolution' ? ' active' : '')} onClick={() => setActiveTab('evolution')}>进化</button>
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

      {activeTab === 'evolution' && (
        <div className="panel-section">
          <div className="tab-bar-sm">
            <button className={'tab-sm' + (evolutionTab === 'log' ? ' active' : '')} onClick={() => { setEvolutionTab('log'); API.getRecentEvolution(20).then(setEvolutionLog) }}>进化日志</button>
            <button className={'tab-sm' + (evolutionTab === 'reviews' ? ' active' : '')} onClick={() => { setEvolutionTab('reviews'); API.getDueReviews(20).then(setDueReviews); API.getReviewStats().then(setReviewStats) }}>复习</button>
            <button className={'tab-sm' + (evolutionTab === 'cross' ? ' active' : '')} onClick={() => { setEvolutionTab('cross'); API.getAllCrossLinks(50).then(setCrossLinks) }}>跨类型链接</button>
            <button className={'tab-sm' + (evolutionTab === 'conflicts' ? ' active' : '')} onClick={() => { setEvolutionTab('conflicts'); API.getConflicts(true, 20).then(setConflicts) }}>冲突</button>
          </div>

          {evolutionTab === 'log' && (
            <>
              <div className="input-row">
                <button className="btn" onClick={async () => {
                  const r = await API.applyDecay(30)
                  const log = await API.getRecentEvolution(20)
                  setEvolutionLog(log)
                }}>执行衰减</button>
                <button className="btn" onClick={async () => {
                  const f = await API.getForgottenMemories(0.2, 20)
                  setForgottenMems(f)
                }}>查找遗忘记忆</button>
              </div>
              {forgottenMems.length > 0 && (
                <div className="forgotten-list">
                  <h4>低重要性记忆 ({forgottenMems.length})</h4>
                  {forgottenMems.map((m, i) => (
                    <div key={i} className="result-item clickable" onClick={() => viewEpisodic(m.id)}>
                      {m.summary} <span className="tag">重要性: {m.importance?.toFixed(3)}</span>
                    </div>
                  ))}
                </div>
              )}
              <h4>进化日志</h4>
              <div className="doc-list">
                {evolutionLog.map((e, i) => (
                  <div key={i} className="doc-item">
                    <div className="doc-title">{e.field}: {e.new_value?.substring(0, 60)}</div>
                    <div className="doc-meta">
                      #{e.memory_id} ({e.memory_type}) | {formatTime(e.created_at)}
                      {e.reason && ` | ${e.reason}`}
                    </div>
                  </div>
                ))}
                {evolutionLog.length === 0 && <div className="empty">暂无进化日志，添加记忆后自动生成</div>}
              </div>
            </>
          )}

          {evolutionTab === 'reviews' && (
            <>
              {reviewStats && (
                <div className="stats-grid">
                  <div className="stat-card">已安排: {reviewStats.total_scheduled}</div>
                  <div className="stat-card">到期: {reviewStats.due_now}</div>
                  <div className="stat-card">平均因子: {reviewStats.avg_ease_factor}</div>
                </div>
              )}
              <h4>到期复习 ({dueReviews.length})</h4>
              <div className="doc-list">
                {dueReviews.map((r, i) => (
                  <div key={i} className="doc-item">
                    <div className="doc-title">
                      {r.content?.summary || r.content?.key || r.content?.name || `#${r.memory_id}`}
                    </div>
                    <div className="doc-meta">
                      间隔: {r.interval_days?.toFixed(1)}天 | 因子: {r.ease_factor?.toFixed(1)}
                    </div>
                    <div className="input-row" style={{marginTop:4}}>
                      <span style={{fontSize:12,color:'var(--fg2)'}}>回忆质量 (0-5):</span>
                      {[0,1,2,3,4,5].map(q => (
                        <button key={q} className="btn-sm" onClick={async () => {
                          await API.performReview(r.memory_id, r.memory_type, q)
                          const due = await API.getDueReviews(20)
                          setDueReviews(due)
                          API.getReviewStats().then(setReviewStats)
                        }}>{q}</button>
                      ))}
                    </div>
                  </div>
                ))}
                {dueReviews.length === 0 && <div className="empty">暂无到期复习</div>}
              </div>
            </>
          )}

          {evolutionTab === 'cross' && (
            <>
              <h4>跨类型链接 ({crossLinks.length})</h4>
              <div className="doc-list">
                {crossLinks.map((l, i) => (
                  <div key={i} className="doc-item">
                    <div className="doc-title">
                      {l.episodic_summary?.substring(0, 40)} ↔ {l.semantic_key}
                    </div>
                    <div className="doc-meta">
                      关系: {l.relation} | 权重: {(l.weight * 100).toFixed(0)}%
                    </div>
                  </div>
                ))}
                {crossLinks.length === 0 && <div className="empty">暂无跨类型链接，添加情景记忆时自动创建</div>}
              </div>
            </>
          )}

          {evolutionTab === 'conflicts' && (
            <>
              <h4>未解决冲突 ({conflicts.length})</h4>
              <div className="doc-list">
                {conflicts.map((c, i) => (
                  <div key={i} className="doc-item">
                    <div className="doc-title">字段: {c.field}</div>
                    <div className="doc-meta">
                      严重度: {(c.severity * 100).toFixed(0)}%
                    </div>
                    <div className="conflict-values" style={{fontSize:13,marginTop:4}}>
                      <div><strong>现有:</strong> {c.value_a?.substring(0, 80)}</div>
                      <div><strong>新值:</strong> {c.value_b?.substring(0, 80)}</div>
                    </div>
                    <div className="input-row" style={{marginTop:4}}>
                      <button className="btn-sm" onClick={async () => {
                        await API.resolveConflict(c.id, 'keep_existing')
                        API.getConflicts(true, 20).then(setConflicts)
                      }}>保留现有</button>
                      <button className="btn-sm" onClick={async () => {
                        await API.resolveConflict(c.id, 'accept_new')
                        API.getConflicts(true, 20).then(setConflicts)
                      }}>接受新值</button>
                      <button className="btn-sm" onClick={async () => {
                        await API.resolveConflict(c.id, 'merge')
                        API.getConflicts(true, 20).then(setConflicts)
                      }}>合并</button>
                    </div>
                  </div>
                ))}
                {conflicts.length === 0 && <div className="empty">暂无未解决冲突</div>}
              </div>
            </>
          )}
        </div>
      )}

    </div>
  )
}

