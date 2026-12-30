import { useEffect, useState } from 'react'
import { Mark, ThemeToggle } from './Fx.jsx'
import { TEMPLATES } from './templates.js'

const FLOATS = [['What if revenue drops 20%?', 'runway'], ['Hire now or in June?', 'hiring'], ['Open a second location?', 'expansion'],
  ['How long will the cash last?', 'runway'], ['Can we afford one more salary?', 'hiring'], ['What if sales stay flat?', 'expansion']]

export default function Landing({ onStart }) {
  const [pick, setPick] = useState('hiring')
  const start = id => {
    if (id) sessionStorage.setItem('starter', id)
    else sessionStorage.removeItem('starter')
    onStart()
  }
  useEffect(() => {
    const seen = new IntersectionObserver(entries => entries.forEach(e => e.isIntersecting && e.target.classList.add('in')), { threshold: 0.25 })
    document.querySelectorAll('.feature').forEach(el => seen.observe(el))
    return () => seen.disconnect()
  }, [])

  return (
    <div className="landing">
      <nav className="top">
        <span className="word"><Mark />WHATIFI</span>
        <a href="#product">How it works</a>
        <ThemeToggle />
        <button onClick={() => start()}>Get started</button>
      </nav>
      <header className="hero">
        <div className="floats">{FLOATS.map(([q, id], i) => <button key={q} style={{ '--i': i }} onClick={() => start(id)}>{q}</button>)}</div>
        <h1>What decision are you <em>weighing?</em></h1>
        <p>Model it, branch it and see what could happen before you commit.</p>
        <div className="composer">
          <p key={pick}>{TEMPLATES[pick].question}</p>
          <div>
            {Object.entries(TEMPLATES).map(([id, t]) => <button key={id} className="chip" aria-pressed={pick === id} onClick={() => setPick(id)}>{t.label}</button>)}
            <button className="go" onClick={() => start(pick)}>Build it →</button>
          </div>
        </div>
      </header>

      <section className="feature" id="product">
        <div><h2>Branch without losing your place.</h2><p>Keep a baseline. Try each choice beside it.</p></div>
        <figure>
          <svg viewBox="0 0 360 200" role="img" aria-label="Example: a baseline profit of 30,000 branching into hiring, at 5,000">
            <path d="M130 100 C185 100 175 50 230 50" /><path d="M130 100 C185 100 175 150 230 150" />
            {[[10, 74, 'Baseline', '30,000'], [230, 24, 'Delay', '30,000'], [230, 124, 'Hire', '5,000']].map(([x, y, n, v]) =>
              <g key={n}><rect x={x} y={y} width="120" height="52" rx="12" /><text x={x + 14} y={y + 21}>{n}</text><text className="v" x={x + 14} y={y + 41}>{v}</text></g>)}
          </svg>
          <figcaption>Example: monthly profit with a 25,000 salary</figcaption>
        </figure>
      </section>
      <section className="feature flip">
        <div><h2>A range, not a single guess.</h2><p>Thousands of runs show how often a choice ends in a loss.</p></div>
        <figure>
          <svg viewBox="0 0 360 200" role="img" aria-label="Illustration of an outcome range with a 23 percent chance of loss">
            <path className="area" d="M20 170 C60 165 80 120 120 70 C150 30 175 30 205 70 C250 125 290 162 340 170 Z" />
            <line x1="105" y1="30" x2="105" y2="170" /><text x="28" y="40">23% loss</text>
          </svg>
          <figcaption>Illustration: hiring when revenue is 60,000 to 110,000</figcaption>
        </figure>
      </section>
      <section className="feature">
        <div><h2>Know what matters most.</h2><p>See which assumption moves your result the furthest.</p></div>
        <figure>
          {[['Revenue', 16000], ['Operating expenses', 15000], ['Initial capital', 0]].map(([n, v]) =>
            <div className="meter" key={n}><span>{n}</span><i style={{ width: `${v / 160}%` }} /><b>{v.toLocaleString('en-IN')}</b></div>)}
          <figcaption>Example: change in profit across ±10%</figcaption>
        </figure>
      </section>
      <footer><h2>Ready to test your next decision?</h2><button onClick={() => start()}>Start your first decision</button></footer>
    </div>
  )
}
