export default function Logo() {
  return (
    <span className="flex items-center gap-2">
      <img src="/logo.svg" alt="" className="h-9 w-9" />
      <span className="text-xl font-extrabold tracking-tight">
        <span className="text-ink">Everything</span>
        <span className="text-brand">Healthy</span>
      </span>
    </span>
  )
}