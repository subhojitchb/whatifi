const W = 150, H = 54, GX = 44, GY = 14

export default function BranchGraph({ scenarios, selected, valueOf, onSelect }) {
  const nodes = {}
  let row = 0
  const place = (scenario, depth) => {
    nodes[scenario.id] = { scenario, x: 2 + depth * (W + GX), y: 2 + row * (H + GY) }
    const children = scenarios.filter(s => s.parent_id === scenario.id)
    children.forEach((child, i) => { if (i) row++; place(child, depth + 1) })
  }
  scenarios.filter(s => !s.parent_id).forEach(s => place(s, 0))
  const all = Object.values(nodes)
  const width = Math.max(0, ...all.map(n => n.x)) + W + 2
  const height = (row + 1) * (H + GY)

  return (
    <div className="graph">
      <svg width={width} height={height} role="group" aria-label="Scenario branches">
        {all.filter(n => n.scenario.parent_id).map(n => {
          const p = nodes[n.scenario.parent_id]
          const x1 = p.x + W, y1 = p.y + H / 2, y2 = n.y + H / 2
          return <path key={n.scenario.id} d={`M${x1} ${y1} C${x1 + GX / 2} ${y1} ${x1 + GX / 2} ${y2} ${n.x} ${y2}`} />
        })}
        {all.map(({ scenario: s, x, y }) => (
          <g key={s.id} role="button" tabIndex={0} aria-pressed={s.id === selected} onClick={() => onSelect(s.id)}
            onKeyDown={e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); onSelect(s.id) } }}>
            <rect x={x} y={y} width={W} height={H} rx="10" />
            <text x={x + 12} y={y + 21}>{s.name.length > 18 ? s.name.slice(0, 17) + '…' : s.name}</text>
            <text x={x + 12} y={y + 42}>{valueOf(s.id)}</text>
          </g>
        ))}
      </svg>
    </div>
  )
}
