import { useEffect, useState } from 'react'
import Auth from './Auth.jsx'
import Landing from './Landing.jsx'
import { api } from './api.js'
import App from './App.jsx'

export default function Root() {
  const [signedIn, setSignedIn] = useState(() => !!sessionStorage.getItem('token'))
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [showForm, setShowForm] = useState(false)

  useEffect(() => {
    const out = () => setSignedIn(false)
    window.addEventListener('signed-out', out)
    return () => window.removeEventListener('signed-out', out)
  }, [])

  const submit = async (path, form) => {
    if (path.endsWith('register') && form.password.length < 10) return setError('Use a password of at least 10 characters.')
    setBusy(true); setError('')
    try {
      const { token } = await api(path, form)
      sessionStorage.setItem('token', token)
      setShowForm(false); setSignedIn(true)
    } catch (e) { setError(e.message) } finally { setBusy(false) }
  }

  const logout = async () => {
    await api('/auth/logout', {}).catch(() => {})
    sessionStorage.removeItem('token'); setSignedIn(false)
  }

  if (signedIn) return <App onLogout={logout} />
  return (
    showForm
      ? <Auth error={error} busy={busy} onSubmit={submit} onClear={() => setError('')} onBack={() => { setShowForm(false); setError('') }} />
      : <Landing onStart={() => { setShowForm(true); window.scrollTo(0, 0) }} />
  )
}
