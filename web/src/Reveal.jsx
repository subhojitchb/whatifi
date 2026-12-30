import { useEffect, useRef } from 'react'
import { Count } from './Fx.jsx'

const COLORS = ['#8f78d8', '#c3b4f2', '#e0b36a', '#6cc6a8', '#ff8fa3']
const num = v => v == null ? 'Not defined' : v.toLocaleString('en-IN', { maximumFractionDigits: 2 })
const name = s => s.replace(/_/g, ' ').replace(/^./, c => c.toUpperCase())

export function scenarioReveal(title, result, parent, parentName) {
  const rows = Object.entries(result.outputs).map(([key, value]) => {
    const before = parent?.outputs[key]
    return { label: name(key), value, delta: typeof value === 'number' && typeof before === 'number' ? value - before : null }
  })
  const bad = result.errors.length > 0 || rows.some(r => r.value < 0)
  return { tone: bad ? 'bad' : 'good', title, rows,
    note: result.errors[0] ? `${name(result.errors[0].variable)}: ${result.errors[0].message}` : parent ? `Changes are compared with ${parentName}.` : 'Now try a branch and see what changes.' }
}

export function riskReveal(scenario, output, mc, sensitivity) {
  const s = mc.summaries[output]
  if (!s) return { tone: 'warn', title: `${name(output)} is never defined here`, note: 'Try another output or scenario.' }
  const chance = mc.probability_below[output] * 100
  const driver = sensitivity.items[0]
  return { tone: chance > 50 ? 'bad' : chance >= 20 ? 'warn' : 'good', title: `${scenario}: chance ${name(output).toLowerCase()} falls below zero`, gauge: chance,
    rows: [{ label: 'Average', value: s.mean }, { label: 'Low end (5%)', value: s.p5 }, { label: 'High end (95%)', value: s.p95 }],
    note: s.minimum === s.maximum ? 'No range changed the result. Set a range to see uncertainty.' : driver?.swing ? `${name(driver.variable)} moves this result the most.` : '' }
}

export default function Reveal({ data, onClose }) {
  const dialog = useRef(null)
  useEffect(() => { if (!dialog.current.open) dialog.current.showModal() }, [])
  return (
    <dialog ref={dialog} className={`reveal ${data.tone}`} onClose={onClose} aria-labelledby="reveal-title" onClick={e => e.target === dialog.current && dialog.current.close()}>
      <div className="card">
        {data.tone === 'good' && <div className="burst" aria-hidden="true">{Array.from({ length: 36 }, (_, i) =>
          <i key={i} style={{ '--a': `${i * 10}deg`, '--d': `${110 + (i * 47) % 130}px`, '--c': COLORS[i % 5] }} />)}</div>}
        <div className="badge" aria-hidden="true">{data.tone === 'good' ? '✓' : data.tone === 'warn' ? '!' : data.tone === 'bad' ? '▼' : '✦'}</div>
        <h2 id="reveal-title">{data.title}</h2>
        {data.gauge != null && <div className="gauge">
          <svg viewBox="0 0 120 120" aria-hidden="true"><circle cx="60" cy="60" r="52" /><circle className="fill" cx="60" cy="60" r="52" pathLength="100" style={{ strokeDasharray: `${data.gauge} 100` }} /></svg>
          <strong><Count value={data.gauge} format={v => `${v.toFixed(data.gauge % 1 ? 1 : 0)}%`} /></strong>
        </div>}
        {data.rows && <ul>{data.rows.map((r, i) => <li key={r.label} style={{ '--i': i }}>
          <span>{r.label}</span><b><Count value={r.value} format={num} /></b>
          {!!r.delta && <em className={r.delta > 0 ? 'up' : 'down'}>{r.delta > 0 ? '▲' : '▼'} {num(Math.abs(r.delta))}</em>}
        </li>)}</ul>}
        {data.text && <p className="story">{data.text}</p>}
        {data.note && <p>{data.note}</p>}
        {data.text && <p><small>Written by AI. Check it against your figures.</small></p>}
        <button autoFocus onClick={() => dialog.current.close()}>Continue</button>
      </div>
    </dialog>
  )
}
