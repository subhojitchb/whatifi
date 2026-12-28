import { num } from './api.js'

const FIELDS = {
  uniform: ['low', 'high'], triangular: ['low', 'high'], normal: ['mean', 'std'],
  fixed: ['value'], categorical: ['values', 'probabilities'],
}

export default function Distribution({ slug, value = {}, onChange }) {
  return (
    <div className="var">
      <span>{slug}</span>
      <select aria-label={`${slug} distribution`} value={value.type ?? ''} onChange={e => onChange({ type: e.target.value })}>
        <option value="">scenario value</option>
        {Object.keys(FIELDS).map(t => <option key={t}>{t}</option>)}
      </select>
      {(FIELDS[value.type] ?? []).map(k => <input key={k} aria-label={`${slug} ${k}`} value={value[k] ?? ''}
        placeholder={k === 'values' ? 'values: 60000, 80000' : k === 'probabilities' ? 'probabilities: 0.3, 0.7' : k}
        onChange={e => onChange({ ...value, [k]: e.target.value })} />)}
    </div>
  )
}

export function buildDistributions(rows, settings, base) {
  return Object.fromEntries(rows.filter(r => settings[r.slug]?.type).map(({ slug }) => {
    const { type } = settings[slug]
    const spec = { type }
    for (const key of FIELDS[type]) {
      const text = settings[slug][key] ?? ''
      spec[key] = type === 'categorical'
        ? text.split(',').map(v => num(v, `${slug} ${key}`))
        : num(text, `${slug} ${key}`)
    }
    // A triangular distribution peaks at the scenario's own value.
    if (type === 'triangular') spec.mode = base[slug]
    return [slug, spec]
  }))
}
