import { useState } from 'react'

const KINDS = ['fixed', 'decision', 'uncertain', 'derived']
const FUNCTIONS = ['abs', 'min', 'max', 'round', 'sqrt', 'log', 'exp']
const names = f => [...new Set((f.match(/\b[a-z][a-z0-9_]*\b/gi) ?? []).filter(t => !FUNCTIONS.includes(t)))]

function Highlight({ formula, known }) {
  return <code>{formula.split(/([A-Za-z_]\w*|\d+(?:\.\d+)?)/).map((t, i) => {
    const type = FUNCTIONS.includes(t) ? 'fn' : /^[A-Za-z_]/.test(t) ? (known.includes(t) ? 'ref' : 'bad') : /^\d/.test(t) ? 'num' : ''
    return <span key={i} className={type}>{t}</span>
  })}</code>
}

function Graph({ rows, active, onSelect }) {
  const known = rows.map(r => r.slug)
  const deps = r => r.kind === 'derived' ? names(r.formula).filter(n => known.includes(n)) : []
  const depth = (slug, seen = []) => {
    const r = rows.find(x => x.slug === slug)
    if (!r || seen.includes(slug)) return 0
    return Math.max(-1, ...deps(r).map(d => depth(d, [...seen, slug]))) + 1
  }
  const used = {}, at = {}
  rows.forEach(r => { if (r.slug) { const x = depth(r.slug); used[x] = (used[x] ?? 0) + 1; at[r.slug] = { x: x * 190 + 4, y: (used[x] - 1) * 46 + 4 } } })
  const width = Math.max(1, ...Object.keys(used).map(x => +x + 1)) * 190
  const height = Math.max(1, ...Object.values(used)) * 46
  return (
    <div className="deps"><svg width={width} height={height} role="group" aria-label="Variable dependencies">
      {rows.flatMap(r => deps(r).map(d => at[d] && at[r.slug] && <path key={d + r.slug} className={active === d || active === r.slug ? 'on' : ''}
        d={`M${at[d].x + 150} ${at[d].y + 16} C${at[d].x + 175} ${at[d].y + 16} ${at[r.slug].x - 25} ${at[r.slug].y + 16} ${at[r.slug].x} ${at[r.slug].y + 16}`} />))}
      {rows.map(r => at[r.slug] && <g key={r.slug} data-kind={r.kind} className={active === r.slug ? 'on' : ''} onClick={() => onSelect(r.slug)}>
        <rect x={at[r.slug].x} y={at[r.slug].y} width="150" height="32" rx="8" />
        <circle cx={at[r.slug].x + 13} cy={at[r.slug].y + 16} r="3.5" />
        <text x={at[r.slug].x + 24} y={at[r.slug].y + 20}>{r.slug.length > 19 ? r.slug.slice(0, 18) + '…' : r.slug}</text>
      </g>)}
    </svg></div>
  )
}

export default function ModelWorkspace({ rows, locked, name, setName, edit, add, remove, run, reset, busy, values }) {
  const [active, setActive] = useState('')
  const known = rows.map(r => r.slug).filter(Boolean)
  const problem = r => {
    if (!/^[a-z][a-z0-9_]{0,63}$/.test(r.slug)) return 'Use lowercase letters, numbers and _'
    if (known.filter(k => k === r.slug).length > 1) return 'Name already used'
    if (r.kind !== 'derived') return r.value.trim() === '' || !Number.isFinite(Number(r.value)) ? 'Enter a number' : ''
    const unknown = names(r.formula).filter(n => !known.includes(n))
    return !r.formula.trim() ? 'Enter a formula' : unknown.length ? `Unknown: ${unknown.join(', ')}` : ''
  }
  const issues = rows.filter(problem).length

  return (
    <section data-v="model" className="model">
      <div className="overview">
        <input className="title" aria-label="Project name" value={name} maxLength={100} disabled={locked} onChange={e => setName(e.target.value)} />
        {KINDS.map(k => <span key={k} data-kind={k}><b>{rows.filter(r => r.kind === k).length}</b> {k}</span>)}
        <span className={issues ? 'warn' : 'ok'} role="status">{issues ? `${issues} to fix` : 'Inputs look complete'}</span>
      </div>

      <div className="vars">
        {rows.map((r, i) => (
          <div className={`row ${active && active === r.slug ? 'on' : ''}`} data-kind={r.kind} key={i} style={{ '--i': i }} onFocus={() => setActive(r.slug)}>
            <input aria-label="Variable name" placeholder="name" value={r.slug} disabled={locked} onChange={e => edit(i, 'slug', e.target.value)} />
            <select aria-label="Kind" value={r.kind} disabled={locked} onChange={e => edit(i, 'kind', e.target.value)}>{KINDS.map(k => <option key={k}>{k}</option>)}</select>
            {r.kind === 'derived'
              ? <input className="formula" aria-label="Formula" placeholder="e.g. revenue - cost" value={r.formula} disabled={locked} onChange={e => edit(i, 'formula', e.target.value)} />
              : <input className="value" aria-label="Value" inputMode="decimal" placeholder="value" value={r.value} disabled={locked} onChange={e => edit(i, 'value', e.target.value)} />}
            <input className="unit" aria-label="Unit" placeholder="unit" maxLength={30} value={r.unit ?? ''} disabled={locked} onChange={e => edit(i, 'unit', e.target.value)} />
            {!locked && <button className="ghost" aria-label={`Remove ${r.slug}`} onClick={() => remove(i)}>×</button>}
            <div className="meta">
              {r.kind === 'derived' && <>
                <Highlight formula={r.formula} known={known} />
                <label><input type="checkbox" checked={r.undefinable} disabled={locked} onChange={e => edit(i, 'undefinable', e.target.checked)} /> Allow undefined on ÷0</label>
                {values && <span>Baseline = {values[r.slug] == null ? 'not defined' : values[r.slug].toLocaleString('en-IN')} {r.unit}</span>}
              </>}
              {r.kind === 'uncertain' && <span>Set its range under Analysis.</span>}
              {problem(r) && <span className="warn">{problem(r)}</span>}
            </div>
          </div>
        ))}
      </div>

      <div className="actions">
        {locked
          ? <button className="ghost" onClick={reset}>Edit model (clears scenarios)</button>
          : <><button className="ghost" onClick={add}>+ Add variable</button>
              <button disabled={busy || !name.trim()} onClick={run}>Run baseline</button></>}
        <small>Formulas are fully checked by the engine when you run.</small>
      </div>

      <h2>How it connects</h2>
      <Graph rows={rows} active={active} onSelect={setActive} />
    </section>
  )
}
