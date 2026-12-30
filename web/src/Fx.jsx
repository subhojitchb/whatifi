import { useEffect, useState } from 'react'

export const Mark = ({ alt = '' }) => <><img className="mark light-only" src="/mark-ink.png" alt={alt} /><img className="mark dark-only" src="/mark.png" alt={alt} /></>

export function ThemeToggle() {
  const [theme, setTheme] = useState(() => document.documentElement.dataset.theme)
  const next = theme === 'dark' ? 'light' : 'dark'
  const flip = () => {
    const apply = () => { document.documentElement.dataset.theme = next; setTheme(next) }
    try { localStorage.setItem('theme', next) } catch { /* storage blocked */ }
    document.startViewTransition && !matchMedia('(prefers-reduced-motion: reduce)').matches ? document.startViewTransition(apply) : apply()
  }
  return <button type="button" className="theme" aria-label={`Switch to ${next} theme`} title={`Switch to ${next} theme`} onClick={flip}><i /></button>
}

export function Count({ value, format }) {
  const [shown, setShown] = useState(0)
  useEffect(() => {
    if (typeof value !== 'number') return
    let frame
    const start = performance.now()
    const tick = now => {
      const t = Math.min(1, (now - start) / 900)
      setShown(t === 1 ? value : Math.round(value * (1 - (1 - t) ** 3)))
      if (t < 1) frame = requestAnimationFrame(tick)
    }
    frame = requestAnimationFrame(tick)
    return () => cancelAnimationFrame(frame)
  }, [value])
  return format(typeof value === 'number' ? shown : value)
}

const SCENES = {
  model: ['Every what-if starts with a few numbers.', <g className="orbit-g"><ellipse cx="80" cy="40" rx="55" ry="22" /><circle cx="80" cy="40" r="9" /><circle className="sat" r="5" /></g>],
  scenarios: ['Pick a path. Keep the old one.', <g className="draw"><path d="M10 40 H55 C80 40 80 12 120 12 H150" /><path d="M55 40 H150" /><path d="M55 40 C80 40 80 68 120 68 H150" /><circle cx="55" cy="40" r="6" /></g>],
  simulations: ['Same question, side by side.', <g className="hop">{[50, 30, 62, 42, 22].map((h, i) => <rect key={i} style={{ '--i': i }} x={24 + i * 24} y={72 - h} width="14" height={h} rx="5" />)}</g>],
  analysis: ['The future is a range, not a point.', <g className="wave"><path d="M0 60 C30 60 35 14 60 14 S90 60 120 60 S150 30 170 34" /><path d="M0 66 C30 66 45 34 75 34 S105 66 135 66 S160 50 170 50" /></g>],
  ai: ['Plain words for your numbers.', <g className="twinkle">{[[50, 40, 18], [100, 22, 9], [122, 56, 12]].map(([x, y, r], i) => <path key={i} style={{ '--i': i }} d={`M${x} ${y - r}Q${x} ${y} ${x + r} ${y}Q${x} ${y} ${x} ${y + r}Q${x} ${y} ${x - r} ${y}Q${x} ${y} ${x} ${y - r}Z`} />)}</g>],
  projects: ['Your past what-ifs, waiting.', <g className="stack">{[0, 1, 2].map(i => <rect key={i} style={{ '--i': i }} x={40 + i * 12} y={38 - i * 13} width="76" height="34" rx="8" />)}</g>],
}

export const Scene = ({ view }) => (
  <div className="scene" key={view}>
    <svg viewBox="0 0 170 80" aria-hidden="true">{SCENES[view][1]}</svg>
    <p>{SCENES[view][0]}</p>
  </div>
)

export const spotlight = e => {
  const card = e.target.closest('section, .tiles > div')
  if (!card) return
  const box = card.getBoundingClientRect()
  card.style.setProperty('--mx', `${e.clientX - box.left}px`)
  card.style.setProperty('--my', `${e.clientY - box.top}px`)
}
