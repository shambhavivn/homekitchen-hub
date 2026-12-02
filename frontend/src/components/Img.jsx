import { useEffect, useState } from 'react'
import { E } from '../lib/constants.js'

// Tries the photo first (dish.jpg), then the matching drawing (dish.svg), then a placeholder.
export default function Img({ src, alt, className = '', fallback = E.salad }) {
  const [attempt, setAttempt] = useState(0)
  useEffect(() => {
    setAttempt(0)
  }, [src])
  const options = src ? [...new Set([src, src.replace(/\.(jpe?g|png|webp)$/i, '.svg')])] : []
  const current = options[attempt]

  if (!current) {
    if (fallback === null) return null
    return <div className={`ph-bg grid place-items-center text-5xl ${className}`}>{fallback}</div>
  }
  return (
    <img
      key={current}
      src={current}
      alt={alt}
      loading="lazy"
      onError={() => setAttempt((a) => a + 1)}
      className={`object-cover ${className}`}
    />
  )
}