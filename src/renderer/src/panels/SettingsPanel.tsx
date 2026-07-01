import { useState, useEffect, useRef } from 'react'
import { Conversation, Message, MemoryStats, KnowledgeStats, DashboardData, Skill, Task } from '../types'
import { API } from '../api'
export function SettingsPanel() {
  const [settings, setSettings] = useState<Record<string, string>>({})
  const [ollamaModels, setOllamaModels] = useState<string[]>([])
  const [ollamaStatus, setOllamaStatus] = useState<'checking' | 'online' | 'offline'>('checking')
  const [editKey, setEditKey] = useState('')
  const [editValue, setEditValue] = useState('')
  const [customProviders, setCustomProviders] = useState<Record<string, any>>({})
  const [cpName, setCpName] = useState('')
  const [cpBaseUrl, setCpBaseUrl] = useState('')
  const [cpApiKey, setCpApiKey] = useState('')
  const [cpModels, setCpModels] = useState('')
  const [cpMsg, setCpMsg] = useState('')

  const loadData = () => {
    API.getSettings().then(setSettings)
    API.getOllamaModels().then(r => {
      const models = r.models || []
      setOllamaModels(models)
      setOllamaStatus(models.length > 0 ? 'online' : 'offline')
    }).catch(() => setOllamaStatus('offline'))
    API.getCustomProviders().then(setCustomProviders).catch(() => {})
  }

  useEffect(() => { loadData() }, [])

  const addSetting = async () => {
    if (!editKey.trim()) return
    await API.setSetting(editKey.trim(), editValue)
    setSettings(prev => ({ ...prev, [editKey.trim()]: editValue }))
    setEditKey(''); setEditValue('')
  }

  const addCustomProvider = async () => {
    if (!cpName.trim() || !cpBaseUrl.trim()) {
      setCpMsg('名称和地址不能为空')
      return
    }
    setCpMsg('保存中...')
    try {
      const models = cpModels.trim() ? cpModels.split(',').map(s => s.trim()).filter(Boolean) : ['default']
      await API.addCustomProvider(cpName.trim(), cpBaseUrl.trim(), cpApiKey, models)
      setCpMsg(`✅ 提供商 "${cpName}" 已添加`)
      setCpName(''); setCpBaseUrl(''); setCpApiKey(''); setCpModels('')
      API.getCustomProviders().then(setCustomProviders)
    } catch (e: any) {
      setCpMsg(`❌ 添加失败: ${e.message || e}`)
    }
  }

  const deleteCustomProvider = async (name: string) => {
    try {
      await API.deleteCustomProvider(name)
      setCustomProviders(prev => {
        const next = { ...prev }
        delete next[name]
        return next
      })
    } catch (e: any) {
      setCpMsg(`❌ 删除失败: ${e.message || e}`)
    }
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
        <h3>内置 API 提供商</h3>
        <div className="settings-card">
          <div className="settings-row"><span className="settings-label">DeepSeek</span><span>api.deepseek.com</span></div>
          <div className="settings-row"><span className="settings-label">SiliconFlow</span><span>api.siliconflow.cn</span></div>
          <div className="settings-row"><span className="settings-label">OpenAI</span><span>api.openai.com</span></div>
          <div className="settings-row"><span className="settings-label">Ollama (本地)</span><span>127.0.0.1:11434</span></div>
        </div>
      </div>

      <div className="panel-section">
        <h3>API Key 管理</h3>
        <div className="settings-card">
          <div className="settings-row">
            <span className="settings-label">DeepSeek</span>
            <input id="apikey-deepseek" type="password" className="input-lg"
              defaultValue={settings['deepseek_api_key'] || ''}
              onBlur={e => API.setSetting('deepseek_api_key', e.target.value)} />
          </div>
          <div className="settings-row">
            <span className="settings-label">SiliconFlow</span>
            <input id="apikey-siliconflow" type="password" className="input-lg"
              defaultValue={settings['siliconflow_api_key'] || ''}
              onBlur={e => API.setSetting('siliconflow_api_key', e.target.value)} />
          </div>
          <div className="settings-row">
            <span className="settings-label">OpenAI</span>
            <input id="apikey-openai" type="password" className="input-lg"
              defaultValue={settings['openai_api_key'] || ''}
              onBlur={e => API.setSetting('openai_api_key', e.target.value)} />
          </div>
          <div className="settings-hint">
            输入后自动保存。也可以设置环境变量 DEEPSEEK_API_KEY / SILICONFLOW_API_KEY / OPENAI_API_KEY
          </div>
        </div>
      </div>

      <div className="panel-section">
        <h3>自定义 API 提供商</h3>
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
                <button className="btn btn-sm btn-danger" onClick={() => deleteCustomProvider(name)}
                  style={{ marginLeft: 8 }}>删除</button>
              </div>
            ))}
          </div>
        )}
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

