const STEPS = [['Model', 'Describe your decision with variables and formulas. Know exactly how every number is made.'],
  ['Branch', 'Try hiring, waiting or cutting back side by side, without losing your starting point.'],
  ['Simulate', 'See the likely range, not one hopeful guess, and the chance of falling below zero.'],
  ['Understand', 'Find the assumption that moves your result the most.']]

export default function Landing({ onStart, children }) {
  return (
    <div className="landing">
      <nav className="top">
        <span className="word"><img src="/icon.png" alt="" />WHATIFI</span>
        <a href="#product">How it works</a>
        <button onClick={onStart}>Sign in</button>
      </nav>
      <div className="hero">
        <h1>Explore the consequences <br />of <em>your decisions.</em></h1>
        <p>Model it. Test it. Understand what could happen, before it does.</p>
        <button className="big" onClick={onStart}>Get started</button>
      </div>
      {children}
      <figure className="shot"><img src="/product.png" alt="The WHATIFI workspace comparing two scenarios" /></figure>
      <div className="info" id="product">
        {STEPS.map(([title, text]) => <article key={title}><h2>{title}.</h2><p>{text}</p></article>)}
      </div>
    </div>
  )
}
