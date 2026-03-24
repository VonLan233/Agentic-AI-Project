import { useState, useRef, useEffect, useCallback } from 'react'
import { Send, Upload, Plus, FileText, Mic, X, MessageSquare, ClipboardList, Sun, Moon } from 'lucide-react'
import { createWsAnalyzer, createWsDocumentAnalyzer, createWsAudioAnalyzer } from './api'
import { useTranslation, SUPPORTED_LANGUAGES } from './i18n.jsx'
import ProgressSteps from './components/ProgressSteps'
import ResultsView from './components/ResultsView'
import AudioRecorder from './components/AudioRecorder'

const ALL_NODES = [
  'input_router', 'language_detect', 'req_splitter', 'req_structurer',
  'req_classifier', 'ambiguity_check', 'conflict_check', 'completeness_check',
  'quality_merge', 'question_generate', 'doc_generate', 'translate_output',
]

const HINTS = [
  { title: 'User System', text: 'The system must support user registration, login, and password encryption. Admin can manage all accounts.' },
  { title: '电商需求', text: '系统需要支持商品浏览、购物车、订单管理和在线支付功能。系统应支持至少1000并发用户，页面加载时间不超过2秒。' },
  { title: 'API Platform', text: 'Build a REST API gateway with rate limiting (100 req/min), OAuth2 authentication, request logging, and auto-generated OpenAPI documentation.' },
  { title: '多语言支持', text: 'Sistem perlu menyokong pendaftaran pengguna dan log masuk. Kata laluan mesti disimpan dalam bentuk yang disulitkan.' },
]

function TypingIndicator() {
  return (
    <div className="typing-indicator">
      <div className="typing-dot" />
      <div className="typing-dot" />
      <div className="typing-dot" />
    </div>
  )
}

export default function App() {
  const { t, language, setLanguage } = useTranslation()

  const [sessions, setSessions] = useState([])
  const [currentSession, setCurrentSession] = useState(null)
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [file, setFile] = useState(null)
  const [isLoading, setIsLoading] = useState(false)
  const [dragOver, setDragOver] = useState(false)
  const [progressNodes, setProgressNodes] = useState([])
  const [activeNode, setActiveNode] = useState(null)
  const [nodeDetails, setNodeDetails] = useState({})

  // Dark mode
  const [theme, setTheme] = useState(() => {
    return localStorage.getItem('reqagent-theme') || 'light'
  })

  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme)
    localStorage.setItem('reqagent-theme', theme)
  }, [theme])

  const toggleTheme = () => setTheme(prev => prev === 'light' ? 'dark' : 'light')

  // Per-session message storage
  const sessionMessagesRef = useRef({})

  const chatEndRef = useRef(null)
  const textareaRef = useRef(null)
  const fileInputRef = useRef(null)

  const scrollToBottom = useCallback(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [])

  useEffect(() => {
    scrollToBottom()
  }, [messages, progressNodes, scrollToBottom])

  useEffect(() => {
    if (currentSession && messages.length > 0) {
      sessionMessagesRef.current[currentSession] = messages
    }
  }, [messages, currentSession])

  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto'
      textareaRef.current.style.height = Math.min(textareaRef.current.scrollHeight, 160) + 'px'
    }
  }, [input])

  const switchSession = useCallback((targetId, targetMessages = []) => {
    if (currentSession && messages.length > 0) {
      sessionMessagesRef.current[currentSession] = messages
    }
    setCurrentSession(targetId)
    setMessages(targetMessages)
    setProgressNodes([])
    setActiveNode(null)
    setNodeDetails({})
    setInput('')
    setFile(null)
  }, [currentSession, messages])

  const newSession = () => {
    const id = Date.now().toString()
    switchSession(id, [])
  }

  const handleSubmit = async () => {
    if ((!input.trim() && !file) || isLoading) return

    const userMsg = {
      role: 'user',
      content: input.trim(),
      file: file ? { name: file.name, size: file.size } : null,
    }

    if (!currentSession) {
      const id = Date.now().toString()
      setCurrentSession(id)
      setSessions(prev => [{ id, title: input.trim().slice(0, 40) || file?.name || t('app.newAnalysis') }, ...prev])
    } else if (messages.length === 0) {
      setSessions(prev => {
        const exists = prev.find(s => s.id === currentSession)
        if (!exists) return [{ id: currentSession, title: input.trim().slice(0, 40) || file?.name || t('app.newAnalysis') }, ...prev]
        return prev
      })
    }

    setMessages(prev => [...prev, userMsg])
    setInput('')
    setIsLoading(true)
    setProgressNodes([])
    setActiveNode('input_router')
    setNodeDetails({})

    const wsCallbacks = {
      onProgress: (data) => {
        setProgressNodes(prev => [...prev, data.node])
        if (data.detail) {
          setNodeDetails(prev => ({ ...prev, [data.node]: data.detail }))
        }
        const idx = ALL_NODES.indexOf(data.node)
        if (idx >= 0 && idx < ALL_NODES.length - 1) {
          setActiveNode(ALL_NODES[idx + 1])
        } else {
          setActiveNode(null)
        }
      },
      onComplete: (data) => {
        setActiveNode(null)
        setProgressNodes(['all_done'])
        setMessages(prev => [...prev, { role: 'assistant', type: 'result', data: data.result }])
        setIsLoading(false)
        setFile(null)
      },
      onError: (err) => {
        setActiveNode(null)
        setMessages(prev => [...prev, { role: 'assistant', type: 'error', content: err.message }])
        setIsLoading(false)
      },
    }

    if (file) {
      // --- File upload: use WebSocket for real progress ---
      const audioExts = ['.wav', '.mp3', '.m4a', '.webm', '.ogg', '.flac']
      const isAudio = audioExts.some(ext => file.name.toLowerCase().endsWith(ext))
      if (isAudio) {
        createWsAudioAnalyzer(file, wsCallbacks)
      } else {
        createWsDocumentAnalyzer(file, wsCallbacks)
      }
    } else {
      // --- Text input: use WebSocket for real progress ---
      createWsAnalyzer(userMsg.content, wsCallbacks)
    }
  }

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSubmit()
    }
  }

  const handleDrop = (e) => {
    e.preventDefault()
    setDragOver(false)
    const f = e.dataTransfer.files[0]
    const supported = ['.pdf', '.docx', '.doc', '.pptx', '.txt', '.md', '.wav', '.mp3', '.m4a', '.webm', '.ogg', '.flac']
    if (f && supported.some(ext => f.name.toLowerCase().endsWith(ext))) {
      setFile(f)
    } else if (f) {
      alert(`${t('app.unsupportedFormat')} ${supported.join(', ')}`)
    }
  }

  const handleHint = (text) => {
    setInput(text)
    textareaRef.current?.focus()
  }

  const showWelcome = messages.length === 0

  return (
    <div className="app-layout">
      {/* Sidebar */}
      <aside className="sidebar">
        <div className="sidebar-header">
          <div className="sidebar-logo">
            <ClipboardList size={18} />
          </div>
          <div className="sidebar-brand">
            Req<span>Agent</span>
          </div>
          <div style={{ marginLeft: 'auto', display: 'flex', gap: '4px' }}>
            {/* Language selector */}
            <div className="lang-selector">
              {SUPPORTED_LANGUAGES.map(lang => (
                <button
                  key={lang.code}
                  className={`lang-btn ${language === lang.code ? 'active' : ''}`}
                  onClick={() => setLanguage(lang.code)}
                  title={lang.code.toUpperCase()}
                >
                  {lang.label}
                </button>
              ))}
            </div>
            {/* Theme toggle */}
            <button className="icon-btn theme-toggle" onClick={toggleTheme} title="Toggle theme">
              {theme === 'light' ? <Moon size={16} /> : <Sun size={16} />}
            </button>
          </div>
        </div>

        <button className="new-chat-btn" onClick={newSession}>
          <Plus size={16} />
          {t('app.newAnalysis')}
        </button>

        <div className="sidebar-sessions">
          {sessions.map(s => (
            <div
              key={s.id}
              className={`session-item ${s.id === currentSession ? 'active' : ''}`}
              onClick={() => {
                if (s.id === currentSession) return
                switchSession(s.id, sessionMessagesRef.current[s.id] || [])
              }}
            >
              <MessageSquare size={14} />
              {s.title}
            </div>
          ))}
        </div>

        <div className="sidebar-footer">
          {t('app.footer')}
        </div>
      </aside>

      {/* Main */}
      <main className="main-content">
        <div className="chat-area">
          <div className="chat-container">
            {showWelcome ? (
              <div className="welcome-screen">
                <div className="welcome-icon">
                  <ClipboardList size={32} />
                </div>
                <h1>{t('app.title')}</h1>
                <p>{t('app.subtitle')}</p>

                <div className="welcome-hints">
                  {HINTS.map((h, i) => (
                    <div key={i} className="hint-card" onClick={() => handleHint(h.text)}>
                      <strong>{h.title}</strong>
                      {h.text.slice(0, 60)}...
                    </div>
                  ))}
                </div>
              </div>
            ) : (
              messages.map((msg, i) => (
                <div key={i} className="message">
                  <div className="message-header">
                    <div className={`message-avatar ${msg.role}`}>
                      {msg.role === 'user' ? 'U' : <ClipboardList size={14} />}
                    </div>
                    <span className="message-sender">
                      {msg.role === 'user' ? t('app.you') : t('app.reqAgent')}
                    </span>
                  </div>
                  <div className={`message-body ${msg.role === 'user' ? 'user-body' : ''}`}>
                    {msg.role === 'user' && (
                      <>
                        {msg.content && <div style={{ whiteSpace: 'pre-wrap' }}>{msg.content}</div>}
                        {msg.file && (
                          <div className="file-chip">
                            <FileText size={14} />
                            {msg.file.name}
                          </div>
                        )}
                      </>
                    )}

                    {msg.role === 'assistant' && msg.type === 'error' && (
                      <div style={{ color: 'var(--error)', padding: '12px 0' }}>
                        {t('app.analysisFailed')} {msg.content}
                      </div>
                    )}

                    {msg.role === 'assistant' && msg.type === 'result' && (
                      <ResultsView data={msg.data} />
                    )}
                  </div>
                </div>
              ))
            )}

            {/* Loading indicator */}
            {isLoading && (
              <div className="message">
                <div className="message-header">
                  <div className="message-avatar assistant">
                    <ClipboardList size={14} />
                  </div>
                  <span className="message-sender">{t('app.reqAgent')}</span>
                </div>
                <div className="message-body">
                  <TypingIndicator />
                  <ProgressSteps completedNodes={progressNodes} activeNode={activeNode} nodeDetails={nodeDetails} />
                </div>
              </div>
            )}

            <div ref={chatEndRef} />
          </div>
        </div>

        {/* Input */}
        <div className="input-area">
          <div
            className={`input-wrapper ${dragOver ? 'drag-over' : ''}`}
            onDragOver={(e) => { e.preventDefault(); setDragOver(true) }}
            onDragLeave={() => setDragOver(false)}
            onDrop={handleDrop}
          >
            {file && (
              <div className="file-preview">
                <FileText size={16} />
                <span>{file.name}</span>
                <span style={{ fontSize: '12px', color: 'var(--sand-400)' }}>
                  ({(file.size / 1024).toFixed(1)} KB)
                </span>
                <button onClick={() => setFile(null)}>
                  <X size={16} />
                </button>
              </div>
            )}

            <div className="input-row">
              <textarea
                ref={textareaRef}
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={handleKeyDown}
                placeholder={file ? t('app.placeholderFile') : t('app.placeholderText')}
                rows={1}
                disabled={isLoading}
              />
              <div className="input-actions">
                <input
                  ref={fileInputRef}
                  type="file"
                  accept=".pdf,.docx,.doc,.pptx,.txt,.md,.wav,.mp3,.m4a,.webm,.ogg,.flac"
                  hidden
                  onChange={(e) => {
                    if (e.target.files[0]) setFile(e.target.files[0])
                    e.target.value = ''
                  }}
                />
                <AudioRecorder
                  disabled={isLoading}
                  onRecordingComplete={(audioFile) => {
                    setFile(audioFile)
                    const userMsg = {
                      role: 'user',
                      content: '',
                      file: { name: audioFile.name, size: audioFile.size },
                    }
                    if (!currentSession) {
                      const id = Date.now().toString()
                      setCurrentSession(id)
                      setSessions(prev => [{ id, title: t('app.voiceRecording') }, ...prev])
                    } else if (messages.length === 0) {
                      setSessions(prev => {
                        const exists = prev.find(s => s.id === currentSession)
                        if (!exists) return [{ id: currentSession, title: t('app.voiceRecording') }, ...prev]
                        return prev
                      })
                    }
                    setMessages(prev => [...prev, userMsg])
                    setIsLoading(true)
                    setProgressNodes([])
                    setActiveNode('input_router')
                    setNodeDetails({})
                    createWsAudioAnalyzer(audioFile, {
                      onProgress: (data) => {
                        setProgressNodes(prev => [...prev, data.node])
                        if (data.detail) {
                          setNodeDetails(prev => ({ ...prev, [data.node]: data.detail }))
                        }
                        const idx = ALL_NODES.indexOf(data.node)
                        if (idx >= 0 && idx < ALL_NODES.length - 1) {
                          setActiveNode(ALL_NODES[idx + 1])
                        } else {
                          setActiveNode(null)
                        }
                      },
                      onComplete: (data) => {
                        setActiveNode(null)
                        setProgressNodes(['all_done'])
                        setMessages(prev => [...prev, { role: 'assistant', type: 'result', data: data.result }])
                        setIsLoading(false)
                        setFile(null)
                      },
                      onError: (err) => {
                        setActiveNode(null)
                        setMessages(prev => [...prev, { role: 'assistant', type: 'error', content: err.message }])
                        setIsLoading(false)
                      },
                    })
                  }}
                />
                <button
                  className="icon-btn"
                  onClick={() => fileInputRef.current?.click()}
                  title="Upload document"
                  disabled={isLoading}
                >
                  <Upload size={18} />
                </button>
                <button
                  className="send-btn"
                  onClick={handleSubmit}
                  disabled={isLoading || (!input.trim() && !file)}
                  title="Analyze"
                >
                  <Send size={16} />
                </button>
              </div>
            </div>
          </div>
          <div className="input-hint">
            {t('app.inputHint')}
          </div>
        </div>
      </main>
    </div>
  )
}
