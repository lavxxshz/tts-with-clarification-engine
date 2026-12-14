export default function ClarifyCard({ question, options, onPick, disabled }) {
  return (
    <div className="card clarify">
      <p>{question}</p>
      {options.map((option) => (
        <button key={option} onClick={() => onPick(option)} disabled={disabled}>
          {option}
        </button>
      ))}
    </div>
  )
}