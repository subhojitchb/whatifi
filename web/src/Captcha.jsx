import { useEffect, useState } from 'react'
import { api } from './api.js'

async function solve(challenge, bits, live) {
  const text = new TextEncoder()
  for (let start = 0; live(); start += 256) {
    const hashes = await Promise.all(Array.from({ length: 256 }, (_, i) => crypto.subtle.digest('SHA-256', text.encode(`${challenge}.${start + i}`))))
    const hit = hashes.findIndex(h => new DataView(h).getUint32(0) >>> (32 - bits) === 0)
    if (hit >= 0) return `${challenge}.${start + hit}`
  }
}

export default function Captcha({ onToken }) {
  const [state, setState] = useState('idle')

  useEffect(() => {
    // If the server has no check (or cannot be asked), do not block the form; the server still decides.
    let live = true
    api('/auth/challenge').then(p => { if (live && !p.bits) { setState('off'); onToken('') } })
      .catch(() => { if (live) { setState('off'); onToken('') } })
    return () => { live = false }
  }, [onToken])

  const tick = async () => {
    setState('working')
    try {
      const { challenge, bits } = await api('/auth/challenge') // fresh, so it cannot have expired
      const token = await solve(challenge, bits, () => true)
      setState('done'); onToken(token)
    } catch { setState('failed') }
  }

  if (state === 'off') return null
  return (
    <label className={`robot ${state}`}>
      <input type="checkbox" checked={state === 'done'} disabled={state === 'working' || state === 'done'} onChange={tick} />
      <span className="box" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M5 12.5l4.5 4.5L19 7.5" /></svg></span>
      <span role="status">{{ idle: 'I’m not a robot', working: 'Checking…', done: 'Verified', failed: 'Failed. Tap to retry.' }[state]}</span>
    </label>
  )
}
