import { Link } from 'react-router-dom'
import Img from './Img.jsx'
import { rupees } from '../lib/api.js'

export function VegMark({ veg }) {
  const border = veg ? 'border-green-600' : 'border-red-600'
  const dot = veg ? 'bg-green-600' : 'bg-red-600'
  return (
    <span
      className={`mt-0.5 inline-grid h-4 w-4 shrink-0 place-items-center rounded-sm border-2 ${border}`}
      title={veg ? 'Veg' : 'Non-veg'}
    >
      <span className={`h-2 w-2 rounded-full ${dot}`} />
    </span>
  )
}

export default function DishCard({ dish: d, kitchen }) {
  return (
    <Link
      to={`/kitchens/${d.chef_id}`}
      className="group block w-56 shrink-0 snap-start overflow-hidden rounded-2xl bg-white shadow-sm ring-1 ring-black/5 transition duration-300 hover:-translate-y-1 hover:shadow-xl"
    >
      <div className="aspect-[4/3] overflow-hidden">
        <Img src={d.image_url} alt={d.name} className="h-full w-full transition duration-500 group-hover:scale-105" />
      </div>
      <div className="space-y-1 p-3">
        <div className="flex items-start gap-2">
          <VegMark veg={d.is_veg} />
          <h3 className="line-clamp-2 text-sm font-extrabold leading-snug">{d.name}</h3>
        </div>
        {kitchen && <p className="truncate text-xs text-ink/60">{kitchen}</p>}
        <div className="flex items-center justify-between pt-1">
          <span className="font-extrabold text-brand">{rupees(d.price_paise)}</span>
          {d.calories && <span className="text-xs font-semibold text-ink/50">{d.calories} kcal</span>}
        </div>
      </div>
    </Link>
  )
}