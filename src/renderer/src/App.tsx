// Auto-generated App.tsx - panels extracted to panels/
import { useState, useEffect } from 'react'
import { API } from './api'
import { ChatPanel, MemoryPanel, DesktopPanel, SkillKnowledgePanel, DashboardSystemPanel, SearchBrowserPanel, SettingsLocalPanel, ToolsMCPPanel, TasksSubAgentPanel } from './panels'
import './assets/index.css'

function TabButton({ label, active, onClick }: { label: string; active: boolean; onClick: () => void }) {
  return <button className={`tab-btn ${active ? 'active' : ''}`} onClick={onClick}>{label}</button>
}


export function App() {
  const [tab, setTab] = useState('chat')
  const [backendOk, setBackendOk] = useState(false)
  const [theme, setTheme] = useState(localStorage.getItem('aak-theme') || 'dark')


  useEffect(() => {
    API.getBackendStatus().then(setBackendOk)
    const interval = setInterval(() => API.getBackendStatus().then(setBackendOk), 10000)
    return () => clearInterval(interval)
  }, [])



  // Apply theme class to body
  useEffect(() => {
    document.body.setAttribute('data-theme', theme)
    localStorage.setItem('aak-theme', theme)
  }, [theme])

  const handleThemeChange = (newTheme: string) => {
    setTheme(newTheme)
  }

  const themeOptions = [
    { id: 'dark', label: '深蓝', icon: '🌙' },
    { id: 'light', label: '浅色', icon: '☀️' },
    { id: 'green', label: '翠绿', icon: '🌿' },
    { id: 'purple', label: '紫韵', icon: '🔮' },
    { id: 'warm', label: '暖阳', icon: '🌅' },
  ]

  return (
    <div className="app">
      <header className="app-header">
        <div className="app-title">
          <span className="logo">🦞</span>
          Lynx AI
        </div>
        <div className="app-status">
          <span className={`status-dot ${backendOk ? 'online' : 'offline'}`} />
          {backendOk ? '后端在线' : '后端离线'}
        </div>
      </header>

      <div className="app-body">
      <nav className="sidebar-nav">
        <TabButton label="💬 对话" active={tab === 'chat'} onClick={() => setTab('chat')} />
        <TabButton label="🧠 记忆" active={tab === 'memory'} onClick={() => setTab('memory')} />
        <TabButton label="🔧 技能知识库" active={tab === 'skill-knowledge'} onClick={() => setTab('skill-knowledge')} />
        <TabButton label="📋 任务与子代理" active={tab === 'tasks-subagent'} onClick={() => setTab('tasks-subagent')} />
        <TabButton label="📊 仪表盘系统" active={tab === 'dashboard-system'} onClick={() => setTab('dashboard-system')} />
        <TabButton label="🛠️ 工具与MCP" active={tab === 'tools-mcp'} onClick={() => setTab('tools-mcp')} />
        <TabButton label="🔍 搜索网页" active={tab === 'search-browser'} onClick={() => setTab('search-browser')} />
        <TabButton label="🖱️ 桌面" active={tab === 'desktop'} onClick={() => setTab('desktop')} />
        <TabButton label="⚙️ 本地模型设置" active={tab === 'settings-local'} onClick={() => setTab('settings-local')} />
      </nav>

      <main className="app-main">
        {tab === 'chat' && <ChatPanel />}
        {tab === 'memory' && <MemoryPanel />}
        {tab === 'skill-knowledge' && <SkillKnowledgePanel />}
        {tab === 'tasks-subagent' && <TasksSubAgentPanel />}
        {tab === 'dashboard-system' && <DashboardSystemPanel />}
        {tab === 'tools-mcp' && <ToolsMCPPanel />}
        {tab === 'search-browser' && <SearchBrowserPanel />}
        {tab === 'desktop' && <DesktopPanel />}
        {tab === 'settings-local' && <SettingsLocalPanel />}
      </main>
      </div>

      {/* Bottom toolbar */}
      <div className="bottom-bar">
        <div className="bottom-bar-left">
          {/* Theme picker */}
          <div className="bottom-bar-group">
            <div className="theme-picker">
              {themeOptions.map(t => (
                <button
                  key={t.id}
                  className={`theme-btn ${theme === t.id ? 'active' : ''}`}
                  onClick={() => handleThemeChange(t.id)}
                  title={t.label}
                >
                  {t.icon}
                </button>
              ))}
            </div>
          </div>


        </div>
      </div>
    </div>
  )
}

export default App
