import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import Logo from './Logo.jsx'
import { AREAS, E } from '../lib/constants.js'

export default function Header() {
  const [params] = useSearchParams()
  const navigate = useNavigate()
  const area = params.get('area') ?? ''

  function changeArea(value) {
    const next = new URLSearchParams(params)
    if (value) next.set('area', value)
    else next.delete('area')
    navigate({ pathname: '/', search: next.toString() })
  }

  return (
    <header className="sticky top-0 z-30 border-b border-black/5 bg-cream/85 backdrop-blur">
      <div className="mx-auto flex max-w-6xl items-center gap-3 px-4 py-3">
        <Link to="/" aria-label="EverythingHealthy home">
          <Logo />
        </Link>
        <label className="ml-auto flex items-center gap-1 rounded-full bg-white px-3 py-2 text-sm font-semibold shadow-sm ring-1 ring-black/5 sm:ml-6">
          <span aria-hidden>{E.pin}</span>
          <select
            value={area}
            onChange={(e) => changeArea(e.target.value)}
            className="bg-transparent outline-none"
            aria-label="Choose area"
          >
            <option value="">All Bengaluru</option>
            {AREAS.map((a) => (
              <option key={a} value={a}>{a}</option>
            ))}
          </select>
        </label>
        <div className="hidden flex-1 sm:block" />
        <button className="rounded-full bg-white px-4 py-2 text-sm shadow-sm ring-1 ring-black/5 transition hover:ring-brand" aria-label="Cart">
          {E.cart}
        </button>
        <button className="rounded-full bg-brand px-5 py-2 text-sm font-bold text-white transition hover:bg-brand-dark active:scale-95">
          Log in
        </button>
      </div>
    </header>
  )
}