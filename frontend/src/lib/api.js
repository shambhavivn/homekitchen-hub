const BASE = import.meta.env.VITE_API_URL ?? ''

export async function api(path, options = {}) {
  const res = await fetch(`${BASE}/api/v1${path}`, options)
  if (!res.ok) {
    const body = await res.json().catch(() => ({}))
    throw new Error(body.detail ?? 'Something went wrong')
  }
  return res.json()
}

export const rupees = (paise) => '\u20B9' + Math.round(paise / 100).toLocaleString('en-IN')