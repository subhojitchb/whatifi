import { useEffect, useState } from 'react'
import Captcha from './Captcha.jsx'
import { Mark, ThemeToggle } from './Fx.jsx'

const QUESTIONS = ['What if you log in?', 'What if you hired one more person?', 'What if sales dipped 20%?', 'What if you waited till June?']

export default function Auth({ error, busy, onSubmit, onBack, onClear }) {
  const [mode, setMode] = useState('login')
  const [form, setForm] = useState({ email: '', password: '' })
  const [show, setShow] = useState(false)
  const [focus, setFocus] = useState('')
  const [q, setQ] = useState(0)
  const [token, setToken] = useState(null) // null: not solved yet
  const [attempt, setAttempt] = useState(0)
  useEffect(() => { const t = setInterval(() => setQ(n => (n + 1) % QUESTIONS.length), 3200); return () => clearInterval(t) }, [])

  const signup = mode === 'register'
  const length = form.password.length
  const hint = focus === 'password' ? (show ? 'Okay, now we can both see it.' : 'Not looking. Promise.') : focus === 'email' ? 'Good start.' : QUESTIONS[q]
  const field = (key, label, type) => (
    <label className="float">
      <input aria-label={key} type={type} placeholder=" " required value={form[key]} autoComplete={key === 'email' ? 'email' : signup ? 'new-password' : 'current-password'}
        onFocus={() => setFocus(key)} onBlur={() => setFocus('')} onChange={e => setForm({ ...form, [key]: e.target.value })} />
      <span>{label}</span>
    </label>
  )

  return (
    <div className="gate">
      <svg className="paths" viewBox="0 0 1200 800" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
        {['M-20 400 C250 400 230 130 620 110 S1000 200 1230 90', 'M-20 400 C280 400 330 700 640 700 S1000 560 1230 690', 'M-20 400 C200 400 260 260 420 250 S520 40 760 -20']
          .map((d, i) => <g key={d} style={{ '--i': i }}><path id={`p${i}`} d={d} /><circle r="5"><animateMotion dur={`${9 + i * 3}s`} repeatCount="indefinite"><mpath href={`#p${i}`} /></animateMotion></circle></g>)}
      </svg>
      <button className="back" onClick={onBack}>← Back</button>
      <div className="corner"><ThemeToggle /></div>
      <div className={`orbiter ${focus}`}><Mark alt="WHATIFI" /></div>
      <p className="quip" key={hint} aria-live="polite">{hint}</p>
      <h1>{signup ? 'Create your account' : 'Welcome back'}</h1>

      <div className="switch" role="tablist" data-mode={mode}>
        {[['login', 'Log in'], ['register', 'Sign up']].map(([id, text]) =>
          <button key={id} role="tab" type="button" aria-selected={mode === id} onClick={() => { setMode(id); onClear() }}>{text}</button>)}
      </div>

      <form className={error ? 'shake' : ''} onSubmit={async e => {
        e.preventDefault()
        await onSubmit(`/auth/${mode}`, { ...form, ...(token && { captcha: token }) })
        setToken(null); setAttempt(n => n + 1) // each tick can be used only once
      }}>
        {field('email', 'Email', 'email')}
        <div className="secret">
          {field('password', 'Password', show ? 'text' : 'password')}
          <button type="button" aria-pressed={show} onClick={() => setShow(!show)}>{show ? 'Hide' : 'Show'}</button>
        </div>
        {signup && <div className="strength" role="status">
          {Array.from({ length: 10 }, (_, i) => <i key={i} className={i < length ? 'on' : ''} />)}
          <span>{length >= 10 ? 'Long enough' : `${10 - length} more characters`}</span>
        </div>}
        {error && <p className="error" role="alert">{error}</p>}
        <Captcha key={attempt} onToken={setToken} />
        <button className="submit" disabled={busy || token === null}>{busy ? <span className="spin" aria-label="Working" /> : signup ? 'Sign up' : 'Log in'}</button>
      </form>
    </div>
  )
}
