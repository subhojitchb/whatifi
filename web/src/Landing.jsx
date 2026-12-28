const ROWS = [['initial_capital', 'Fixed', '500000'], ['revenue', 'Uncertain', '80000'], ['operating_expenses', 'Decision', '50000'],
  ['profit', 'Derived', 'revenue - operating_expenses'], ['cash_runway', 'Derived', 'initial_capital / monthly_burn']]

const tilt = e => {
  const box = e.currentTarget.getBoundingClientRect()
  e.currentTarget.style.setProperty('--ry', `${((e.clientX - box.left) / box.width - 0.5) * 7}deg`)
  e.currentTarget.style.setProperty('--rx', `${(0.5 - (e.clientY - box.top) / box.height) * 5}deg`)
}
const rest = e => { e.currentTarget.style.setProperty('--ry', '0deg'); e.currentTarget.style.setProperty('--rx', '0deg') }

export default function Landing({ onStart, children }) {
  return (
    <div className="landing">
      <div className="ribbon" aria-hidden="true" /><div className="ribbon two" aria-hidden="true" />
      <nav className="top">
        <span className="word"><img src="/logo.png" alt="" />WHATIFI</span>
        <div><a href="#product">Product</a><a href="#cases">Use cases</a></div>
        <button className="ink" onClick={onStart}>Log in / Sign up</button>
      </nav>
      <div className="hero">
        <span className="pill">WHATIFI</span>
        <h1><span>Explore the consequences</span><span>of <em>your decisions.</em></span></h1>
        <p>A simulation platform to model, test and understand what could happen, before it actually does.</p>
        <button className="ink big" onClick={onStart}>Get started →</button>
        <a className="soft" href="#product">See how it works</a>
      </div>
      {children}
      <div className="stage" onPointerMove={tilt} onPointerLeave={rest} aria-label="Preview of the model editor" role="img">
        <div className="laptop">
          <div className="screen">
            <h2>Model</h2>
            {ROWS.map(([name, kind, value], i) => <div className="preview" key={name} style={{ '--i': i }}><span>{name}</span><span>{kind}</span><span>{value}</span></div>)}
          </div>
          <div className="base" />
        </div>
      </div>
      <div className="info" id="product">
        {[['Model', 'Define variables and formulas.'], ['Branch', 'Compare choices side by side.'], ['Simulate', 'See ranges and the chance of a loss.'], ['Understand', 'Find what moves the result most.']]
          .map(([title, text]) => <article key={title}><h3>{title}</h3><p>{text}</p></article>)}
      </div>
      <div className="info" id="cases">
        {[['Hiring', 'Can profit absorb another salary?'], ['Expansion', 'What if revenue falls short?'], ['Runway', 'How long does the money last?']]
          .map(([title, text]) => <article key={title}><h3>{title}</h3><p>{text}</p></article>)}
      </div>
    </div>
  )
}
