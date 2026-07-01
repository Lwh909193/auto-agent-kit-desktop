import { useState, useEffect, useRef } from 'react'
import { Conversation, Message, MemoryStats, KnowledgeStats, DashboardData, Skill, Task } from '../types'
import { API } from '../api'
export function LocalModelsPanel() {
  const [models, setModels] = useState<any[]>([])
  const [running, setRunning] = useState<any[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [pullName, setPullName] = useState('')
  const [pulling, setPulling] = useState(false)
  const [pullMsg, setPullMsg] = useState('')

  // 嵌入 LLM 状态
  const [ggufModels, setGgufModels] = useState<any[]>([])
  const [loadedModels, setLoadedModels] = useState<any[]>([])
  const [ggufLoading, setGgufLoading] = useState(false)
  const [ggufError, setGgufError] = useState('')
  const [modelsDir, setModelsDir] = useState('')

  // 一键下载
  const [recommendedModels, setRecommendedModels] = useState<any[]>([])
  const [downloadProgress, setDownloadProgress] = useState<Record<string, any>>({})

  const loadModels = async () => {
    setLoading(true)
    setError('')
    try {
      const [m, r] = await Promise.all([
        API.get('/api/local-models/list'),
        API.get('/api/local-models/running'),
      ])
      setModels(m?.models || [])
      setRunning(r?.models || [])
    } catch (e: any) {
      setError('无法连接 Ollama 服务：' + (e.message || '未知错误'))
    }
    setLoading(false)
  }

  const loadGgufModels = async () => {
    setGgufLoading(true)
    setGgufError('')
    try {
      const [avail, status, dirInfo] = await Promise.all([
        API.get('/api/local-llm/models'),
        API.get('/api/local-llm/status'),
        API.get('/api/local-llm/models-dir'),
      ])
      setGgufModels(avail?.models || [])
      const st = status || {}
      if (st.running && st.model_path) {
        setLoadedModels([{
          path: st.model_path,
          filename: st.model_filename,
          port: st.port,
          uptime: st.uptime_seconds,
          config: st.config || {},
        }])
      } else {
        setLoadedModels([])
      }
      setModelsDir(dirInfo?.path || '')
    } catch (e: any) {
      setGgufError('本地推理引擎未就绪：' + (e.message || '未知错误'))
    }
    setGgufLoading(false)
  }

  // 加载推荐模型列表
  const loadRecommendedModels = async () => {
    try {
      const res = await API.get('/api/local-llm/recommended-models')
      setRecommendedModels(res?.models || [])
    } catch (e) {
      // 忽略
    }
  }

  // 轮询下载进度
  const pollDownloadProgress = (modelName: string) => {
    const interval = setInterval(async () => {
      try {
        const res = await API.get('/api/local-llm/download-progress/' + encodeURIComponent(modelName))
        if (res) {
          setDownloadProgress(prev => ({ ...prev, [modelName]: res }))
          if (res.done) {
            clearInterval(interval)
            loadGgufModels() // 刷新模型列表
          }
        }
      } catch (e) {
        clearInterval(interval)
      }
    }, 1000)
  }

  // 开始下载
  const handleDownloadModel = async (modelName: string) => {
    try {
      const res = await API.post('/api/local-llm/download-model', { model_name: modelName })
      if (res?.status === 'started') {
        pollDownloadProgress(modelName)
      } else if (res?.status === 'already_exists') {
        alert('模型已存在')
        loadGgufModels()
      }
    } catch (e: any) {
      alert('下载失败：' + (e.message || '未知错误'))
    }
  }

  useEffect(() => {
    loadModels()
    loadGgufModels()
    loadRecommendedModels()
  }, [])

  const handlePull = async () => {
    if (!pullName.trim()) return
    setPulling(true)
    setPullMsg('正在拉取 ' + pullName + '...')
    try {
      const result = await API.post('/api/local-models/pull', { name: pullName.trim() })
      setPullMsg('✅ ' + (result.status || '拉取完成'))
      setPullName('')
      loadModels()
    } catch (e: any) {
      setPullMsg('❌ 拉取失败：' + (e.message || '未知错误'))
    }
    setPulling(false)
  }

  const handleDelete = async (name: string) => {
    if (!confirm('确定删除模型 ' + name + '？')) return
    try {
      await API.del('/api/local-models/' + encodeURIComponent(name))
      loadModels()
    } catch (e: any) {
      alert('删除失败：' + (e.message || '未知错误'))
    }
  }

  const handleLoadGguf = async (path: string) => {
    try {
      await API.post('/api/local-llm/load', { model_path: path })
      loadGgufModels()
    } catch (e: any) {
      alert('加载失败：' + (e.message || '未知错误'))
    }
  }

  const handleUnloadGguf = async () => {
    try {
      await API.post('/api/local-llm/unload', {})
      loadGgufModels()
    } catch (e: any) {
      alert('卸载失败：' + (e.message || '未知错误'))
    }
  }

  const formatSize = (bytes: number) => {
    if (bytes < 1024) return bytes + ' B'
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
    if (bytes < 1024 * 1024 * 1024) return (bytes / 1024 / 1024).toFixed(1) + ' MB'
    return (bytes / 1024 / 1024 / 1024).toFixed(2) + ' GB'
  }

  return (
    <div className="panel">
      <div className="panel-header">
        <h2>🤖 本地模型管理</h2>
        <button className="btn-sm" onClick={() => { loadModels(); loadGgufModels() }} disabled={loading || ggufLoading}>
          {loading || ggufLoading ? '加载中...' : '🔄 刷新'}
        </button>
      </div>

      {/* ===== 嵌入 LLM（llama-cpp-python） ===== */}
      <div className="panel-section">
        <div className="panel-section-header">
          <h3>🧠 嵌入推理引擎（llama-server）</h3>
          <span className="badge badge-green">子进程嵌入</span>
        </div>

        {ggufError && <div className="panel-error">{ggufError}</div>}

        {modelsDir && (
          <div className="panel-hint">
            模型目录：<code>{modelsDir}</code>
            <span className="ml-1">（放入 .gguf 文件即可使用）</span>
          </div>
        )}

        {/* 已加载的模型 */}
        {loadedModels.length > 0 && (
          <div className="mb-2">
            <h4>▶️ 已加载 ({loadedModels.length})</h4>
            <div className="model-list">
              {loadedModels.map((m, i) => (
                <div key={i} className="model-card running">
                  <div className="model-card-header">
                    <span className="model-name">{m.filename}</span>
                    <button className="btn-xs btn-danger" onClick={handleUnloadGguf}>
                      停止
                    </button>
                  </div>
                  <div className="model-card-details">
                    <span>端口: {m.port}</span>
                    <span>运行: {m.uptime ? Math.floor(m.uptime / 60) + '分钟' : '-'}</span>
                    <span>上下文: {m.config?.n_ctx || 2048}</span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* 一键下载推荐模型 */}
        {recommendedModels.length > 0 && (
          <div className="mb-2">
            <h4>⬇️ 一键下载推荐模型</h4>
            <div className="model-list">
              {recommendedModels.map((m, i) => {
                const prog = downloadProgress[m.name]
                const isDownloading = prog && !prog.done
                const isDone = prog?.done && !prog?.error
                const isError = prog?.error
                return (
                  <div key={i} className="model-card">
                    <div className="model-card-header">
                      <span className="model-name">{m.name}</span>
                      <button
                        className={`btn-xs ${isDownloading ? '' : 'btn-primary'}`}
                        onClick={() => handleDownloadModel(m.name)}
                        disabled={isDownloading || isDone}
                      >
                        {isDownloading ? '下载中...' : isDone ? '✅ 已下载' : '下载'}
                      </button>
                    </div>
                    <div className="model-card-details">
                      <span>{m.size_mb >= 1000 ? (m.size_mb / 1000).toFixed(1) + ' GB' : m.size_mb + ' MB'}</span>
                      <span>{m.description}</span>
                    </div>
                    {isDownloading && (
                      <div className="download-progress">
                        <div className="progress-bar">
                          <div className="progress-fill" style={{ width: (prog?.pct || 0) + '%' }}></div>
                        </div>
                        <span className="progress-text">
                          {prog?.pct || 0}% ({((prog?.downloaded || 0) / 1024 / 1024).toFixed(1)}MB / {((prog?.total || 0) / 1024 / 1024).toFixed(1)}MB)
                        </span>
                      </div>
                    )}
                    {isError && <div className="panel-error">下载失败: {prog.error}</div>}
                  </div>
                )
              })}
            </div>
          </div>
        )}

        {/* 可用的 GGUF 文件 */}
        <h4>📁 可用模型文件 ({ggufModels.length})</h4>
        {ggufModels.length === 0 && !ggufLoading && (
          <div className="empty">
            暂无 GGUF 模型文件。下载 .gguf 文件放入上方目录后刷新。
            <div className="mt-1 panel-hint">
              推荐：<a href="#" onClick={(e) => { e.preventDefault(); window.open('https://huggingface.co/models?search=gguf') }}>HuggingFace GGUF 模型</a>
              ｜需要 <code>llama-server.exe</code> 放在 <code>backend/bin/</code> 目录
            </div>
          </div>
        )}
        <div className="model-list">
          {ggufModels.map((m, i) => {
            const isLoaded = loadedModels.some((lm: any) => lm.path === m.path)
            return (
              <div key={i} className={`model-card ${isLoaded ? 'running' : ''}`}>
                <div className="model-card-header">
                  <span className="model-name">{m.filename}</span>
                  <div className="panel-actions">
                    {isLoaded ? (
                      <button className="btn-xs" onClick={() => handleUnloadGguf(m.path)}>卸载</button>
                    ) : (
                      <button className="btn-xs btn-primary" onClick={() => handleLoadGguf(m.path)}>加载</button>
                    )}
                  </div>
                </div>
                <div className="model-card-details">
                  <span>{m.size_gb} GB</span>
                  <span>{m.relative_path}</span>
                </div>
              </div>
            )
          })}
        </div>
      </div>

      {/* ===== Ollama 管理 ===== */}
      <div className="panel-section">
        <div className="panel-section-header">
          <h3>🦙 Ollama 模型</h3>
          <span className="badge">外部服务</span>
        </div>

        {error && <div className="panel-error">{error}</div>}

        {/* 拉取新模型 */}
        <div className="form-row">
          <input
            className="input-sm"
            style={{ flex: 1 }}
            placeholder="模型名称，如 llama3.2:1b"
            value={pullName}
            onChange={e => setPullName(e.target.value)}
            onKeyDown={e => e.key === 'Enter' && handlePull()}
            disabled={pulling}
          />
          <button className="btn-sm" onClick={handlePull} disabled={pulling || !pullName.trim()}>
            {pulling ? '拉取中...' : '拉取'}
          </button>
        </div>
        {pullMsg && <div className="panel-hint">{pullMsg}</div>}

        {/* 运行中的模型 */}
        {running.length > 0 && (
          <div className="mt-1">
            <h4>▶️ 运行中 ({running.length})</h4>
            <div className="model-list">
              {running.map((m, i) => (
                <div key={i} className="model-card running">
                  <span className="model-name">{m.name}</span>
                  <span className="model-size">{formatSize(m.size_vram || m.size)}</span>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* 已安装模型列表 */}
        <h4>📦 已安装 ({models.length})</h4>
        {models.length === 0 && !loading && (
          <div className="empty">暂无 Ollama 模型。输入模型名称拉取。</div>
        )}
        <div className="model-list">
          {models.map((m, i) => (
            <div key={i} className="model-card">
              <div className="model-card-header">
                <span className="model-name">{m.name}</span>
                <button className="btn-xs btn-danger" onClick={() => handleDelete(m.name)}>
                  🗑️
                </button>
              </div>
              <div className="model-card-details">
                <span>{formatSize(m.size)}</span>
                {m.details?.parameter_size && <span>{m.details.parameter_size}</span>}
                {m.details?.quantization_level && <span>量化: {m.details.quantization_level}</span>}
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}


