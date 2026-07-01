import { useState, useEffect, useRef } from 'react'
import { Conversation, Message, MemoryStats, KnowledgeStats, DashboardData, Skill, Task } from '../types'
import { API } from '../api'
export function DesktopPanel() {
  const [activeTab, setActiveTab] = useState<'control' | 'windows' | 'ocr' | 'screenshot'>('control')
  const [result, setResult] = useState<any>(null)
  const [loading, setLoading] = useState(false)
  const [windows, setWindows] = useState<any[]>([])
  const [ocrText, setOcrText] = useState('')
  const [screenshot, setScreenshot] = useState('')
  const [mouseX, setMouseX] = useState(500)
  const [mouseY, setMouseY] = useState(500)
  const [keyText, setKeyText] = useState('')
  const [keyCombo, setKeyCombo] = useState('')
  const [winFilter, setWinFilter] = useState('')
  const [winTitle, setWinTitle] = useState('')

  const callApi = async (endpoint: string, body?: any) => {
    setLoading(true)
    setResult(null)
    try {
      const r = body
        ? await API.post(`/api/desktop/${endpoint}`, body)
        : await API.get(`/api/desktop/${endpoint}`)
      setResult(r)
      return r
    } catch (e: any) {
      setResult({ error: String(e) })
    } finally {
      setLoading(false)
    }
  }

  const doClick = () => callApi('mouse/click', { x: mouseX, y: mouseY })
  const doDoubleClick = () => callApi('mouse/click', { x: mouseX, y: mouseY, clicks: 2 })
  const doRightClick = () => callApi('mouse/click', { x: mouseX, y: mouseY, button: 'right' })
  const doMove = () => callApi('mouse/move', { x: mouseX, y: mouseY })
  const doType = () => { if (keyText) callApi('keyboard/type', { text: keyText }) }
  const doPress = () => { if (keyCombo) callApi('keyboard/press', { keys: keyCombo }) }
  const doScroll = (clicks: number) => callApi('scroll', { clicks })
  const listWindows = () => callApi(`windows?filter=${encodeURIComponent(winFilter)}`).then(r => {
    if (r?.windows) setWindows(r.windows)
  })
  const focusWindow = (title: string) => callApi('windows/focus', { title })
  const doOcr = async () => {
    const r = await callApi('ocr', {})
    if (r?.text) setOcrText(r.text)
  }
  const doScreenshot = async () => {
    const r = await callApi('screenshot', {})
    if (r?.image) setScreenshot(`data:image/png;base64,${r.image}`)
  }

  return (
    <div className="panel">
      <div className="panel-header">
        <h2>🖥️ 桌面自动化</h2>
        <div className="panel-actions">
          <button className="btn btn-sm" onClick={() => setResult(null)}>清除结果</button>
        </div>
      </div>

      <div className="system-toolbar">
        <button className={`tab-btn ${activeTab === 'control' ? 'active' : ''}`}
          onClick={() => setActiveTab('control')}>鼠标键盘</button>
        <button className={`tab-btn ${activeTab === 'windows' ? 'active' : ''}`}
          onClick={() => setActiveTab('windows')}>窗口管理</button>
        <button className={`tab-btn ${activeTab === 'ocr' ? 'active' : ''}`}
          onClick={() => setActiveTab('ocr')}>屏幕识别</button>
        <button className={`tab-btn ${activeTab === 'screenshot' ? 'active' : ''}`}
          onClick={() => setActiveTab('screenshot')}>截图</button>
      </div>

      {activeTab === 'control' && (
        <div className="desktop-section">
          <div className="card">
            <h4>鼠标控制</h4>
            <div className="desktop-row">
              <label>X:</label>
              <input type="number" value={mouseX} onChange={e => setMouseX(Number(e.target.value))}
                className="input-sm" />
              <label>Y:</label>
              <input type="number" value={mouseY} onChange={e => setMouseY(Number(e.target.value))}
                className="input-sm" />
            </div>
            <div className="desktop-actions">
              <button className="btn btn-sm" onClick={doMove} disabled={loading}>移动</button>
              <button className="btn btn-sm" onClick={doClick} disabled={loading}>左键</button>
              <button className="btn btn-sm" onClick={doDoubleClick} disabled={loading}>双击</button>
              <button className="btn btn-sm" onClick={doRightClick} disabled={loading}>右键</button>
              <button className="btn btn-sm" onClick={() => doScroll(-3)} disabled={loading}>↓滚动</button>
              <button className="btn btn-sm" onClick={() => doScroll(3)} disabled={loading}>↑滚动</button>
            </div>
          </div>

          <div className="card">
            <h4>键盘控制</h4>
            <div className="desktop-row">
              <label>输入文本:</label>
              <input type="text" value={keyText} onChange={e => setKeyText(e.target.value)}
                className="input-lg" placeholder="要输入的文本..." />
              <button className="btn btn-sm" onClick={doType} disabled={loading || !keyText}>输入</button>
            </div>
            <div className="desktop-row">
              <label>快捷键:</label>
              <input type="text" value={keyCombo} onChange={e => setKeyCombo(e.target.value)}
                className="input-lg" placeholder="例如 ctrl+c, alt+tab, win+d" />
              <button className="btn btn-sm" onClick={doPress} disabled={loading || !keyCombo}>执行</button>
            </div>
            <div className="desktop-hint">
              常用快捷键: ctrl+c 复制, ctrl+v 粘贴, alt+tab 切换, win+d 桌面, ctrl+shift+esc 任务管理器
            </div>
          </div>
        </div>
      )}

      {activeTab === 'windows' && (
        <div className="desktop-section">
          <div className="card">
            <h4>窗口管理</h4>
            <div className="desktop-row">
              <label>过滤:</label>
              <input type="text" value={winFilter} onChange={e => setWinFilter(e.target.value)}
                className="input-lg" placeholder="按标题过滤（可选）" />
              <button className="btn btn-sm" onClick={listWindows} disabled={loading}>刷新</button>
            </div>
          </div>

          {windows.length > 0 && (
            <div className="window-list">
              {windows.map((w: any, i: number) => (
                <div key={i} className="window-card" onClick={() => focusWindow(w.title)}>
                  <div className="window-title">{w.title}</div>
                  <div className="window-meta">
                    {w.process && <span>进程: {w.process}</span>}
                    {w.width && <span>大小: {w.width}x{w.height}</span>}
                    {w.x !== undefined && <span>位置: ({w.x}, {w.y})</span>}
                  </div>
                  <div className="window-action">点击聚焦</div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {activeTab === 'ocr' && (
        <div className="desktop-section">
          <div className="card">
            <h4>屏幕文字识别 (OCR)</h4>
            <p className="desktop-note">识别当前屏幕上的所有文字，支持中文和英文混合。</p>
            <button className="btn" onClick={doOcr} disabled={loading}>
              {loading ? '识别中...' : '开始识别'}
            </button>
          </div>
          {ocrText && (
            <div className="card">
              <h4>识别结果</h4>
              <pre className="ocr-result">{ocrText}</pre>
            </div>
          )}
        </div>
      )}

      {activeTab === 'screenshot' && (
        <div className="desktop-section">
          <div className="card">
            <h4>屏幕截图</h4>
            <button className="btn" onClick={doScreenshot} disabled={loading}>
              {loading ? '截图中...' : '截图'}
            </button>
          </div>
          {screenshot && (
            <div className="card">
              <h4>截图预览</h4>
              <img src={screenshot} className="screenshot-preview" alt="screenshot" />
            </div>
          )}
        </div>
      )}

      {result && (
        <div className="card">
          <h4>执行结果</h4>
          <pre className="tool-result-json">{JSON.stringify(result, null, 2)}</pre>
        </div>
      )}
    </div>
  )
}

