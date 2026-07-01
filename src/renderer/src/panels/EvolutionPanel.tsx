import { useState, useEffect, useRef } from 'react'
import { Conversation, Message, MemoryStats, KnowledgeStats, DashboardData, Skill, Task } from '../types'
import { API } from '../api'
export function EvolutionPanel() {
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

