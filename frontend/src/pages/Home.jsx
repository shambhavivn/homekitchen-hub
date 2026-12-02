import { useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { api } from '../lib/api.js'
import { CUISINES, E } from '../lib/constants.js'
import KitchenCard from '../components/KitchenCard.jsx'
import DishCard from '../components/DishCard.jsx'

// Mix dishes from different kitchens, so the row has variety.
function interleave(dishes) {
  const byChef = {}
  dishes.forEach((d) => {
    ;(byChef[d.chef_id] ??= []).push(d)
  })
  const lists = Object.values(byChef)
  const out = []
  for (let i = 0; lists.some((l) => i < l.length); i++) {
    lists.forEach((l) => l[i] && out.push(l[i]))
  }
  return out
}

export default function Home() {
  const [params, setParams] = useSearchParams()
  const area = params.get('area') ?? ''
  const cuisine = params.get('cuisine') ?? ''
  const q = params.get('q') ?? ''
  const [text, setText] = useState(q)
  const [kitchens, setKitchens] = useState(null)
  const [dishes, setDishes] = useState([])
  const [error, setError] = useState('')

  useEffect(() => {
    setText(q)
  }, [q])

  useEffect(() => {
    api('/dishes')
      .then((data) => setDishes(interleave(data).slice(0, 10)))
      .catch(() => {})
  }, [])

  useEffect(() => {
    let cancelled = false
    setKitchens(null)
    setError('')
    const query = new URLSearchParams()
    if (area) query.set('area', area)
    if (cuisine) query.set('cuisine', cuisine)
    if (q) query.set('q', q)
    api(`/chefs?${query}`)
      .then((data) => !cancelled && setKitchens(data))
      .catch((e) => !cancelled && setError(e.message))
    return () => {
      cancelled = true
    }
  }, [area, cuisine, q])

  function update(key, value) {
    const next = new URLSearchParams(params)
    if (value) next.set(key, value)
    else next.delete(key)
    setParams(next)
  }

  const filtered = area || cuisine || q
  const kitchenNames = Object.fromEntries((kitchens ?? []).map((k) => [k.id, k.kitchen_name]))

  return (
    <>
      <section className="hero-art relative text-white">
        <div className="mx-auto max-w-2xl px-4 py-16 text-center sm:py-24">
          <p className="mb-4 inline-block rounded-full bg-white/15 px-4 py-1 text-sm font-bold">
            {E.leaf} Fresh from neighbourhood kitchens
          </p>
          <h1 className="text-4xl font-extrabold leading-tight sm:text-5xl">
            Home-cooked. Wholesome. <span className="text-lime">Delivered.</span>
          </h1>
          <form
            onSubmit={(e) => {
              e.preventDefault()
              update('q', text.trim())
            }}
            className="mx-auto mt-8 flex max-w-xl overflow-hidden rounded-full bg-white p-1.5 shadow-xl"
          >
            <input
              value={text}
              onChange={(e) => setText(e.target.value)}
              placeholder="Search for a dish or a kitchen..."
              aria-label="Search"
              className="min-w-0 flex-1 bg-transparent px-4 text-ink outline-none"
            />
            <button className="rounded-full bg-brand px-6 py-3 font-bold text-white transition hover:bg-brand-dark active:scale-95">
              Search
            </button>
          </form>
        </div>
      </section>

      <div className="mx-auto max-w-6xl px-4 py-8">
        <h2 className="mb-4 text-xl font-extrabold">What are you craving?</h2>
        <div className="no-scrollbar -mx-4 flex gap-4 overflow-x-auto px-4 pb-2">
          {CUISINES.map((c) => {
            const active = cuisine === c.name
            return (
              <button
                key={c.name}
                onClick={() => update('cuisine', active ? '' : c.name)}
                aria-pressed={active}
                className="group flex w-24 shrink-0 flex-col items-center gap-2"
              >
                <span
                  className={`grid h-20 w-20 place-items-center rounded-full bg-white text-4xl shadow-sm ring-2 transition group-hover:-translate-y-1 group-active:scale-95 ${
                    active ? 'ring-brand' : 'ring-transparent'
                  }`}
                >
                  {c.icon}
                </span>
                <span className={`text-center text-xs font-bold ${active ? 'text-brand' : 'text-ink/80'}`}>
                  {c.name}
                </span>
              </button>
            )
          })}
        </div>

        {!filtered && dishes.length > 0 && (
          <section className="mt-8">
            <h2 className="mb-4 text-xl font-extrabold">Top picks for you</h2>
            <div className="no-scrollbar -mx-4 flex snap-x gap-4 overflow-x-auto px-4 pb-3">
              {dishes.map((d) => (
                <DishCard key={d.id} dish={d} kitchen={kitchenNames[d.chef_id]} />
              ))}
            </div>
          </section>
        )}

        <div className="mb-4 mt-8 flex items-center justify-between">
          <h2 className="text-xl font-extrabold">
            {area ? `Kitchens in ${area}` : 'Kitchens near you'}
            {kitchens && <span className="ml-2 text-base font-semibold text-ink/50">({kitchens.length})</span>}
          </h2>
          {filtered && (
            <button onClick={() => setParams({})} className="text-sm font-bold text-brand hover:underline">
              Clear filters
            </button>
          )}
        </div>

        {error && (
          <p className="rounded-xl bg-red-50 p-4 text-sm font-semibold text-red-700">
            Could not load kitchens: {error}. Is the backend running on port 8000?
          </p>
        )}

        {kitchens === null && !error && (
          <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {[0, 1, 2, 3, 4, 5].map((i) => (
              <div key={i} className="skeleton h-72" />
            ))}
          </div>
        )}

        {kitchens?.length === 0 && (
          <div className="py-16 text-center">
            <div className="text-5xl">{E.sad}</div>
            <p className="mt-3 font-bold">No kitchens match that yet.</p>
            <button onClick={() => setParams({})} className="mt-2 font-bold text-brand hover:underline">
              Show all kitchens
            </button>
          </div>
        )}

        {kitchens?.length > 0 && (
          <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {kitchens.map((k) => (
              <KitchenCard key={k.id} kitchen={k} />
            ))}
          </div>
        )}
      </div>
    </>
  )
}