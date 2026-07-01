import { useState, useEffect, useRef } from 'react'
import { Conversation, Message, MemoryStats, KnowledgeStats, DashboardData, Skill, Task } from '../types'
import { API } from '../api'
export function SystemPanel() {
  const [info, setInfo] = useState<any>(null)
  const [processes, setProcesses] = useState<any[]>([])
  const [procSort, setProcSort] = useState('cpu')
  const [cmdInput, setCmdInput] = useState('')
  const [cmdResult, setCmdResult] = useState<any>(null)
  const [filePath, setFilePath] = useState('')
  const [fileContent, setFileContent] = useState('')
  const [dirPath, setDirPath] = useState('')
  const [dirItems, setDirItems] = useState<any[]>([])
  const [activeSysTab, setActiveSysTab] = useState<'info' | 'process' | 'cmd' | 'files'>('info')
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    loadInfo()
  }, [])

  const loadInfo = async () => {
    setLoading(true)
    try {
      const i = await API.getSystemInfo()
      setInfo(i)
    } catch (e) { console.error(e) }
    setLoading(false)
  }

  const loadProcesses = async () => {
    setLoading(true)
    try {
      const r = await API.listProcesses(procSort, 30)
      setProcesses(r.processes || [])
    } catch (e) { console.error(e) }
    setLoading(false)
  }

  const runCmd = async () => {
    if (!cmdInput.trim()) return
    setLoading(true)
    try {
      const r = await API.execCommand(cmdInput.trim(), 15)
      setCmdResult(r)
    } catch (e) { setCmdResult({ stderr: String(e) }) }
    setLoading(false)
  }

  const loadDir = async () => {
    if (!dirPath.trim()) return
    setLoading(true)
    try {
      const r = await API.listDirectory(dirPath.trim())
      setDirItems(r.items || [])
    } catch (e) { console.error(e) }
    setLoading(false)
  }

  const readFilePath = async (path: string) => {
    try {
      const r = await API.readFile(path)
      setFileContent(r.content || 'Error reading file')
    } catch (e) { setFileContent(String(e)) }
  }

  return (
    <div className="system-panel">
      <div className="system-toolbar">
        <button className={`tab-btn ${activeSysTab === 'info' ? 'active' : ''}`} onClick={() => { setActiveSysTab('info'); loadInfo() }}>系统信息</button>
        <button className={`tab-btn ${activeSysTab === 'process' ? 'active' : ''}`} onClick={() => { setActiveSysTab('process'); loadProcesses() }}>进程管理</button>
        <button className={`tab-btn ${activeSysTab === 'cmd' ? 'active' : ''}`} onClick={() => setActiveSysTab('cmd')}>命令执行</button>
        <button className={`tab-btn ${activeSysTab === 'files' ? 'active' : ''}`} onClick={() => setActiveSysTab('files')}>文件管理</button>
      </div>

      {activeSysTab === 'info' && (
        <div className="sys-info">
          <h3>系统信息</h3>
          {loading && <div className="loading">加载中...</div>}
          {info && (
            <div className="info-grid">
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
                <div className="info-value">{info.cpu_count}核 ({info.cpu_percent}%)</div>
              </div>
              <div className="info-card">
                <div className="info-label">内存</div>
                <div className="info-value">{info.memory_used_mb}MB / {info.memory_total_mb}MB ({info.memory_percent}%)</div>
              </div>
              <div className="info-card">
                <div className="info-label">磁盘</div>
                <div className="info-value">{info.disk_used_gb}GB / {info.disk_total_gb}GB ({info.disk_percent}%)</div>
              </div>
              <div className="info-card">
                <div className="info-label">运行时间</div>
                <div className="info-value">{info.uptime_hours}小时</div>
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
          <button className="btn-sm" onClick={loadInfo} disabled={loading}>刷新</button>
        </div>
      )}

      {activeSysTab === 'process' && (
        <div className="sys-processes">
          <h3>进程管理</h3>
          <div className="process-toolbar">
            <select value={procSort} onChange={e => { setProcSort(e.target.value); loadProcesses() }} className="select-sm">
              <option value="cpu">按CPU排序</option>
              <option value="memory">按内存排序</option>
              <option value="name">按名称排序</option>
            </select>
            <button className="btn-sm" onClick={loadProcesses} disabled={loading}>刷新</button>
          </div>
          <div className="process-list">
            {processes.map((p: any) => (
              <div key={p.pid} className="process-item">
                <span className="proc-name">{p.name}</span>
                <span className="proc-pid">PID: {p.pid}</span>
                <span className="proc-cpu">CPU: {p.cpu_percent}%</span>
                <span className="proc-mem">MEM: {p.memory_percent}%</span>
                <span className="proc-status">{p.status}</span>
                <button className="btn-xs danger" onClick={async () => {
                  await API.processAction(p.pid, 'kill')
                  loadProcesses()
                }}>结束</button>
              </div>
            ))}
            {processes.length === 0 && <div className="empty-state">无进程数据</div>}
          </div>
        </div>
      )}

      {activeSysTab === 'cmd' && (
        <div className="sys-cmd">
          <h3>命令执行</h3>
          <div className="cmd-input-row">
            <input value={cmdInput} onChange={e => setCmdInput(e.target.value)}
              placeholder="输入命令..." className="input-lg"
              onKeyDown={e => e.key === 'Enter' && runCmd()} />
            <button className="btn" onClick={runCmd} disabled={loading}>执行</button>
          </div>
          {cmdResult && (
            <div className="cmd-result">
              <div className="cmd-status">返回码: {cmdResult.returncode} {cmdResult.success ? '✅' : '❌'}</div>
              {cmdResult.stdout && <pre className="cmd-output">{cmdResult.stdout}</pre>}
              {cmdResult.stderr && <pre className="cmd-error">{cmdResult.stderr}</pre>}
            </div>
          )}
        </div>
      )}

      {activeSysTab === 'files' && (
        <div className="sys-files">
          <h3>文件管理</h3>
          <div className="file-browse-row">
            <input value={dirPath} onChange={e => setDirPath(e.target.value)}
              placeholder="目录路径..." className="input-lg"
              onKeyDown={e => e.key === 'Enter' && loadDir()} />
            <button className="btn" onClick={loadDir} disabled={loading}>浏览</button>
          </div>
          <div className="file-list">
            {dirItems.map((item: any) => (
              <div key={item.path} className="file-item" onClick={() => {
                if (item.is_dir) {
                  setDirPath(item.path)
                  loadDir()
                } else {
                  readFilePath(item.path)
                }
              }}>
                <span className="file-icon">{item.is_dir ? '📁' : '📄'}</span>
                <span className="file-name">{item.name}</span>
                <span className="file-size">{item.is_dir ? '' : `${(item.size / 1024).toFixed(1)}KB`}</span>
              </div>
            ))}
            {dirItems.length === 0 && <div className="empty-state">输入路径浏览</div>}
          </div>
          {fileContent && (
            <div className="file-preview">
              <div className="file-preview-header">
                <span>文件预览</span>
                <button className="btn-xs" onClick={() => setFileContent('')}>关闭</button>
              </div>
              <pre className="file-content">{fileContent}</pre>
            </div>
          )}
        </div>
      )}
    </div>
  )
}

