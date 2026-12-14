// import { useState } from 'react'
import { sendMessage } from './api'
import Sidebar from './components/Sidebar'
import ClarifyCard from './components/ClarifyCard'
import SqlViewer from './components/SqlViewer'
import ResultsTable from './components/ResultsTable'
import { useState, useEffect, useRef } from 'react'

const newChat = () => ({ id: crypto.randomUUID(), title: 'New chat', sessionId: null, messages: [] })

export default function App() {
  const [chats, setChats] = useState(() => [newChat()])
  const [activeId, setActiveId] = useState(chats[0].id)
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const chat = chats.find((c) => c.id === activeId)
  const bottom = useRef(null)
  useEffect(() => {
    bottom.current?.scrollIntoView({ behavior: 'smooth' })
  }, [chat.messages, loading])

  const updateChat = (id, change) =>
    setChats((all) => all.map((c) => (c.id === id ? change(c) : c)))

  const addMessage = (id, message) =>
    updateChat(id, (c) => ({ ...c, messages: [...c.messages, message] }))

  async function send(text) {
    const question = text.trim()
    if (!question || loading) return

    const id = activeId
    setInput('')
    setLoading(true)
    updateChat(id, (c) => ({
      ...c,
      title: c.messages.length ? c.title : question,
      messages: [...c.messages, { role: 'user', text: question }],
    }))

    try {
      const data = await sendMessage(question, chat.sessionId)
      updateChat(id, (c) => ({ ...c, sessionId: data.session_id }))
      addMessage(id, { role: 'ai', ...data })
    } catch (error) {
      addMessage(id, { role: 'ai', status: 'error', message: error.message })
    } finally {
      setLoading(false)
    }
  }

  function startNewChat() {
    const fresh = newChat()
    setChats((all) => [fresh, ...all])
    setActiveId(fresh.id)
  }

  function renderMessage(msg, i) {
    if (msg.role === 'user') return <div key={i} className="bubble user">{msg.text}</div>

    if (msg.status === 'clarify') {
      const isLatest = i === chat.messages.length - 1
      return (
        <ClarifyCard key={i} question={msg.message} options={msg.options || []}
          onPick={send} disabled={!isLatest || loading} />
      )
    }

    if (msg.status === 'sql') {
      return (
        <div key={i} className="card">
          <SqlViewer sql={msg.sql} />
          <ResultsTable rows={msg.rows} />
        </div>
      )
    }

    const className = msg.status === 'error' ? 'card error' : 'card'
    return <div key={i} className={className}>{msg.message || 'Cancelled.'}</div>
  }

  return (
    <div className="layout">
      <Sidebar chats={chats} activeId={activeId} onSelect={setActiveId}
        onNew={startNewChat} disabled={loading} />

      <main>
        <header>Text-to-SQL Assistant</header>

        <section className="messages">
          {chat.messages.length === 0 && (
            <p className="empty">Ask about your store, for example “Show top customers”.</p>
          )}
          {chat.messages.map(renderMessage)}
          {loading &&           <div ref={bottom} />}
        </section>

        <form onSubmit={(e) => { e.preventDefault(); send(input) }}>
          <input value={input} onChange={(e) => setInput(e.target.value)}
            placeholder="Ask a question about your data" />
          <button disabled={loading || !input.trim()}>Send</button>
        </form>
      </main>
    </div>
  )
}