export async function api(path, body) {
  const token = sessionStorage.getItem('token')
  const res = await fetch((import.meta.env.VITE_API_URL ?? '/api') + path, {
    method: body ? 'POST' : 'GET',
    headers: { ...(body && { 'content-type': 'application/json' }), ...(token && { authorization: `Bearer ${token}` }) },
    body: body && JSON.stringify(body),
  })
  if (res.status === 401 && token) {
    sessionStorage.removeItem('token')
    window.dispatchEvent(new Event('signed-out'))
  }
  const data = await res.json().catch(() => null)
  if (!res.ok || !data) throw new Error(data?.message ?? 'Cannot reach the API. Is it running?')
  return data
}

export function num(text, label) {
  if (String(text).trim() === '' || !Number.isFinite(Number(text))) throw new Error(`${label}: enter a number`)
  return Number(text)
}
