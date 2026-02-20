/**
 * Горизонтальный переключатель типа аллергена на карте.
 */
import { motion } from 'framer-motion'
import { useAppStore, type AllergenType } from '@/store/app.store'

const OPTIONS: { key: AllergenType; label: string; emoji: string }[] = [
  { key: 'total',    label: 'Все',      emoji: '🌿' },
  { key: 'birch',    label: 'Берёза',   emoji: '🌲' },
  { key: 'grass',    label: 'Злаки',    emoji: '🌾' },
  { key: 'wormwood', label: 'Полынь',   emoji: '🌱' },
  { key: 'ragweed',  label: 'Амброзия', emoji: '🌻' },
]

export function AllergenSelector() {
  const { activeAllergen, setActiveAllergen } = useAppStore()

  return (
    <div className="glass-panel px-2 py-1.5 flex gap-1 overflow-x-auto no-scrollbar">
      {OPTIONS.map(opt => {
        const active = activeAllergen === opt.key
        return (
          <button
            key={opt.key}
            onClick={() => setActiveAllergen(opt.key)}
            className={`relative flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-sm
              whitespace-nowrap transition-colors duration-200
              ${active ? 'text-white' : 'text-slate-400 hover:text-slate-200'}`}
          >
            {active && (
              <motion.div
                layoutId="allergen-pill"
                className="absolute inset-0 bg-green-500/25 rounded-lg border border-green-500/40"
                transition={{ type: 'spring', stiffness: 400, damping: 30 }}
              />
            )}
            <span className="relative">{opt.emoji}</span>
            <span className="relative font-medium">{opt.label}</span>
          </button>
        )
      })}
    </div>
  )
}
