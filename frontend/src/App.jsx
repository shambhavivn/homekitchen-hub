import { Link, Route, Routes } from 'react-router-dom'
import Header from './components/Header.jsx'
import Home from './pages/Home.jsx'
import { E } from './lib/constants.js'

function ComingSoon() {
  return (
    <div className="mx-auto max-w-xl px-4 py-24 text-center">
      <div className="text-6xl">{E.plate}</div>
      <h1 className="mt-4 text-2xl font-extrabold">Menu page coming in the next step</h1>
      <Link to="/" className="mt-6 inline-block font-bold text-brand hover:underline">
        &larr; Back to kitchens
      </Link>
    </div>
  )
}

export default function App() {
  return (
    <div className="min-h-screen">
      <Header />
      <main>
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="*" element={<ComingSoon />} />
        </Routes>
      </main>
      <footer className="mt-12 border-t border-black/5 py-8 text-center text-sm text-ink/60">
        &copy; 2026 EverythingHealthy &middot; Home-cooked. Wholesome. Delivered.
      </footer>
    </div>
  )
}