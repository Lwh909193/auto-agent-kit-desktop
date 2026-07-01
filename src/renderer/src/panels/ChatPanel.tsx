import { useState, useEffect, useRef } from 'react'
import { Conversation, Message, MemoryStats, KnowledgeStats, DashboardData, Skill, Task } from '../types'
import { API } from '../api'
export function ChatPanel() {
  const [convs, setConvs] = useState<Conversation[]>([])
  const [activeConv, setActiveConv] = useState<number | null>(null)
  const [messages, setMessages] = useState<Message[]>([])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [newTitle, setNewTitle] = useState('')
  const [streamContent, setStreamContent] = useState('')
  const [providers, setProviders] = useState<Record<string, any>>({})
  const [selectedProvider, setSelectedProvider] = useState('deepseek')
  const [selectedModel, setSelectedModel] = useState('deepseek-chat')
  const [apiKey, setApiKey] = useState('')
  const [ollamaModels, setOllamaModels] = useState<string[]>([])
  const [listening, setListening] = useState(false)
  const [searchQuery, setSearchQuery] = useState('')
  const [searchResults, setSearchResults] = useState<any[] | null>(null)
  const [searchTotal, setSearchTotal] = useState(0)
  const [searching, setSearching] = useState(false)
  const [images, setImages] = useState<string[]>([])
  const [imageNames, setImageNames] = useState<string[]>([])
  // TTS state
  const [voices, setVoices] = useState<any[]>([])
  const [selectedVoice, setSelectedVoice] = useState('zh-CN-XiaoxiaoNeural')
  const [autoRead, setAutoRead] = useState(false)
  const [playingId, setPlayingId] = useState<number | null>(null)
  const audioRef = useRef<HTMLAudioElement | null>(null)
  const msgEnd = useRef<HTMLDivElement>(null)
  const recognitionRef = useRef<any>(null)
  const streamRef = useRef('') // Track latest stream content across closures

  useEffect(() => {
    API.getConversations().then(setConvs)
    API.getProviders().then(p => {
      setProviders(p)
      if (p.deepseek) setSelectedModel(p.deepseek.models[0] || 'deepseek-chat')
    })
    API.getOllamaModels().then(r => setOllamaModels(r.models || []))
    // Load TTS voices
    API.getTTSVoices().then(r => {
      if (r && r.voices) {
        setVoices(r.voices)
        // Restore saved voice preference
        const savedVoice = localStorage.getItem('lynx_tts_voice')
        if (savedVoice) setSelectedVoice(savedVoice)
        const savedAutoRead = localStorage.getItem('lynx_auto_read')
        if (savedAutoRead === 'true') setAutoRead(true)
      }
    }).catch(() => {})
    // Auto-load saved API keys
    API.getSettings().then(s => {
      const savedKey = s['deepseek_api_key'] || s['DEEPSEEK_API_KEY'] || ''
      if (savedKey) setApiKey(savedKey)
    })
  }, [])
  useEffect(() => { msgEnd.current?.scrollIntoView({ behavior: 'smooth' }) }, [messages, streamContent])

  useEffect(() => {
    if (activeConv) API.getMessages(activeConv).then(setMessages)
    else setMessages([])
  }, [activeConv])

  // Stream listeners — use ref to avoid stale closure
  useEffect(() => {
    API.onStreamChunk((data) => {
      if (data.content) {
        streamRef.current += data.content
        setStreamContent(streamRef.current)
      }
      if (data.tool_call) {
        // Show tool call status
        streamRef.current += `\n[🔧 正在操作: ${data.tool_call} ${data.args || ''}]`
        setStreamContent(streamRef.current)
      }
      if (data.tool_status) {
        streamRef.current += `\n[⏳ ${data.tool_status}]`
        setStreamContent(streamRef.current)
      }
      if (data.error) {
        streamRef.current += `\n[错误: ${data.error}]`
        setStreamContent(streamRef.current)
        setLoading(false)
      }
      if (data.done) {
        // data.done path — finalize message
        const finalContent = streamRef.current
        if (finalContent) {
          const msgId = Date.now()
          setMessages(prev => [...prev, {
            id: msgId, role: 'assistant',
            content: finalContent,
            created_at: new Date().toISOString()
          }])
          // Auto-read if enabled
          if (autoRead && finalContent.length < 2000) {
            setTimeout(() => speakText(finalContent, msgId), 500)
          }
        }
        setStreamContent('')
        streamRef.current = ''
        setLoading(false)
        API.getConversations().then(setConvs)
      }
    })
    API.onStreamDone(() => {
      // Stream done path — only add if not already handled by data.done
      const finalContent = streamRef.current
      if (finalContent) {
        const msgId = Date.now()
        setMessages(prev => [...prev, {
          id: msgId, role: 'assistant',
          content: finalContent,
          created_at: new Date().toISOString()
        }])
        // Auto-read if enabled
        if (autoRead && finalContent.length < 2000) {
          setTimeout(() => speakText(finalContent, msgId), 500)
        }
      }
      setStreamContent('')
      streamRef.current = ''
      setLoading(false)
      API.getConversations().then(setConvs)
    })
    API.onStreamError((err) => {
      setLoading(false)
      streamRef.current += `\n[连接错误: ${err}]`
      setStreamContent(streamRef.current)
    })
    return () => { API.removeStreamListeners() }
  }, [activeConv]) // Only re-bind when conversation changes

  const createConv = async () => {
    if (!newTitle.trim()) return
    const c = await API.createConversation(newTitle.trim())
    setConvs(prev => [...prev, c])
    setActiveConv(c.id)
    setNewTitle('')
  }

  const sendMsg = async () => {
    if (!input.trim() || !activeConv || loading) return
    const msg = input.trim()
    setInput('')
    // 构建带图片的用户消息
    let displayContent = msg
    if (images.length > 0) {
      displayContent = msg + '\n[图片: ' + imageNames.join(', ') + ']'
    }
    setMessages(prev => [...prev, { id: Date.now(), role: 'user', content: displayContent, created_at: new Date().toISOString() }])
    setStreamContent('')
    setLoading(true)
    // 发送时带上图片
    if (images.length > 0) {
      API.sendMessageToolStream(activeConv, msg, selectedModel, apiKey, selectedProvider, images)
    } else {
      API.sendMessageToolStream(activeConv, msg, selectedModel, apiKey, selectedProvider)
    }
    setImages([])
    setImageNames([])
  }

  // MediaRecorder 录音 + 后端 Whisper ASR
  const mediaRecorderRef = useRef<MediaRecorder | null>(null)
  const audioChunksRef = useRef<Blob[]>([])

  const toggleListening = async () => {
    if (listening) {
      // 停止录音
      mediaRecorderRef.current?.stop()
      setListening(false)
      return
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      const mediaRecorder = new MediaRecorder(stream, { mimeType: 'audio/webm;codecs=opus' })
      mediaRecorderRef.current = mediaRecorder
      audioChunksRef.current = []

      mediaRecorder.ondataavailable = (e) => {
        if (e.data.size > 0) audioChunksRef.current.push(e.data)
      }

      mediaRecorder.onstop = async () => {
        // 停止所有音轨
        stream.getTracks().forEach(t => t.stop())

        const audioBlob = new Blob(audioChunksRef.current, { type: 'audio/webm' })
        if (audioBlob.size < 1000) return // 太短不处理

        // 转 base64
        const reader = new FileReader()
        reader.onloadend = async () => {
          const base64 = (reader.result as string).split(',')[1]
          try {
            const result = await API.transcribeAudio(base64, 'small', 'zh')
            if (result && result.text) {
              setInput(prev => prev + result.text)
            }
          } catch (err) {
            console.error('语音识别失败:', err)
          }
        }
        reader.readAsDataURL(audioBlob)
      }

      mediaRecorder.onerror = () => {
        stream.getTracks().forEach(t => t.stop())
        setListening(false)
      }

      mediaRecorder.start()
      setListening(true)
    } catch (err) {
      console.error('无法访问麦克风:', err)
      alert('无法访问麦克风，请检查权限设置')
    }
  }

  const speakText = async (text: string, msgId: number) => {
    if (!text.trim()) return
    // Stop any current playback
    if (audioRef.current) {
      audioRef.current.pause()
      audioRef.current = null
    }
    setPlayingId(msgId)
    try {
      const result = await API.synthesizeTTS(text, selectedVoice)
      if (result && result.audio_base64) {
        const audio = new Audio('data:audio/mpeg;base64,' + result.audio_base64)
        audioRef.current = audio
        audio.onended = () => {
          setPlayingId(null)
          audioRef.current = null
        }
        audio.onerror = () => {
          setPlayingId(null)
          audioRef.current = null
        }
        await audio.play()
      }
    } catch (err) {
      console.error('TTS 播放失败:', err)
      setPlayingId(null)
    }
  }

  const stopSpeaking = () => {
    if (audioRef.current) {
      audioRef.current.pause()
      audioRef.current = null
    }
    setPlayingId(null)
  }

  const handleProviderChange = (p: string) => {
    setSelectedProvider(p)
    const cfg = providers[p]
    if (cfg && cfg.models && cfg.models.length > 0) {
      setSelectedModel(cfg.models[0])
    } else if (p === 'ollama' && ollamaModels.length > 0) {
      setSelectedModel(ollamaModels[0])
    }
  }

  return (
    <div className="chat-panel">
      <div className="chat-sidebar">
        <div className="chat-sidebar-header">
          <input value={newTitle} onChange={e => setNewTitle(e.target.value)}
            placeholder="新对话标题..." className="input-sm"
            onKeyDown={e => e.key === 'Enter' && createConv()} />
          <button className="btn-sm" onClick={createConv}>+</button>
          <button className="btn-xs" onClick={async () => {
            const result = await API.importConversation()
            if (result) {
              API.getConversations().then(setConvs)
              alert(`导入了 ${result.imported} 个对话`)
            }
          }} title="导入对话">📥</button>
          <button className="btn-xs" onClick={async () => {
            const data = await API.exportAllConversations()
            const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' })
            const url = URL.createObjectURL(blob)
            const a = document.createElement('a')
            a.href = url
            a.download = `对话备份_${new Date().toISOString().slice(0,10)}.json`
            a.click()
            URL.revokeObjectURL(url)
          }} title="导出全部对话">📤</button>
        </div>
        <div className="chat-search-bar">
          <input value={searchQuery} onChange={e => setSearchQuery(e.target.value)}
            placeholder="搜索消息..." className="input-sm"
            onKeyDown={async e => {
              if (e.key === 'Enter' && searchQuery.trim()) {
                setSearching(true)
                try {
                  const res = await API.get('/api/chat/search?q=' + encodeURIComponent(searchQuery.trim()) + '&limit=30')
                  setSearchResults(res.results)
                  setSearchTotal(res.total)
                } catch (err) {
                  console.error('搜索失败:', err)
                }
                setSearching(false)
              }
            }} />
          {searchQuery && (
            <button className="btn-xs" onClick={() => { setSearchQuery(''); setSearchResults(null) }}>✕</button>
          )}
        </div>
        {searchResults !== null ? (
          <div className="conv-list search-results-list">
            <div className="search-results-header">
              搜索结果 ({searchTotal})
              <button className="btn-xs" onClick={() => setSearchResults(null)}>返回</button>
            </div>
            {searchResults.map((r: any) => (
              <div key={r.id} className="conv-item search-result-item"
                onClick={() => { setActiveConv(r.conversation_id); setSearchResults(null); setSearchQuery('') }}>
                <div className="conv-title">{r.conversation_title}</div>
                <div className="conv-meta">{r.role === 'user' ? '你' : 'AI'} · {new Date(r.created_at * 1000).toLocaleString()}</div>
                <div className="search-result-preview">{r.content}</div>
              </div>
            ))}
            {searchResults.length === 0 && <div className="empty-hint">无匹配结果</div>}
          </div>
        ) : (
          <div className="conv-list">
            {convs.map(c => (
            <div key={c.id} className={`conv-item ${activeConv === c.id ? 'active' : ''}`}
              onClick={() => setActiveConv(c.id)}>
              <div className="conv-title">{c.title}</div>
              <div className="conv-meta">{c.model || '默认'}</div>
              <button className="btn-xs export-btn" onClick={async (e) => {
                e.stopPropagation()
                const data = await API.exportConversation(c.id)
                const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' })
                const url = URL.createObjectURL(blob)
                const a = document.createElement('a')
                a.href = url
                a.download = `${c.title}.json`
                a.click()
                URL.revokeObjectURL(url)
              }} title="导出此对话">📤</button>
            </div>
          ))}
        </div>
      )}
      </div>
      <div className="chat-main">
        {activeConv ? (
          <>
            <div className="chat-toolbar">
              <select value={selectedProvider} onChange={e => handleProviderChange(e.target.value)}
                className="select-sm">
                {Object.keys(providers).map(p => (
                  <option key={p} value={p}>{p}</option>
                ))}
              </select>
              <select value={selectedModel} onChange={e => setSelectedModel(e.target.value)}
                className="select-sm">
                {(providers[selectedProvider]?.models || []).map((m: string) => (
                  <option key={m} value={m}>{m}</option>
                ))}
                {selectedProvider === 'ollama' && ollamaModels.map((m: string) => (
                  <option key={m} value={m}>{m}</option>
                ))}
              </select>
              <input value={apiKey} onChange={e => setApiKey(e.target.value)}
                placeholder="API Key (可选)" className="input-sm" type="password" />
              {/* TTS Voice Selector */}
              <select value={selectedVoice} onChange={e => {
                setSelectedVoice(e.target.value)
                localStorage.setItem('lynx_tts_voice', e.target.value)
              }} className="select-sm" title="朗读语音">
                {voices.filter(v => v.locale.startsWith('zh')).map(v => (
                  <option key={v.name} value={v.name}>{v.friendly_name}</option>
                ))}
                {voices.filter(v => !v.locale.startsWith('zh')).slice(0, 10).map(v => (
                  <option key={v.name} value={v.name}>{v.friendly_name}</option>
                ))}
              </select>
              <button className={`btn-xs ${autoRead ? 'active' : ''}`}
                onClick={() => {
                  const next = !autoRead
                  setAutoRead(next)
                  localStorage.setItem('lynx_auto_read', String(next))
                }}
                style={autoRead ? {color:'var(--accent)',borderColor:'var(--accent)'} : {}}
                title={autoRead ? '自动朗读已开启' : '自动朗读已关闭'}>
                {autoRead ? '🔊' : '🔇'}
              </button>
            </div>
            <div className="messages">
              {messages.map(m => (
                <div key={m.id} className={`msg ${m.role}`}>
                  <div className="msg-role">{m.role === 'user' ? '你' : 'AI'}</div>
                  <div className="msg-content">{m.content}</div>
                  {m.role === 'assistant' && (
                    <div className="msg-actions">
                      <button className={`btn-tts ${playingId === m.id ? 'playing' : ''}`}
                        onClick={() => playingId === m.id ? stopSpeaking() : speakText(m.content, m.id)}
                        title={playingId === m.id ? '停止朗读' : '朗读此回复'}>
                        {playingId === m.id ? '⏹' : '🔊'}
                      </button>
                    </div>
                  )}
                </div>
              ))}
              {loading && (
                <div className="msg assistant">
                  <div className="msg-role">AI</div>
                  <div className="msg-content">{streamContent || '思考中...'}</div>
                </div>
              )}
              <div ref={msgEnd} />
            </div>
            <div className="input-bar">
              <input value={input} onChange={e => setInput(e.target.value)}
                placeholder="输入消息..." className="input-lg"
                onKeyDown={e => e.key === 'Enter' && sendMsg()} disabled={loading} />
              <button className={`mic-btn ${listening ? 'listening' : ''}`}
                onClick={toggleListening} disabled={loading}
                title={listening ? '点击停止录音' : '语音转文字输入'}>
                {listening ? '🔴' : '🎤'}
              </button>
              {images.length > 0 && (
                <div className="image-preview-bar">
                  {imageNames.map((name, i) => (
                    <span key={i} className="image-preview-tag" onClick={() => {
                      setImages(prev => prev.filter((_, j) => j !== i))
                      setImageNames(prev => prev.filter((_, j) => j !== i))
                    }}>
                      🖼️ {name} ✕
                    </span>
                  ))}
                </div>
              )}
              <button className="btn-sm" onClick={async () => {
                const result = await API.pickAndUploadImage()
                if (result) {
                  setImages(prev => [...prev, result.base64])
                  setImageNames(prev => [...prev, result.filename])
                }
              }} disabled={loading}>🖼️</button>
              <button className="btn" onClick={sendMsg} disabled={loading}>发送</button>
            </div>
          </>
        ) : (
          <div className="empty-state">选择或创建一个对话开始</div>
        )}
      </div>
    </div>
  )
}

