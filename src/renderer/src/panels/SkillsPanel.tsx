import { useState, useEffect, useRef } from 'react'
import { Conversation, Message, MemoryStats, KnowledgeStats, DashboardData, Skill, Task } from '../types'
import { API } from '../api'
export function SkillsPanel() {
  const [skills, setSkills] = useState<any[]>([])
  const [selectedSkill, setSelectedSkill] = useState<any>(null)
  const [showCreate, setShowCreate] = useState(false)
  const [editSkill, setEditSkill] = useState<any>(null)
  const [execResult, setExecResult] = useState<string>('')
  const [execParams, setExecParams] = useState('')
  const [executing, setExecuting] = useState(false)
  const [skillTab, setSkillTab] = useState<'list' | 'create'>('list')

  // Create/Edit form state
  const [formName, setFormName] = useState('')
  const [formDesc, setFormDesc] = useState('')
  const [formCode, setFormCode] = useState('')
  const [formCategory, setFormCategory] = useState('general')

  const loadSkills = () => API.getSkills().then(setSkills)
  useEffect(() => { loadSkills() }, [])

  const openCreate = () => {
    setEditSkill(null)
    setFormName(''); setFormDesc(''); setFormCode(''); setFormCategory('general')
    setSkillTab('create')
  }

  const openEdit = (s: any) => {
    setEditSkill(s)
    setFormName(s.name); setFormDesc(s.description || ''); setFormCode(s.code || ''); setFormCategory(s.category || 'general')
    setSkillTab('create')
  }

  const saveSkill = async () => {
    if (!formName.trim()) return
    if (editSkill) {
      await API.updateSkill(editSkill.id, { name: formName, description: formDesc, code: formCode, category: formCategory })
    } else {
      await API.createSkill({ name: formName, description: formDesc, code: formCode, category: formCategory })
    }
    setSkillTab('list')
    loadSkills()
  }

  const deleteSkill = async (id: number) => {
    if (!confirm('确定删除此技能？')) return
    await API.deleteSkill(id)
    setSelectedSkill(null)
    loadSkills()
  }

  const executeSkill = async (id: number) => {
    setExecuting(true)
    setExecResult('')
    try {
      let params: any = {}
      if (execParams.trim()) {
        try { params = JSON.parse(execParams) } catch { params = { query: execParams } }
      }
      const r = await API.executeSkill(id, params)
      setExecResult(r.result || r.error || '无输出')
    } catch (e: any) {
      setExecResult(`执行失败: ${e.message || e}`)
    }
    setExecuting(false)
  }

  const recordFromTask = async () => {
    const taskId = prompt('输入任务 ID 以录制技能:')
    if (!taskId) return
    try {
      const r = await API.recordSkillFromTask(parseInt(taskId))
      if (r.error) { alert(r.error); return }
      alert(`技能已录制: ${r.name} (ID: ${r.id})`)
      loadSkills()
    } catch (e: any) {
      alert(`录制失败: ${e.message || e}`)
    }
  }

  return (
    <div className="panel">
      <div className="panel-section">
        <div className="input-row" style={{marginBottom:8}}>
          <h3 style={{margin:0}}>技能工坊 ({skills.length})</h3>
          <button className="btn" onClick={openCreate}>+ 新建</button>
          <button className="btn-sm" onClick={recordFromTask}>从任务录制</button>
        </div>

        {skillTab === 'create' && (
          <div className="skill-editor">
            <h4>{editSkill ? '编辑技能' : '新建技能'}</h4>
            <div className="form-group">
              <label>名称</label>
              <input value={formName} onChange={e => setFormName(e.target.value)} placeholder="技能名称" className="input-lg" />
            </div>
            <div className="form-group">
              <label>描述</label>
              <input value={formDesc} onChange={e => setFormDesc(e.target.value)} placeholder="技能描述" className="input-lg" />
            </div>
            <div className="form-group">
              <label>分类</label>
              <select value={formCategory} onChange={e => setFormCategory(e.target.value)} className="select-sm">
                <option value="general">通用</option>
                <option value="search">搜索</option>
                <option value="text">文本</option>
                <option value="file">文件</option>
                <option value="execution">执行</option>
                <option value="knowledge">知识库</option>
                <option value="memory">记忆</option>
                <option value="recorded">录制</option>
              </select>
            </div>
            <div className="form-group">
              <label>代码 (Python)</label>
              <textarea value={formCode} onChange={e => setFormCode(e.target.value)}
                placeholder='# 技能代码，params 包含输入参数'
                rows={8} className="code-input" />
            </div>
            <div className="input-row">
              <button className="btn" onClick={saveSkill}>保存</button>
              <button className="btn-sm" onClick={() => setSkillTab('list')}>取消</button>
            </div>
          </div>
        )}

        {skillTab === 'list' && (
          <>
            <div className="skills-grid">
              {skills.map(s => (
                <div key={s.id} className={`skill-card ${s.enabled ? '' : 'disabled'} ${selectedSkill?.id === s.id ? 'active' : ''}`}
                  onClick={() => setSelectedSkill(selectedSkill?.id === s.id ? null : s)}>
                  <div className="skill-name">{s.name}</div>
                  <div className="skill-desc">{s.description}</div>
                  <div className="skill-meta">
                    <span className="tag">{s.category}</span>
                    <span>使用: {s.usage_count || 0}次</span>
                    <span className={s.enabled ? 'status-on' : 'status-off'}>{s.enabled ? '启用' : '禁用'}</span>
                  </div>
                </div>
              ))}
              {skills.length === 0 && <div className="empty">暂无技能</div>}
            </div>

            {selectedSkill && (
              <div className="skill-detail">
                <h4>{selectedSkill.name}</h4>
                <div className="skill-detail-meta">
                  <span className="tag">{selectedSkill.category}</span>
                  <span className="tag">{selectedSkill.source === 'builtin' ? '内置' : '用户'}</span>
                  <span className="tag">v{selectedSkill.version}</span>
                  <span className="tag">使用 {selectedSkill.usage_count || 0} 次</span>
                </div>
                <p style={{color:'var(--fg2)',fontSize:13}}>{selectedSkill.description}</p>

                <div className="form-group">
                  <label>执行参数 (JSON)</label>
                  <input value={execParams} onChange={e => setExecParams(e.target.value)}
                    placeholder='{"query": "搜索内容"} 或直接输入文本' className="input-lg" />
                </div>
                <div className="input-row">
                  <button className="btn" onClick={() => executeSkill(selectedSkill.id)} disabled={executing}>
                    {executing ? '执行中...' : '▶ 执行'}
                  </button>
                  {selectedSkill.source !== 'builtin' && (
                    <>
                      <button className="btn-sm" onClick={() => openEdit(selectedSkill)}>编辑</button>
                      <button className="btn-sm btn-danger" onClick={() => deleteSkill(selectedSkill.id)}>删除</button>
                    </>
                  )}
                </div>

                {execResult && (
                  <div className="exec-result">
                    <label>执行结果</label>
                    <pre style={{background:'var(--bg2)',padding:8,borderRadius:4,fontSize:13,whiteSpace:'pre-wrap',wordBreak:'break-all'}}>{execResult}</pre>
                  </div>
                )}

                <details style={{marginTop:8}}>
                  <summary style={{cursor:'pointer',color:'var(--fg2)',fontSize:13}}>查看代码</summary>
                  <pre style={{marginTop:4}}><code>{selectedSkill.code || '# 无代码'}</code></pre>
                </details>
              </div>
            )}
          </>
        )}
      </div>
    </div>
  )
}

