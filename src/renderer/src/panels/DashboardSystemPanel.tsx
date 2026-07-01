import { useState, useEffect, useRef } from 'react'
import { API } from '../api'

export function DashboardSystemPanel() {
  // ===== 进化详情折叠 =====
  const [evoExpanded, setEvoExpanded] = useState(false)
  // ===== 仪表板数据 =====
  const [data, setData] = useState<any>(null)
  const [loading, setLoading] = useState(true)

  // ===== 系统管理 =====
  const [info, setInfo] = useState<any>(null)
  const [processes, setProcesses] = useState<any[]>([])
  const [procSort, setProcSort] = useState('cpu')
  const [cmdInput, setCmdInput] = useState('')
  const [cmdResult, setCmdResult] = useState<any>(null)
  const [filePath, setFilePath] = useState('')
  const [fileContent, setFileContent] = useState('')
  const [dirPath, setDirPath] = useState('')
  const [dirItems, setDirItems] = useState<any[]>([])

  // ===== 折叠面板 =====
  const [expandedSections, setExpandedSections] = useState<Record<string, boolean>>({
    process: false,
    cmd: false,
    files: false,
  })

  const toggleSection = (key: string) => {
    setExpandedSections(prev => ({ ...prev, [key]: !prev[key] }))
  }

  useEffect(() => {
    loadDashboard()
    loadInfo()
  }, [])

  // ---- 仪表板 ----
  const loadDashboard = () => {
    setLoading(true)
    API.getDashboardFull().then(d => {
      setData(d)
      setLoading(false)
    }).catch(() => setLoading(false))
  }

  // ---- 系统信息 ----
  const loadInfo = async () => {
    try {
      const i = await API.getSystemInfo()
      setInfo(i)
    } catch (e) { console.error(e) }
  }

  // ---- 进程 ----
  const loadProcesses = async () => {
    try {
      const r = await API.listProcesses(procSort, 30)
      setProcesses(r.processes || [])
    } catch (e) { console.error(e) }
  }

  // ---- 命令 ----
  const runCmd = async () => {
    if (!cmdInput.trim()) return
    try {
      const r = await API.execCommand(cmdInput.trim(), 15)
      setCmdResult(r)
    } catch (e) { setCmdResult({ stderr: String(e) }) }
  }

  // ---- 文件 ----
  const loadDir = async () => {
    if (!dirPath.trim()) return
    try {
      const r = await API.listDirectory(dirPath.trim())
      setDirItems(r.items || [])
    } catch (e) { console.error(e) }
  }

  const readFilePath = async (path: string) => {
    try {
      const r = await API.readFile(path)
      setFileContent(r.content || '读取失败')
    } catch (e) { setFileContent(String(e)) }
  }

  if (loading && !data) return <div className="panel"><div className="empty">加载中...</div></div>

  // ===== 进化详情组件 =====
  function EvolutionDetailSection() {
    const [subTab, setSubTab] = useState('stats')
    const [stats, setStats] = useState<any>(null)
    const [patterns, setPatterns] = useState<any[]>([])
    const [errors, setErrors] = useState<any[]>([])
    const [suggestions, setSuggestions] = useState<any[]>([])
    const [analysis, setAnalysis] = useState<any>(null)
    const [loadingEvo, setLoadingEvo] = useState('')
    const [message, setMessage] = useState('')
    const [errorAnalyses, setErrorAnalyses] = useState<any[]>([])
    const [errorSummary, setErrorSummary] = useState<any>(null)
    const [memoryReport, setMemoryReport] = useState<any>(null)
    const [consolidating, setConsolidating] = useState(false)
    const [perfSummary, setPerfSummary] = useState<any>(null)
    const [slowOps, setSlowOps] = useState<any>(null)
    const [optSuggestions, setOptSuggestions] = useState<any[]>([])
    const [schedulerStatus, setSchedulerStatus] = useState<any[]>([])
    const [reports, setReports] = useState<any[]>([])
    const [selectedReport, setSelectedReport] = useState<any>(null)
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
    const loadErrorLearning = () => { API.getErrorAnalysis().then(setErrorAnalyses); API.getErrorSummary().then(setErrorSummary) }
    const loadMemoryReport = () => { API.getMemoryReport().then(setMemoryReport) }
    const loadPerformance = () => {
      API.getPerformanceSummary().then(setPerfSummary)
      API.getSlowOperations(5000).then(setSlowOps)
      API.getOptimizationSuggestions().then(setOptSuggestions)
    }
    const loadScheduler = () => { API.getEvolutionSchedulerStatus().then(setSchedulerStatus) }
    const loadReports = (rt?: string) => { API.getEvolutionReports(rt, 20).then(setReports) }
    const loadFeedback = (ft?: string) => { API.getEvolutionFeedback(ft, 50).then(setFeedbackList); API.getEvolutionFeedbackStats().then(setFeedbackStats) }

    useEffect(loadAll, [])

    const handleGenerate = async () => {
      setLoadingEvo('generating'); setMessage('')
      try { const r = await API.generateEvolutionSuggestions(); setMessage('生成了 ' + r.length + ' 个新建议'); loadAll() }
      catch (e: any) { setMessage('生成失败: ' + (e.message || e)) }
      setLoadingEvo('')
    }
    const handleApply = async (id: number) => {
      setLoadingEvo('apply-' + id)
      try { const r = await API.applyEvolutionSuggestion(id); setMessage(r.error ? '应用失败: ' + r.error : '已应用: ' + r.name); loadAll() }
      catch (e: any) { setMessage('应用失败: ' + (e.message || e)) }
      setLoadingEvo('')
    }
    const handleReject = async (id: number) => {
      setLoadingEvo('reject-' + id)
      try { await API.rejectEvolutionSuggestion(id); setMessage('已拒绝'); loadAll() }
      catch { setMessage('操作失败') }
      setLoadingEvo('')
    }
    const handleConsolidate = async () => {
      setConsolidating(true); setMessage('')
      try {
        const r = await API.consolidateMemoryFull()
        setMessage('整合完成: 衰减 ' + (r.decay?.decayed_episodic || 0) + ' 条情景 + ' + (r.decay?.decayed_semantic || 0) + ' 条语义, 合并 ' + (r.merged || 0) + ' 条')
        loadMemoryReport()
      } catch (e: any) { setMessage('整合失败: ' + (e.message || e)) }
      setConsolidating(false)
    }
    const handleDecay = async () => {
      try { const r = await API.applyImportanceDecay(); setMessage('衰减: 情景 ' + (r.decayed_episodic || 0) + ' 条, 语义 ' + (r.decayed_semantic || 0) + ' 条'); loadMemoryReport() }
      catch (e: any) { setMessage('衰减失败: ' + (e.message || e)) }
    }
    const handleRunSchedulerTask = async (name: string) => {
      setLoadingEvo('sched-' + name)
      try { await API.runSchedulerTask(name); setMessage('已触发: ' + name); loadScheduler() }
      catch (e: any) { setMessage('触发失败: ' + (e.message || e)) }
      setLoadingEvo('')
    }
    const handleGenerateReport = async (rt: string) => {
      setLoadingEvo('report-' + rt)
      try { const r = await API.generateEvolutionReport(rt); setMessage('报告已生成'); loadReports() }
      catch (e: any) { setMessage('生成失败: ' + (e.message || e)) }
      setLoadingEvo('')
    }
    const handleViewReport = async (id: number) => {
      try { setSelectedReport(await API.getEvolutionReport(id)) }
      catch { setMessage('加载报告失败') }
    }
    const handleSubmitFeedback = async () => {
      if (!newFeedbackContent.trim()) return
      setLoadingEvo('feedback')
      try { await API.recordEvolutionFeedback({ feedback_type: newFeedbackType, content: newFeedbackContent, rating: newFeedbackRating }); setMessage('反馈已记录'); setNewFeedbackContent(''); loadFeedback() }
      catch (e: any) { setMessage('提交失败: ' + (e.message || e)) }
      setLoadingEvo('')
    }

    const fmt = (ts: number) => new Date(ts * 1000).toLocaleString('zh-CN', { hour: '2-digit', minute: '2-digit' })
    const fmd = (ts: number) => new Date(ts * 1000).toLocaleDateString('zh-CN', { month: 'short', day: 'numeric' })

    return (
      <div className="evo-detail">
        <div className="system-toolbar" style={{ flexWrap: 'wrap', gap: 4, marginBottom: 8 }}>
          <button className={`tab-btn ${subTab === 'stats' ? 'active' : ''}`} onClick={() => setSubTab('stats')}>概览</button>
          <button className={`tab-btn ${subTab === 'patterns' ? 'active' : ''}`} onClick={() => setSubTab('patterns')}>模式</button>
          <button className={`tab-btn ${subTab === 'errors' ? 'active' : ''}`} onClick={() => setSubTab('errors')}>错误</button>
          <button className={`tab-btn ${subTab === 'suggestions' ? 'active' : ''}`} onClick={() => setSubTab('suggestions')}>建议 {suggestions.length > 0 ? '(' + suggestions.length + ')' : ''}</button>
          <button className={`tab-btn ${subTab === 'error-learning' ? 'active' : ''}`} onClick={() => { setSubTab('error-learning'); loadErrorLearning() }}>错误学习</button>
          <button className={`tab-btn ${subTab === 'memory' ? 'active' : ''}`} onClick={() => { setSubTab('memory'); loadMemoryReport() }}>记忆整合</button>
          <button className={`tab-btn ${subTab === 'performance' ? 'active' : ''}`} onClick={() => { setSubTab('performance'); loadPerformance() }}>性能优化</button>
          <button className={`tab-btn ${subTab === 'scheduler' ? 'active' : ''}`} onClick={() => { setSubTab('scheduler'); loadScheduler() }}>调度器</button>
          <button className={`tab-btn ${subTab === 'reports' ? 'active' : ''}`} onClick={() => { setSubTab('reports'); loadReports() }}>报告</button>
          <button className={`tab-btn ${subTab === 'feedback' ? 'active' : ''}`} onClick={() => { setSubTab('feedback'); loadFeedback() }}>反馈</button>
        </div>

        {message && <div className="msg" style={{ marginBottom: 8 }}>{message}</div>}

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
              <>
                <h4 style={{ marginTop: 12, marginBottom: 8 }}>最近活动分析 (60分钟)</h4>
                <div className="stats-grid">
                  <div className="stat-card">消息: {analysis.messages}</div>
                  <div className="stat-card">任务: {analysis.tasks}</div>
                  <div className="stat-card">记忆: {analysis.memories}</div>
                  <div className="stat-card">错误: {analysis.recent_errors}</div>
                </div>
              </>
            )}
            <button className="btn-primary mt-1" onClick={handleGenerate} disabled={loadingEvo === 'generating'}>
              {loadingEvo === 'generating' ? '生成中...' : '生成技能建议'}
            </button>
          </div>
        )}

        {subTab === 'patterns' && (
          <div className="panel-section">
            <h4>使用模式 ({patterns.length})</h4>
            {patterns.length === 0 ? <div className="empty">暂无模式数据</div> : (
              <div className="pattern-list">
                {patterns.map((p: any) => (
                  <div key={p.id} className="pattern-item">
                    <div className="pattern-header"><span className="pattern-type">{p.pattern_type}</span><span className="pattern-freq">{p.frequency}次</span></div>
                    <div className="pattern-data">{typeof p.pattern_data === 'object' ? JSON.stringify(p.pattern_data).slice(0, 100) : String(p.pattern_data).slice(0, 100)}</div>
                    <div className="pattern-time">最后: {fmt(p.last_seen)}</div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {subTab === 'errors' && (
          <div className="panel-section">
            <h4>错误模式 ({errors.length})</h4>
            {errors.length === 0 ? <div className="empty">暂无错误记录</div> : (
              <div className="error-list">
                {errors.map((e: any) => (
                  <div key={e.id} className="error-item">
                    <div className="error-header"><span className="error-type">{e.error_type}</span><span className="error-freq">{e.frequency}次</span></div>
                    <div className="error-context">{e.context?.slice(0, 100)}</div>
                    {e.resolution && <div className="error-resolution">方案: {e.resolution}</div>}
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {subTab === 'suggestions' && (
          <div className="panel-section">
            <div className="section-header" style={{ marginBottom: 8 }}>
              <h4>技能建议</h4>
              <button className="btn-primary" onClick={handleGenerate} disabled={loadingEvo === 'generating'}>
                {loadingEvo === 'generating' ? '生成中...' : '重新生成'}
              </button>
            </div>
            {suggestions.length === 0 ? <div className="empty">暂无待审批建议</div> : (
              <div className="suggestion-list">
                {suggestions.map((s: any) => (
                  <div key={s.id} className="suggestion-item">
                    <div className="suggestion-header"><span className="suggestion-name">{s.name}</span><span className="suggestion-type">{s.type}</span><span className="suggestion-freq">{s.frequency}次</span></div>
                    <div className="suggestion-desc">{s.description}</div>
                    <details className="suggestion-code"><summary>查看代码</summary><pre><code>{s.code}</code></pre></details>
                    <div className="suggestion-actions">
                      <button className="btn-primary" onClick={() => handleApply(s.id)} disabled={loadingEvo === 'apply-' + s.id}>{loadingEvo === 'apply-' + s.id ? '应用中...' : '接受并创建技能'}</button>
                      <button className="btn-danger" onClick={() => handleReject(s.id)} disabled={loadingEvo === 'reject-' + s.id}>拒绝</button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {subTab === 'error-learning' && (
          <div className="panel-section">
            <div className="section-header" style={{ marginBottom: 8 }}>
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
            {errorSummary?.top_errors?.length > 0 && (
              <div className="panel-section">
                <h4>Top 5 高频错误</h4>
                <div className="metrics-list">
                  {errorSummary.top_errors.map((e: any, i: number) => (
                    <div key={i} className="metric-item"><span className="error-type">{e.error_type}</span><span className="error-freq">{e.total_freq}次</span></div>
                  ))}
                </div>
              </div>
            )}
            {errorAnalyses.length === 0 ? <div className="empty">暂无错误分析数据</div> : (
              <div className="panel-section">
                <h4>深度分析 ({errorAnalyses.length})</h4>
                <div className="error-list">
                  {errorAnalyses.map((ea: any, i: number) => (
                    <div key={i} className="error-item">
                      <div className="error-header"><span className="error-type">{ea.error_type}</span><span className="error-freq">{ea.total_frequency}次</span></div>
                      <div className="error-context">首次: {fmd(ea.first_seen)} | 最近: {fmd(ea.last_seen)}</div>
                      {ea.best_resolution && <div className="error-resolution">最佳方案: {ea.best_resolution}</div>}
                      {ea.prevention && <div className="error-prevention"><strong>预防建议:</strong> {ea.prevention}</div>}
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}

        {subTab === 'memory' && (
          <div className="panel-section">
            <div className="section-header" style={{ marginBottom: 8 }}>
              <h4>记忆整合</h4>
              <div className="btn-group">
                <button className="btn-primary" onClick={handleConsolidate} disabled={consolidating}>{consolidating ? '整合中...' : '运行完整整合'}</button>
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
                  {memoryReport.consolidation_needed && <div className="msg warning">建议运行记忆整合以清理低价值记忆</div>}
                </div>
              </>
            )}
            {!memoryReport && <div className="empty">点击刷新加载记忆报告</div>}
          </div>
        )}

        {subTab === 'performance' && (
          <div className="panel-section">
            <div className="section-header" style={{ marginBottom: 8 }}>
              <h4>性能优化</h4>
              <button className="btn" onClick={loadPerformance}>刷新</button>
            </div>
            {perfSummary && (
              <>
                <div className="stats-grid">
                  <div className="stat-card">平均步骤耗时: {perfSummary.avg_step_duration_ms}ms</div>
                  <div className="stat-card">最大步骤耗时: {perfSummary.max_step_duration_ms}ms</div>
                  <div className="stat-card">总操作数: {perfSummary.total_operations}</div>
                  <div className={'stat-card ' + (perfSummary.success_rate < 80 ? 'warning' : '')}>成功率: {perfSummary.success_rate}%</div>
                </div>
                {perfSummary.metric_trends?.length > 0 && (
                  <div className="panel-section">
                    <h4>指标趋势</h4>
                    <div className="metrics-list">
                      {perfSummary.metric_trends.map((m: any, i: number) => (
                        <div key={i} className="metric-item"><span className="metric-name">{m.name}</span><span>平均: {m.avg_val?.toFixed(2)}</span><span>最小: {m.min_val?.toFixed(2)}</span><span>最大: {m.max_val?.toFixed(2)}</span></div>
                      ))}
                    </div>
                  </div>
                )}
              </>
            )}
            {slowOps?.slow_steps?.length > 0 && (
              <div className="panel-section">
                <h4>{'慢操作 (> ' + slowOps.threshold_ms + 'ms)'}</h4>
                <div className="error-list">
                  {slowOps.slow_steps.map((s: any, i: number) => (
                    <div key={i} className="error-item">
                      <div className="error-header"><span className="error-type">{s.description?.slice(0, 50) || '步骤 ' + s.id}</span><span className="error-freq">{s.duration_ms}ms</span></div>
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
                    <div key={i} className={'suggestion-item severity-' + s.severity}>
                      <div className="suggestion-header"><span className={'severity-tag ' + s.severity}>{s.severity === 'high' ? '高' : s.severity === 'medium' ? '中' : '低'}</span><span className="suggestion-name">{s.target}</span><span className="suggestion-type">{s.type}</span></div>
                      <div className="suggestion-desc">{s.issue}</div>
                      <div className="error-resolution">建议: {s.suggestion}</div>
                    </div>
                  ))}
                </div>
              </div>
            )}
            {!perfSummary && !slowOps && optSuggestions.length === 0 && <div className="empty">暂无性能数据</div>}
          </div>
        )}

        {subTab === 'scheduler' && (
          <div className="panel-section">
            <div className="section-header" style={{ marginBottom: 8 }}>
              <h4>进化调度器</h4>
              <button className="btn" onClick={loadScheduler}>刷新</button>
            </div>
            {schedulerStatus.length === 0 ? <div className="empty">暂无调度器状态</div> : (
              <div className="scheduler-list">
                {schedulerStatus.map((task: any, i: number) => (
                  <div key={i} className="scheduler-item">
                    <div className="scheduler-header"><span className="scheduler-name">{task.name}</span><span className={'status-' + (task.enabled ? 'completed' : 'failed')}>{task.enabled ? '已启用' : '已禁用'}</span></div>
                    <div className="scheduler-meta"><span>间隔: {task.interval}ms</span><span>上次运行: {task.last_run ? fmt(task.last_run) : '从未'}</span><span>运行次数: {task.run_count || 0}</span></div>
                    {task.last_error && <div className="error-resolution">上次错误: {task.last_error}</div>}
                    <div className="scheduler-actions">
                      <button className="btn" onClick={() => handleRunSchedulerTask(task.name)} disabled={loadingEvo === 'sched-' + task.name}>
                        {loadingEvo === 'sched-' + task.name ? '触发中...' : '立即运行'}
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {subTab === 'reports' && (
          <div className="panel-section">
            <div className="section-header" style={{ marginBottom: 8 }}>
              <h4>进化报告</h4>
              <div className="btn-group">
                <button className="btn" onClick={() => handleGenerateReport('daily')} disabled={loadingEvo === 'report-daily'}>{loadingEvo === 'report-daily' ? '生成中...' : '生成日报'}</button>
                <button className="btn" onClick={() => handleGenerateReport('weekly')} disabled={loadingEvo === 'report-weekly'}>{loadingEvo === 'report-weekly' ? '生成中...' : '生成周报'}</button>
                <button className="btn" onClick={() => loadReports()}>刷新</button>
              </div>
            </div>
            {selectedReport && (
              <div className="panel-section">
                <div className="section-header" style={{ marginBottom: 8 }}><h4>报告详情</h4><button className="btn" onClick={() => setSelectedReport(null)}>关闭</button></div>
                <div className="report-detail">
                  <div className="report-meta"><span>类型: {selectedReport.report_type}</span><span>生成时间: {fmd(selectedReport.created_at)}</span></div>
                  <div className="report-content">
                    {typeof selectedReport.content === 'object'
                      ? Object.entries(selectedReport.content).map(([k, v]: [string, any]) => <div key={k} className="report-field"><strong>{k}:</strong> {typeof v === 'object' ? JSON.stringify(v) : String(v)}</div>)
                      : <pre>{String(selectedReport.content)}</pre>}
                  </div>
                </div>
              </div>
            )}
            {reports.length === 0 ? <div className="empty">暂无报告</div> : (
              <div className="report-list">
                {reports.map((r: any) => (
                  <div key={r.id} className="report-item" onClick={() => handleViewReport(r.id)}>
                    <div className="report-item-header"><span className="report-type-tag">{r.report_type === 'daily' ? '日报' : '周报'}</span><span className="report-date">{fmd(r.created_at)}</span></div>
                    <div className="report-summary">{typeof r.content === 'object' ? Object.keys(r.content).slice(0, 5).join(', ') : String(r.content).slice(0, 100)}</div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {subTab === 'feedback' && (
          <div className="panel-section">
            <div className="section-header" style={{ marginBottom: 8 }}>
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
                    <option value="suggestion">建议</option><option value="error">错误</option><option value="feature">功能</option><option value="other">其他</option>
                  </select>
                  <div className="rating-stars">
                    {[1, 2, 3, 4, 5].map(s => (
                      <span key={s} className={'star ' + (s <= newFeedbackRating ? 'star-active' : '')} onClick={() => setNewFeedbackRating(s)}>{s <= newFeedbackRating ? '★' : '☆'}</span>
                    ))}
                  </div>
                </div>
                <textarea value={newFeedbackContent} onChange={e => setNewFeedbackContent(e.target.value)} placeholder="输入反馈内容..." className="feedback-input" rows={3} />
                <button className="btn-primary" onClick={handleSubmitFeedback} disabled={loadingEvo === 'feedback'}>
                  {loadingEvo === 'feedback' ? '提交中...' : '提交反馈'}
                </button>
              </div>
            </div>
            {feedbackList.length === 0 ? <div className="empty">暂无反馈记录</div> : (
              <div className="feedback-list">
                {feedbackList.map((fb: any, i: number) => (
                  <div key={i} className="feedback-item">
                    <div className="feedback-header"><span className="feedback-type-tag">{fb.feedback_type}</span><span className="feedback-rating">{'★'.repeat(fb.rating || 0)}{'☆'.repeat(5 - (fb.rating || 0))}</span><span className="feedback-time">{fmd(fb.created_at)}</span></div>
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

  const mem = data?.memory || {}
  const kn = data?.knowledge || {}
  const evo = data?.evolution || {}
  const sys = data?.system || {}
  const dash = data?.dashboard || {}
  const recent = data?.recent_activity || []

  const successPct = ((dash.success_rate || 0) * 100).toFixed(0)
  const successClass = Number(successPct) >= 90 ? 'ov-stat--ok' : Number(successPct) >= 70 ? 'ov-stat--warn' : 'ov-stat--danger'

  return (
    <div className="panel ov-panel">

      {/* ===== 1. 概览仪表 ===== */}
      <div className="ov-topbar">
        <div className="ov-stat-pill"><span className="ov-stat-icon">📋</span><span className="ov-stat-label">今日任务</span><strong className="ov-stat-value">{dash.tasks_today || 0}</strong></div>
        <div className="ov-stat-pill"><span className="ov-stat-icon">💬</span><span className="ov-stat-label">今日消息</span><strong className="ov-stat-value">{dash.messages_today || 0}</strong></div>
        <div className="ov-stat-pill"><span className="ov-stat-icon">🧠</span><span className="ov-stat-label">今日记忆</span><strong className="ov-stat-value">{dash.memories_today || 0}</strong></div>
        <div className={`ov-stat-pill ${successClass}`}><span className="ov-stat-icon">✅</span><span className="ov-stat-label">成功率</span><strong className="ov-stat-value">{successPct}%</strong></div>
        <div className="ov-stat-pill"><span className="ov-stat-icon">🔧</span><span className="ov-stat-label">技能使用</span><strong className="ov-stat-value">{dash.skill_usage || 0}</strong></div>
      </div>

      {/* ===== 2. 智能体状态 ===== */}
      <div className="ov-grid">
        {/* 记忆系统 */}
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

        {/* 知识库 */}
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

        {/* 进化系统 */}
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
      </div>

      {/* ===== 3. 进化详情（折叠） ===== */}
      <div className="panel-section">
        <div className="panel-section-header" onClick={() => setEvoExpanded(!evoExpanded)} style={{ cursor: 'pointer' }}>
          <h3>🌱 进化详情</h3>
          <span className="collapse-arrow">{evoExpanded ? '▼' : '▶'}</span>
        </div>
        {evoExpanded && <EvolutionDetailSection />}
      </div>

      {/* ===== 4. 系统监控 ===== */}
      <div className="panel-section">
        <div className="panel-section-header">
          <h3>🖥️ 系统监控</h3>
          <button className="btn-xs" onClick={() => { loadInfo(); loadDashboard() }}>🔄 刷新</button>
        </div>

        {/* 仪表图 */}
        <div className="ov-sys-gauges" style={{ marginBottom: 16 }}>
          <div className="ov-gauge">
            <span className="ov-gauge-label">CPU</span>
            <div className="ov-gauge-track">
              <div className="ov-gauge-fill" style={{
                width: (sys.cpu_percent || info?.cpu_percent || 0) + '%',
                background: (sys.cpu_percent || info?.cpu_percent || 0) > 80 ? 'var(--danger)' : (sys.cpu_percent || info?.cpu_percent || 0) > 50 ? '#f0a030' : 'var(--accent)'
              }}></div>
            </div>
            <span className="ov-gauge-val">{(sys.cpu_percent || info?.cpu_percent || 0).toFixed(0)}%</span>
          </div>
          <div className="ov-gauge">
            <span className="ov-gauge-label">内存</span>
            <div className="ov-gauge-track">
              <div className="ov-gauge-fill" style={{
                width: (sys.memory_percent || info?.memory_percent || 0) + '%',
                background: (sys.memory_percent || info?.memory_percent || 0) > 80 ? 'var(--danger)' : (sys.memory_percent || info?.memory_percent || 0) > 50 ? '#f0a030' : '#4fc3f7'
              }}></div>
            </div>
            <span className="ov-gauge-val">{(sys.memory_percent || info?.memory_percent || 0).toFixed(0)}%</span>
          </div>
          <div className="ov-gauge">
            <span className="ov-gauge-label">磁盘</span>
            <div className="ov-gauge-track">
              <div className="ov-gauge-fill" style={{
                width: (sys.disk_percent || info?.disk_percent || 0) + '%',
                background: (sys.disk_percent || info?.disk_percent || 0) > 80 ? 'var(--danger)' : (sys.disk_percent || info?.disk_percent || 0) > 50 ? '#f0a030' : '#81c784'
              }}></div>
            </div>
            <span className="ov-gauge-val">{(sys.disk_percent || info?.disk_percent || 0).toFixed(0)}%</span>
          </div>
        </div>

        {/* 详细信息 */}
        {info && (
          <div className="info-grid" style={{ marginTop: 0 }}>
            <div className="info-card">
              <div className="info-label">操作系统</div>
              <div className="info-value">{info.os} {info.os_version}</div>
            </div>
            <div className="info-card">
              <div className="info-label">主机名</div>
              <div className="info-value">{info.hostname}</div>
            </div>
            <div className="info-card">
              <div className="info-label">CPU</div>
              <div className="info-value">{info.cpu_count} 核</div>
            </div>
            <div className="info-card">
              <div className="info-label">内存</div>
              <div className="info-value">{info.memory_used_mb}MB / {info.memory_total_mb}MB</div>
            </div>
            <div className="info-card">
              <div className="info-label">磁盘</div>
              <div className="info-value">{info.disk_used_gb}GB / {info.disk_total_gb}GB</div>
            </div>
            <div className="info-card">
              <div className="info-label">运行时间</div>
              <div className="info-value">{info.uptime_hours} 小时</div>
            </div>
            <div className="info-card">
              <div className="info-label">Python</div>
              <div className="info-value">{info.python_version}</div>
            </div>
            <div className="info-card">
              <div className="info-label">架构</div>
              <div className="info-value">{info.architecture}</div>
            </div>
          </div>
        )}
      </div>

      {/* ===== 4. 系统管理 ===== */}

      {/* 进程管理 */}
      <div className="panel-section">
        <div className="panel-section-header" onClick={() => toggleSection('process')} style={{ cursor: 'pointer' }}>
          <h3>🔧 进程管理</h3>
          <span className="collapse-arrow">{expandedSections.process ? '▼' : '▶'}</span>
        </div>
        {expandedSections.process && (
          <>
            <div className="process-toolbar" style={{ display: 'flex', gap: 8, marginBottom: 8 }}>
              <select value={procSort} onChange={e => { setProcSort(e.target.value); loadProcesses() }} className="select-sm">
                <option value="cpu">按 CPU 排序</option>
                <option value="memory">按内存排序</option>
                <option value="name">按名称排序</option>
              </select>
              <button className="btn-sm" onClick={loadProcesses}>刷新</button>
            </div>
            <div className="process-list" style={{ maxHeight: 300, overflowY: 'auto' }}>
              {processes.map((p: any) => (
                <div key={p.pid} className="process-item" style={{ display: 'flex', gap: 8, alignItems: 'center', padding: '4px 0', borderBottom: '1px solid var(--border)', fontSize: 13 }}>
                  <span className="proc-name" style={{ flex: 1, fontWeight: 500 }}>{p.name}</span>
                  <span className="proc-pid" style={{ color: 'var(--fg2)', minWidth: 60 }}>PID: {p.pid}</span>
                  <span className="proc-cpu" style={{ color: 'var(--fg2)', minWidth: 60 }}>CPU: {p.cpu_percent}%</span>
                  <span className="proc-mem" style={{ color: 'var(--fg2)', minWidth: 60 }}>MEM: {p.memory_percent}%</span>
                  <span className="proc-status" style={{ color: 'var(--fg2)', minWidth: 50 }}>{p.status}</span>
                  <button className="btn-xs danger" onClick={async () => {
                    await API.processAction(p.pid, 'kill')
                    loadProcesses()
                  }}>结束</button>
                </div>
              ))}
              {processes.length === 0 && <div className="empty-state">点击刷新加载进程数据</div>}
            </div>
          </>
        )}
      </div>

      {/* 命令执行 */}
      <div className="panel-section">
        <div className="panel-section-header" onClick={() => toggleSection('cmd')} style={{ cursor: 'pointer' }}>
          <h3>⚡ 命令执行</h3>
          <span className="collapse-arrow">{expandedSections.cmd ? '▼' : '▶'}</span>
        </div>
        {expandedSections.cmd && (
          <>
            <div className="cmd-input-row" style={{ display: 'flex', gap: 8 }}>
              <input value={cmdInput} onChange={e => setCmdInput(e.target.value)}
                placeholder="输入命令..." className="input-lg" style={{ flex: 1 }}
                onKeyDown={e => e.key === 'Enter' && runCmd()} />
              <button className="btn" onClick={runCmd}>执行</button>
            </div>
            {cmdResult && (
              <div className="cmd-result" style={{ marginTop: 8 }}>
                <div className="cmd-status">返回码: {cmdResult.returncode} {cmdResult.success ? '✅' : '❌'}</div>
                {cmdResult.stdout && <pre className="cmd-output" style={{ background: 'var(--bg2)', padding: 8, borderRadius: 6, fontSize: 12, maxHeight: 300, overflow: 'auto' }}>{cmdResult.stdout}</pre>}
                {cmdResult.stderr && <pre className="cmd-error" style={{ background: 'var(--bg2)', padding: 8, borderRadius: 6, fontSize: 12, maxHeight: 300, overflow: 'auto', color: 'var(--danger)' }}>{cmdResult.stderr}</pre>}
              </div>
            )}
          </>
        )}
      </div>

      {/* 文件管理 */}
      <div className="panel-section">
        <div className="panel-section-header" onClick={() => toggleSection('files')} style={{ cursor: 'pointer' }}>
          <h3>📁 文件管理</h3>
          <span className="collapse-arrow">{expandedSections.files ? '▼' : '▶'}</span>
        </div>
        {expandedSections.files && (
          <>
            <div className="file-browse-row" style={{ display: 'flex', gap: 8 }}>
              <input value={dirPath} onChange={e => setDirPath(e.target.value)}
                placeholder="目录路径..." className="input-lg" style={{ flex: 1 }}
                onKeyDown={e => e.key === 'Enter' && loadDir()} />
              <button className="btn" onClick={loadDir}>浏览</button>
            </div>
            <div className="file-list" style={{ maxHeight: 300, overflowY: 'auto', marginTop: 8 }}>
              {dirItems.map((item: any) => (
                <div key={item.path} className="file-item" style={{ display: 'flex', gap: 8, alignItems: 'center', padding: '4px 0', borderBottom: '1px solid var(--border)', fontSize: 13, cursor: 'pointer' }}
                  onClick={() => {
                    if (item.is_dir) {
                      setDirPath(item.path)
                      loadDir()
                    } else {
                      readFilePath(item.path)
                    }
                  }}>
                  <span className="file-icon">{item.is_dir ? '📁' : '📄'}</span>
                  <span className="file-name" style={{ flex: 1 }}>{item.name}</span>
                  <span className="file-size" style={{ color: 'var(--fg2)' }}>{item.is_dir ? '' : `${(item.size / 1024).toFixed(1)}KB`}</span>
                </div>
              ))}
              {dirItems.length === 0 && <div className="empty-state">输入路径浏览</div>}
            </div>
            {fileContent && (
              <div className="file-preview" style={{ marginTop: 8 }}>
                <div className="file-preview-header" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 4 }}>
                  <span style={{ fontWeight: 500 }}>文件预览</span>
                  <button className="btn-xs" onClick={() => setFileContent('')}>关闭</button>
                </div>
                <pre className="file-content" style={{ background: 'var(--bg2)', padding: 8, borderRadius: 6, fontSize: 12, maxHeight: 400, overflow: 'auto', whiteSpace: 'pre-wrap' }}>{fileContent}</pre>
              </div>
            )}
          </>
        )}
      </div>

      {/* ===== 5. 最近活动 ===== */}
      {recent.length > 0 && (
        <div className="panel-section">
          <div className="panel-section-header">
            <h3>📜 最近活动</h3>
          </div>
          <div className="ov-activity-list">
            {recent.slice(0, 15).map((ev: any, i: number) => (
              <div key={i} className="ov-activity-item" style={{ display: 'flex', gap: 8, padding: '4px 0', borderBottom: '1px solid var(--border)', fontSize: 13 }}>
                <span className="ov-activity-type" style={{ fontWeight: 500, minWidth: 80 }}>{ev.type}</span>
                <span className="ov-activity-desc" style={{ flex: 1, color: 'var(--fg2)' }}>{ev.description || ''}</span>
                <span className="ov-activity-time" style={{ color: 'var(--fg3)', minWidth: 80, textAlign: 'right' }}>{ev.time || ''}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
