import { useState, useEffect, useRef } from 'react'
import { API } from '../api'

export function SettingsLocalPanel() {
  // ===== 嵌入引擎状态 =====
  const [ggufModels, setGgufModels] = useState<any[]>([])
  const [loadedModels, setLoadedModels] = useState<any[]>([])
  const [ggufLoading, setGgufLoading] = useState(false)
  const [ggufError, setGgufError] = useState('')
  const [modelsDir, setModelsDir] = useState('')
  const [recommendedModels, setRecommendedModels] = useState<any[]>([])
  const [downloadProgress, setDownloadProgress] = useState<Record<string, any>>({})

  // ===== Ollama 状态 =====
  const [ollamaModels, setOllamaModels] = useState<any[]>([])
  const [ollamaRunning, setOllamaRunning] = useState<any[]>([])
  const [ollamaLoading, setOllamaLoading] = useState(false)
  const [ollamaError, setOllamaError] = useState('')
  const [pullName, setPullName] = useState('')
  const [pulling, setPulling] = useState(false)
  const [pullMsg, setPullMsg] = useState('')

  // ===== API 提供商 =====
  const [settings, setSettings] = useState<Record<string, string>>({})
  const [customProviders, setCustomProviders] = useState<Record<string, any>>({})
  const [cpName, setCpName] = useState('')
  const [cpBaseUrl, setCpBaseUrl] = useState('')
  const [cpApiKey, setCpApiKey] = useState('')
  const [cpModels, setCpModels] = useState('')
  const [cpMsg, setCpMsg] = useState('')

  // ===== 自定义设置 =====
  const [editKey, setEditKey] = useState('')
  const [editValue, setEditValue] = useState('')

  // ===== 加载 =====
  const loadAll = () => {
    loadGguf()
    loadOllama()
    loadSettings()
  }

  useEffect(() => { loadAll() }, [])

  // ---- 嵌入引擎 ----
  const loadGguf = async () => {
    setGgufLoading(true)
    setGgufError('')
    try {
      const [avail, status, dirInfo, rec] = await Promise.all([
        API.get('/api/local-llm/models').catch(() => ({ models: [] })),
        API.get('/api/local-llm/status').catch(() => ({})),
        API.get('/api/local-llm/models-dir').catch(() => ({})),
        API.get('/api/local-llm/recommended-models').catch(() => ({ models: [] })),
      ])
      setGgufModels(avail?.models || [])
      setRecommendedModels(rec?.models || [])
      setModelsDir(dirInfo?.path || '')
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
    } catch (e: any) {
      setGgufError('本地推理引擎未就绪：' + (e.message || '未知错误'))
    }
    setGgufLoading(false)
  }

  const pollDownloadProgress = (modelName: string) => {
    const interval = setInterval(async () => {
      try {
        const res = await API.get('/api/local-llm/download-progress/' + encodeURIComponent(modelName))
        if (res) {
          setDownloadProgress(prev => ({ ...prev, [modelName]: res }))
          if (res.done) { clearInterval(interval); loadGguf() }
        }
      } catch { clearInterval(interval) }
    }, 1000)
  }

  const handleDownloadModel = async (modelName: string) => {
    try {
      const res = await API.post('/api/local-llm/download-model', { model_name: modelName })
      if (res?.status === 'started') pollDownloadProgress(modelName)
      else if (res?.status === 'already_exists') { alert('模型已存在'); loadGguf() }
    } catch (e: any) { alert('下载失败：' + (e.message || '未知错误')) }
  }

  const handleLoadGguf = async (path: string) => {
    try { await API.post('/api/local-llm/load', { model_path: path }); loadGguf() }
    catch (e: any) { alert('加载失败：' + (e.message || '未知错误')) }
  }

  const handleUnloadGguf = async () => {
    try { await API.post('/api/local-llm/unload', {}); loadGguf() }
    catch (e: any) { alert('卸载失败：' + (e.message || '未知错误')) }
  }

  // ---- Ollama ----
  const loadOllama = async () => {
    setOllamaLoading(true)
    setOllamaError('')
    try {
      const [m, r] = await Promise.all([
        API.get('/api/local-models/list').catch(() => ({ models: [] })),
        API.get('/api/local-models/running').catch(() => ({ models: [] })),
      ])
      setOllamaModels(m?.models || [])
      setOllamaRunning(r?.models || [])
    } catch (e: any) {
      setOllamaError('无法连接 Ollama 服务：' + (e.message || '未知错误'))
    }
    setOllamaLoading(false)
  }

  const handlePull = async () => {
    if (!pullName.trim()) return
    setPulling(true)
    setPullMsg('正在拉取 ' + pullName + '...')
    try {
      const result = await API.post('/api/local-models/pull', { name: pullName.trim() })
      setPullMsg('✅ ' + (result.status || '拉取完成'))
      setPullName('')
      loadOllama()
    } catch (e: any) { setPullMsg('❌ 拉取失败：' + (e.message || '未知错误')) }
    setPulling(false)
  }

  const handleDeleteOllama = async (name: string) => {
    if (!confirm('确定删除模型 ' + name + '？')) return
    try { await API.del('/api/local-models/' + encodeURIComponent(name)); loadOllama() }
    catch (e: any) { alert('删除失败：' + (e.message || '未知错误')) }
  }

  // ---- API 提供商 ----
  const loadSettings = () => {
    API.getSettings().then(setSettings)
    API.getCustomProviders().then(setCustomProviders).catch(() => {})
  }

  const addCustomProvider = async () => {
    if (!cpName.trim() || !cpBaseUrl.trim()) { setCpMsg('名称和地址不能为空'); return }
    setCpMsg('保存中...')
    try {
      const models = cpModels.trim() ? cpModels.split(',').map(s => s.trim()).filter(Boolean) : ['default']
      await API.addCustomProvider(cpName.trim(), cpBaseUrl.trim(), cpApiKey, models)
      setCpMsg('✅ 提供商 "' + cpName + '" 已添加')
      setCpName(''); setCpBaseUrl(''); setCpApiKey(''); setCpModels('')
      API.getCustomProviders().then(setCustomProviders)
    } catch (e: any) { setCpMsg('❌ 添加失败: ' + (e.message || e)) }
  }

  const deleteCustomProvider = async (name: string) => {
    try {
      await API.deleteCustomProvider(name)
      setCustomProviders(prev => { const next = { ...prev }; delete next[name]; return next })
    } catch (e: any) { setCpMsg('❌ 删除失败: ' + (e.message || e)) }
  }

  const addSetting = async () => {
    if (!editKey.trim()) return
    await API.setSetting(editKey.trim(), editValue)
    setSettings(prev => ({ ...prev, [editKey.trim()]: editValue }))
    setEditKey(''); setEditValue('')
  }

  const formatSize = (bytes: number) => {
    if (bytes < 1024) return bytes + ' B'
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
    if (bytes < 1024 * 1024 * 1024) return (bytes / 1024 / 1024).toFixed(1) + ' MB'
    return (bytes / 1024 / 1024 / 1024).toFixed(2) + ' GB'
  }

  return (
    <div className="panel">

      {/* ===== 1. 嵌入推理引擎 ===== */}
      <div className="panel-section">
        <div className="panel-section-header">
          <h3>🧠 嵌入推理引擎</h3>
          <span className="badge badge-green">本地子进程</span>
          <button className="btn-xs" style={{ marginLeft: 'auto' }} onClick={loadGguf} disabled={ggufLoading}>
            {ggufLoading ? '加载中...' : '🔄 刷新'}
          </button>
        </div>

        {ggufError && <div className="panel-error">{ggufError}</div>}

        {modelsDir && (
          <div className="panel-hint">
            模型目录：<code>{modelsDir}</code>
            <span className="ml-1">（放入 .gguf 文件即可使用）</span>
          </div>
        )}

        {/* 已加载模型 */}
        {loadedModels.length > 0 && (
          <div className="mb-2">
            <h4>▶️ 运行中</h4>
            <div className="model-list">
              {loadedModels.map((m, i) => (
                <div key={i} className="model-card running">
                  <div className="model-card-header">
                    <span className="model-name">{m.filename}</span>
                    <button className="btn-xs btn-danger" onClick={handleUnloadGguf}>停止</button>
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

        {/* 一键下载 */}
        {recommendedModels.length > 0 && (
          <div className="mb-2">
            <h4>⬇️ 一键下载推荐模型</h4>
            <div className="model-list">
              {recommendedModels.map((m, i) => {
                const prog = downloadProgress[m.name]
                const isDownloading = prog && !prog.done
                const isDone = prog?.done && !prog?.error
                return (
                  <div key={i} className="model-card">
                    <div className="model-card-header">
                      <span className="model-name">{m.name}</span>
                      <button className={`btn-xs ${isDownloading ? '' : 'btn-primary'}`}
                        onClick={() => handleDownloadModel(m.name)}
                        disabled={isDownloading || isDone}>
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
                        <span className="progress-text">{prog?.pct || 0}% ({((prog?.downloaded || 0) / 1024 / 1024).toFixed(1)}MB / {((prog?.total || 0) / 1024 / 1024).toFixed(1)}MB)</span>
                      </div>
                    )}
                    {prog?.error && <div className="panel-error">下载失败: {prog.error}</div>}
                  </div>
                )
              })}
            </div>
          </div>
        )}

        {/* GGUF 文件列表 */}
        <h4>📁 可用模型文件 ({ggufModels.length})</h4>
        {ggufModels.length === 0 && !ggufLoading && (
          <div className="empty">
            暂无 GGUF 模型文件。下载 .gguf 文件放入上方目录后刷新。
          </div>
        )}
        <div className="model-list">
          {ggufModels.map((m, i) => {
            const isLoaded = loadedModels.some((lm: any) => lm.path === m.path)
            return (
              <div key={i} className={'model-card' + (isLoaded ? ' running' : '')}>
                <div className="model-card-header">
                  <span className="model-name">{m.filename}</span>
                  {isLoaded ? (
                    <button className="btn-xs" onClick={() => handleUnloadGguf()}>卸载</button>
                  ) : (
                    <button className="btn-xs btn-primary" onClick={() => handleLoadGguf(m.path)}>加载</button>
                  )}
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

      {/* ===== 2. Ollama 模型 ===== */}
      <div className="panel-section">
        <div className="panel-section-header">
          <h3>🦙 Ollama 模型</h3>
          <span className="badge">外部服务</span>
          <button className="btn-xs" style={{ marginLeft: 'auto' }} onClick={loadOllama} disabled={ollamaLoading}>
            {ollamaLoading ? '加载中...' : '🔄 刷新'}
          </button>
        </div>

        {ollamaError && <div className="panel-error">{ollamaError}</div>}

        {/* 拉取 */}
        <div className="form-row">
          <input className="input-sm" style={{ flex: 1 }}
            placeholder="模型名称，如 qwen2.5:7b"
            value={pullName} onChange={e => setPullName(e.target.value)}
            onKeyDown={e => e.key === 'Enter' && handlePull()}
            disabled={pulling} />
          <button className="btn-sm" onClick={handlePull} disabled={pulling || !pullName.trim()}>
            {pulling ? '拉取中...' : '📥 拉取'}
          </button>
        </div>
        {pullMsg && <div className="panel-hint">{pullMsg}</div>}

        {/* 运行中 */}
        {ollamaRunning.length > 0 && (
          <div className="mt-1">
            <h4>▶️ 运行中 ({ollamaRunning.length})</h4>
            <div className="model-list">
              {ollamaRunning.map((m, i) => (
                <div key={i} className="model-card running">
                  <span className="model-name">{m.name}</span>
                  <span className="model-size">{formatSize(m.size_vram || m.size)}</span>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* 已安装 */}
        <h4>📦 已安装 ({ollamaModels.length})</h4>
        {ollamaModels.length === 0 && !ollamaLoading && (
          <div className="empty">暂无 Ollama 模型。输入模型名称拉取。</div>
        )}
        <div className="model-list">
          {ollamaModels.map((m, i) => (
            <div key={i} className="model-card">
              <div className="model-card-header">
                <span className="model-name">{m.name}</span>
                <button className="btn-xs btn-danger" onClick={() => handleDeleteOllama(m.name)}>🗑️</button>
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

      {/* ===== 3. API 提供商与密钥 ===== */}
      <div className="panel-section">
        <div className="panel-section-header">
          <h3>🔌 API 提供商与密钥</h3>
        </div>

        {/* 内置提供商 */}
        <h4>内置提供商</h4>
        <div className="settings-card">
          <div className="settings-row"><span className="settings-label">DeepSeek</span><span>api.deepseek.com</span></div>
          <div className="settings-row"><span className="settings-label">SiliconFlow</span><span>api.siliconflow.cn</span></div>
          <div className="settings-row"><span className="settings-label">OpenAI</span><span>api.openai.com</span></div>
          <div className="settings-row"><span className="settings-label">Ollama (本地)</span><span>127.0.0.1:11434</span></div>
        </div>

        {/* API Key */}
        <h4>API Key</h4>
        <div className="settings-card">
          <div className="settings-row">
            <span className="settings-label">DeepSeek</span>
            <input type="password" className="input-lg"
              defaultValue={settings['deepseek_api_key'] || ''}
              onBlur={e => API.setSetting('deepseek_api_key', e.target.value)} />
          </div>
          <div className="settings-row">
            <span className="settings-label">SiliconFlow</span>
            <input type="password" className="input-lg"
              defaultValue={settings['siliconflow_api_key'] || ''}
              onBlur={e => API.setSetting('siliconflow_api_key', e.target.value)} />
          </div>
          <div className="settings-row">
            <span className="settings-label">OpenAI</span>
            <input type="password" className="input-lg"
              defaultValue={settings['openai_api_key'] || ''}
              onBlur={e => API.setSetting('openai_api_key', e.target.value)} />
          </div>
          <div className="settings-hint">输入后自动保存。也可设置环境变量 DEEPSEEK_API_KEY / SILICONFLOW_API_KEY / OPENAI_API_KEY</div>
        </div>

        {/* 自定义提供商 */}
        <h4>自定义提供商</h4>
        <div className="settings-card">
          <div className="input-row" style={{ flexWrap: 'wrap', gap: 6 }}>
            <input value={cpName} onChange={e => setCpName(e.target.value)}
              placeholder="名称 (如 my-llm)" className="input-sm" style={{ width: 140 }} />
            <input value={cpBaseUrl} onChange={e => setCpBaseUrl(e.target.value)}
              placeholder="API 地址 (如 https://api.xxx.com/v1)" className="input-lg" style={{ flex: 1, minWidth: 200 }} />
          </div>
          <div className="input-row" style={{ flexWrap: 'wrap', gap: 6, marginTop: 6 }}>
            <input value={cpApiKey} onChange={e => setCpApiKey(e.target.value)}
              type="password" placeholder="API Key (可选)" className="input-lg" style={{ flex: 1, minWidth: 200 }} />
            <input value={cpModels} onChange={e => setCpModels(e.target.value)}
              placeholder="模型列表 (逗号分隔, 如 gpt-4,claude-3)" className="input-lg" style={{ flex: 2, minWidth: 250 }} />
            <button className="btn" onClick={addCustomProvider}>添加</button>
          </div>
          {cpMsg && <div className="settings-hint" style={{ marginTop: 4 }}>{cpMsg}</div>}
        </div>

        {Object.keys(customProviders).length > 0 && (
          <div className="settings-card" style={{ marginTop: 8 }}>
            <h4 style={{ margin: '0 0 8px', fontSize: 13, color: 'var(--fg2)' }}>已添加的自定义提供商</h4>
            {Object.entries(customProviders).map(([name, cfg]: [string, any]) => (
              <div key={name} className="settings-row">
                <span className="settings-label" style={{ fontWeight: 500 }}>{name}</span>
                <div style={{ flex: 1, fontSize: 12, color: 'var(--fg2)' }}>
                  <div>{cfg.base_url}</div>
                  <div>模型: {(cfg.models || ['default']).join(', ')}</div>
                </div>
                <button className="btn btn-sm btn-danger" onClick={() => deleteCustomProvider(name)} style={{ marginLeft: 8 }}>删除</button>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* ===== 4. 其他设置 ===== */}
      <div className="panel-section">
        <div className="panel-section-header">
          <h3>⚙️ 其他设置</h3>
        </div>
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
