import { Link } from 'react-router-dom'
import Img from './Img.jsx'
import { rupees } from '../lib/api.js'
import { E } from '../lib/constants.js'

export default function KitchenCard({ kitchen: k }) {
  return (
    <Link
      to={`/kitchens/${k.id}`}
      className="group block overflow-hidden rounded-2xl bg-white shadow-sm ring-1 ring-black/5 transition duration-300 hover:-translate-y-1 hover:shadow-xl"
    >
      <div className="relative aspect-[16/10] overflow-hidden">
        <Img
          src={k.cover_image}
          alt={k.kitchen_name}
          className="h-full w-full transition duration-500 group-hover:scale-105"
        />
        {k.cuisine && (
          <span className="absolute left-3 top-3 rounded-full bg-white/90 px-3 py-1 text-xs font-bold text-brand">
            {k.cuisine}
          </span>
        )}
      </div>
      <div className="space-y-1 p-4">
        <div className="flex items-start justify-between gap-2">
          <h3 className="text-lg font-extrabold leading-tight">{k.kitchen_name}</h3>
          {k.rating_avg > 0 && (
            <span className="shrink-0 rounded-lg bg-brand px-2 py-1 text-xs font-bold text-white">
              {E.star} {k.rating_avg.toFixed(1)}
            </span>
          )}
        </div>
        <p className="line-clamp-2 text-sm text-ink/70">{k.description ?? 'Fresh home-style meals.'}</p>
        <div className="flex items-center gap-3 pt-2 text-sm font-semibold text-ink/80">
          <span>{E.pin} {k.area}</span>
          {k.prep_minutes && <span>{E.clock} {k.prep_minutes} min</span>}
          {k.starting_price_paise && (
            <span className="ml-auto text-brand">From {rupees(k.starting_price_paise)}</span>
          )}
        </div>
      </div>
    </Link>
  )
}