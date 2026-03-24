import { useEffect, useState } from 'react'

export default function ScoreRing({ score }) {
  const [offset, setOffset] = useState(188.5)
  const circumference = 2 * Math.PI * 30
  const target = circumference * (1 - score)

  useEffect(() => {
    const t = setTimeout(() => setOffset(target), 100)
    return () => clearTimeout(t)
  }, [target])

  return (
    <div className="score-ring">
      <svg viewBox="0 0 72 72">
        <circle className="score-ring-bg" cx="36" cy="36" r="30" />
        <circle
          className="score-ring-fg"
          cx="36" cy="36" r="30"
          strokeDasharray={circumference}
          strokeDashoffset={offset}
        />
      </svg>
      <div className="score-value">{Math.round(score * 100)}</div>
    </div>
  )
}
