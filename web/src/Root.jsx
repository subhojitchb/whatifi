import { useEffect, useState } from 'react'
import Landing from './Landing.jsx'
import { api } from './api.js'
import App from './App.jsx'

export default function Root() {
  const [signedIn, setSignedIn] = useState(() => !!sessionStorage.getItem('token'))
  const [form, setForm] = useState({ email: '', password: '' })
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [showForm, setShowForm] = useState(false)

  useEffect(() => {
    const out = () => setSignedIn(false)
    window.addEventListener('signed-out', out)
    return () => window.removeEventListener('signed-out', out)
  }, [])

  const submit = async path => {
    if (path.endsWith('register') && form.password.length < 10) return setError('Use a password of at least 10 characters.')
    setBusy(true); setError('')
    try {
      const { token } = await api(path, form)
      sessionStorage.setItem('token', token)
      setForm({ email: '', password: '' }); setSignedIn(true)
    } catch (e) { setError(e.message) } finally { setBusy(false) }
  }

  const logout = async () => {
    await api('/auth/logout', {}).catch(() => {})
    sessionStorage.removeItem('token'); setSignedIn(false)
  }

  if (signedIn) return <App onLogout={logout} />
  return (
    <Landing onStart={() => { setShowForm(true); window.scrollTo({ top: 0, behavior: 'smooth' }) }}>
      {showForm && <div className="auth">
      <section>
        <form className="grid" onSubmit={e => { e.preventDefault(); submit('/auth/login') }}>
          {['email', 'password'].map(k => <label key={k}>{k === 'email' ? 'Email' : 'Password'}<input aria-label={k} type={k} required value={form[k]}
            onChange={e => setForm({ ...form, [k]: e.target.value })} /></label>)}
          <div>
            <button disabled={busy}>Log in</button>
            <button type="button" className="ghost" disabled={busy} onClick={() => submit('/auth/register')}>Sign up</button>
          </div>
        </form>
        <p>New passwords need at least 10 characters.</p>
        {error && <p className="error" role="alert">{error}</p>}
      </section>
      </div>}
    </Landing>
  )
}
