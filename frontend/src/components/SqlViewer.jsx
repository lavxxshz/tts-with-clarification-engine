export default function SqlViewer({ sql }) {
  return (
    <div className="sql">
      <div className="sql-bar">
        <span>SQL</span>
        <button onClick={() => navigator.clipboard.writeText(sql)}>Copy</button>
      </div>
      <pre>{sql}</pre>
    </div>
  )
}