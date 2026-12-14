export default function Sidebar({ chats, activeId, onSelect, onNew, disabled }) {
  return (
    <aside className="sidebar">
      <button className="new-chat" onClick={onNew} disabled={disabled}>+ New chat</button>
      {chats.map((chat) => (
        <button
          key={chat.id}
          className={chat.id === activeId ? 'chat-item active' : 'chat-item'}
          onClick={() => onSelect(chat.id)}
          disabled={disabled}
        >
          {chat.title}
        </button>
      ))}
    </aside>
  )
}