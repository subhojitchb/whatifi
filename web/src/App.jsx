import { useEffect, useState } from 'react'
import { api, num } from './api.js'
import BranchGraph from './BranchGraph.jsx'
import Distribution, { buildDistributions } from './Distribution.jsx'

const row = (slug, kind, value = '', formula = '', undefinable = false) => ({ slug, kind, value, formula, undefinable })
const EXAMPLE = [
  row('initial_capital', 'fixed', '500000'),
  row('revenue', 'uncertain', '80000'),
  row('operating_expenses', 'decision', '50000'),
  row('profit', 'derived', '', 'revenue - operating_expenses'),
  row('monthly_burn', 'derived', '', 'max(0, operating_expenses - revenue)'),
  row('cash_runway', 'derived', '', 'initial_capital / monthly_burn', true),
]
const fmt = v => v == null ? 'Not defined' : v.toLocaleString('en-IN', { maximumFractionDigits: 2 })

function Bars({ items }) {
  const top = Math.max(1e-9, ...items.map(([, v]) => Math.abs(v ?? 0)))
  return items.map(([label, v]) => (
    <div className="bar" key={label}>
      <span>{label}</span>
      <div><i className={v < 0 ? 'neg' : ''} style={{ width: `${Math.abs(v ?? 0) / top * 100}%` }} /></div>
      <b>{fmt(v)}</b>
    </div>
  ))
}

const VIEWS = [['model', 'Model'], ['scenarios', 'Scenarios'], ['simulations', 'Simulations'], ['analysis', 'Analysis'], ['ai', 'AI Analyst'], ['projects', 'Projects']]
const STEPS = [['model', 'Model'], ['scenarios', 'Scenarios'], ['simulations', 'Simulate'], ['analysis', 'Analyse']]

const label = s => s.replace(/_/g, ' ').replace(/^./, c => c.toUpperCase())
const ICONS = { model: 'M4 6h16M4 12h16M4 18h10', scenarios: 'M6 4v16M6 12h6a6 6 0 0 0 6-6V4', simulations: 'M5 20V11M12 20V4M19 20v-6',
  analysis: 'M3 18c5 0 5-12 9-12s4 12 9 12', ai: 'M12 3l2 7 7 2-7 2-2 7-2-7-7-2 7-2z', projects: 'M3 7h6l2 2h10v10H3z' }

export default function App({ onLogout }) {
  const [view, setView] = useState('model')
  const [rows, setRows] = useState(EXAMPLE)
  const [project, setProject] = useState(null)
  const [scenarios, setScenarios] = useState([])
  const [results, setResults] = useState({})
  const [draft, setDraft] = useState({ name: '', parent: '', values: {} })
  const [selected, setSelected] = useState('')
  const [output, setOutput] = useState('')
  const [ranges, setRanges] = useState({})
  const [analysis, setAnalysis] = useState(null)
  const [story, setStory] = useState(null)
  useEffect(() => setStory(null), [project, scenarios])
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const [saved, setSaved] = useState([])
  const [name, setName] = useState('My decision')
  useEffect(() => { api('/projects').then(setSaved).catch(e => setError(e.message)) }, [project])

  const run = task => async () => {
    setBusy(true); setError('')
    try { await task() } catch (e) { setError(e.message) } finally { setBusy(false) }
  }
  const edit = (i, key, value) => setRows(rows.map((r, j) => j === i ? { ...r, [key]: value } : r))
  const inputs = rows.filter(r => r.kind !== 'derived')
  const outputs = rows.filter(r => r.kind === 'derived').map(r => r.slug)
  const path = id => `/projects/${project}/scenarios/${id}`

  const addScenario = async (pid, body) => {
    const s = await api(`/projects/${pid}/scenarios`, body)
    const r = await api(`/projects/${pid}/scenarios/${s.id}/simulate`, {})
    setScenarios(list => [...list, s]); setResults(all => ({ ...all, [s.id]: r })); setSelected(s.id)
    setAnalysis(null)
  }

  const create = run(async () => {
    const variables = rows.map(r => ({
      name: r.slug, slug: r.slug, data_type: 'float', kind: r.kind,
      ...(r.kind === 'derived'
        ? { formula: r.formula, undefined_on_zero_division: r.undefinable }
        : { initial_value: num(r.value, r.slug) }),
    }))
    const { id } = await api('/projects', { name: name.trim(), variables })
    await addScenario(id, { name: 'Baseline' })
    setProject(id); setOutput(outputs[0] ?? ''); setView('scenarios')
  })

  const open = id => run(async () => {
    const model = await api(`/projects/${id}`)
    const list = await api(`/projects/${id}/scenarios`)
    if (!list.length) throw new Error('That project has no scenarios')
    const sims = await Promise.all(list.map(s => api(`/projects/${id}/scenarios/${s.id}/simulate`, {})))
    setRows(model.variables.map(v => row(v.slug, v.kind, String(v.initial_value ?? ''), v.formula ?? '', v.undefined_on_zero_division)))
    setResults(Object.fromEntries(list.map((s, i) => [s.id, sims[i]])))
    setScenarios(list); setSelected(list[0].id); setView('scenarios'); setAnalysis(null); setRanges({})
    setOutput(model.variables.find(v => v.kind === 'derived')?.slug ?? ''); setProject(id)
  })()

  const branch = run(async () => {
    const overrides = Object.fromEntries(Object.entries(draft.values)
      .filter(([, v]) => v !== '').map(([k, v]) => [k, num(v, k)]))
    await addScenario(project, { name: draft.name, parent_id: draft.parent || scenarios[0].id, overrides })
    setDraft({ name: '', parent: '', values: {} })
  })

  const analyse = run(async () => {
    const base = scenarios.find(s => s.id === selected).values
    const distributions = buildDistributions(inputs.filter(r => r.kind === 'uncertain'), ranges, base)
    const [mc, sens] = await Promise.all([
      api(path(selected) + '/monte-carlo', { distributions, thresholds: { [output]: 0 }, seed: 42 }),
      api(path(selected) + '/sensitivity', { output }),
    ])
    setAnalysis({ mc, sens })
  })

  const explain = run(async () => {
    try { setStory((await api(`/projects/${project}/interpret`, {})).text) }
    catch (e) { setStory({ error: e.message }) }
  })

  const summary = analysis?.mc.summaries[output]

  return (
    <div className="shell">
      <aside>
        <span className="word"><img src="/icon.png" alt="" /><b>WHATIFI</b></span>
        <nav aria-label="Workspace">
          {VIEWS.map(([id, text]) => <button key={id} aria-current={view === id ? 'page' : undefined} onClick={() => setView(id)}><svg viewBox="0 0 24 24" aria-hidden="true"><path d={ICONS[id]} /></svg>{text}</button>)}
        </nav>
        <button className="ghost" onClick={onLogout}>Log out</button>
      </aside>
      <main data-view={view}>
      <div className="head">
        <div key={view}><small>Project: {project ? name : 'not saved yet'}</small><h1>{VIEWS.find(v => v[0] === view)[1]}</h1></div>
        <ol>{STEPS.map(([id, text], n) => <li key={id}><button aria-current={view === id ? 'step' : undefined} onClick={() => setView(id)}><i>{n + 1}</i>{text}</button></li>)}</ol>
      </div>
      {!project && !['model', 'projects'].includes(view) && <p className="empty">Nothing here yet. <button onClick={() => setView('model')}>Build a model</button> and run its baseline.</p>}
      {busy && <div className="loading" role="status" aria-label="Working" />}
      {error && <p className="error" role="alert">{error}</p>}

      <section data-v="projects">
        <h2>Saved projects</h2>
        {saved.length === 0 && <p>No saved projects yet. Run a baseline to create one.</p>}
        <div className="grid">{saved.map((p, i) => <button className="ghost" key={p.id} disabled={busy} onClick={() => open(p.id)}>{i + 1}. {p.name}</button>)}</div>
      </section>

      <section data-v="model">
        <h2>Variables and relationships</h2>
        {!project && <div className="var"><input aria-label="Project name" placeholder="Project name" maxLength={100} value={name} onChange={e => setName(e.target.value)} /></div>}
        {rows.map((r, i) => (
          <div className="var" key={i}>
            <input aria-label="Variable name" value={r.slug} disabled={!!project} onChange={e => edit(i, 'slug', e.target.value)} />
            <select aria-label="Kind" value={r.kind} disabled={!!project} onChange={e => edit(i, 'kind', e.target.value)}>
              {['fixed', 'decision', 'uncertain', 'derived'].map(k => <option key={k}>{k}</option>)}
            </select>
            {r.kind === 'derived'
              ? <input className="formula" aria-label="Formula" placeholder="formula" value={r.formula} disabled={!!project} onChange={e => edit(i, 'formula', e.target.value)} />
              : <input aria-label="Value" inputMode="decimal" placeholder="value" value={r.value} disabled={!!project} onChange={e => edit(i, 'value', e.target.value)} />}
            {r.kind === 'derived' && <label title="Show undefined instead of an error"><input type="checkbox" checked={r.undefinable} disabled={!!project} onChange={e => edit(i, 'undefinable', e.target.checked)} />÷0 ok</label>}
            {!project && <button className="ghost" aria-label="Remove" onClick={() => setRows(rows.filter((_, j) => j !== i))}>×</button>}
          </div>
        ))}
        {project
          ? <button className="ghost" onClick={() => { setProject(null); setScenarios([]); setResults({}); setAnalysis(null); setRanges({}) }}>Edit model (clears scenarios)</button>
          : <><button className="ghost" onClick={() => setRows([...rows, row('', 'decision')])}>+ Variable</button>
              <button disabled={busy || !name.trim()} onClick={create}>Run baseline</button></>}
      </section>

      {project && <>
        <section data-v="scenarios">
          <h2>Branch a scenario</h2>
          <div className="tiles" key={selected}>{outputs.map(o => <div key={o}><small>{label(o)}</small><strong>{fmt(results[selected]?.outputs[o])}</strong></div>)}</div>
          <BranchGraph scenarios={scenarios} selected={selected} valueOf={id => `${label(output)}: ${fmt(results[id].outputs[output])}`}
            onSelect={id => { setSelected(id); setAnalysis(null) }} />
          <div className="grid">
            <label>Name<input value={draft.name} onChange={e => setDraft({ ...draft, name: e.target.value })} /></label>
            <label>From<select value={draft.parent} onChange={e => setDraft({ ...draft, parent: e.target.value })}>
              {scenarios.map(s => <option key={s.id} value={s.id}>{s.name}</option>)}
            </select></label>
            {inputs.map(r => <label key={r.slug}>{label(r.slug)}<input aria-label={r.slug} placeholder="inherit" inputMode="decimal" value={draft.values[r.slug] ?? ''}
              onChange={e => setDraft({ ...draft, values: { ...draft.values, [r.slug]: e.target.value } })} /></label>)}
          </div>
          <button disabled={busy || !draft.name.trim()} onClick={branch}>Add branch</button>
        </section>

        <section data-v="simulations">
          <h2>Compare outcomes</h2>
          <select aria-label="Output" value={output} onChange={e => { setOutput(e.target.value); setAnalysis(null) }}>
            {outputs.map(o => <option key={o} value={o}>{label(o)}</option>)}
          </select>
          <Bars items={scenarios.map(s => [s.name, results[s.id].outputs[output]])} />
          {scenarios.flatMap(s => results[s.id].errors.map(e => <p className="error" key={s.id + e.variable}>{s.name}, {e.variable}: {e.message}</p>))}
        </section>

        <section data-v="analysis">
          <h2>Risk and sensitivity</h2>
          <select aria-label="Scenario" value={selected} onChange={e => { setSelected(e.target.value); setAnalysis(null) }}>
            {scenarios.map(s => <option key={s.id} value={s.id}>{s.name}</option>)}
          </select>
          {inputs.filter(r => r.kind === 'uncertain').map(r => <Distribution key={r.slug} slug={r.slug} value={ranges[r.slug]}
            onChange={next => { setRanges({ ...ranges, [r.slug]: next }); setAnalysis(null) }} />)}
          <button disabled={busy || !output} onClick={analyse}>Analyse</button>
          {analysis && <>
            {summary
              ? <p>Mean <b>{fmt(summary.mean)}</b>. 90% range <b>{fmt(summary.p5)}</b> to <b>{fmt(summary.p95)}</b>. Chance below zero: <b>{(analysis.mc.probability_below[output] * 100).toFixed(1)}%</b>.</p>
              : <p>{output} was never defined in these runs.</p>}
            {analysis.mc.failed_runs > 0 && <p className="error">{analysis.mc.failed_runs} runs failed and are excluded.</p>}
            <h3>Effect of a ±10% change</h3>
            <Bars items={analysis.sens.items.map(i => [label(i.variable), i.swing])} />
          </>}
        </section>

        <section data-v="ai">
          <h2>Explain my results</h2>
          <p>Sends your scenario names, formulas and numbers to Anthropic's Claude. The engine does the calculating.</p>
          <button disabled={busy} onClick={explain}>Explain my scenarios</button>
          {story?.error && <p className="error" role="alert">{story.error}</p>}
          {typeof story === 'string' && <><p className="story">{story}</p><small>Written by AI. Check it against the figures above.</small></>}
        </section>
      </>}
      </main>
    </div>
  )
}
