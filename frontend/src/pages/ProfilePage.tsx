/**
 * Страница профиля аллергика.
 * Выбор аллергенов и чувствительности.
 */
import { motion } from 'framer-motion'
import { useAppStore, type AllergenType } from '@/store/app.store'

const ALLERGENS: { key: AllergenType; label: string; emoji: string; season: string }[] = [
  { key: 'birch',    label: 'Берёза',    emoji: '🌲', season: 'апр–май' },
  { key: 'alder',    label: 'Ольха',     emoji: '🌿', season: 'мар–апр' },
  { key: 'ash',      label: 'Ясень',     emoji: '🍃', season: 'апр–май' },
  { key: 'grass',    label: 'Злаковые',  emoji: '🌾', season: 'июн–авг' },
  { key: 'wormwood', label: 'Полынь',    emoji: '🌱', season: 'июл–сен' },
  { key: 'ragweed',  label: 'Амброзия',  emoji: '🌻', season: 'авг–сен' },
]

export function ProfilePage() {
  const { profile, setProfile } = useAppStore()

  const toggleAllergen = (key: AllergenType) => {
    const current = profile.allergens
    const updated = current.includes(key)
      ? current.filter(a => a !== key)
      : [...current, key]
    setProfile({ allergens: updated })
  }

  return (
    <div className="h-full overflow-y-auto px-4 pt-6 pb-4 flex flex-col gap-5">
      <div>
        <h1 className="text-xl font-semibold text-white mb-1">Профиль аллергика</h1>
        <p className="text-sm text-slate-400">Выберите ваши аллергены — карта и маршруты адаптируются</p>
      </div>

      {/* Аллергены */}
      <div>
        <h2 className="text-sm font-medium text-slate-400 uppercase tracking-wider mb-3">
          Мои аллергены
        </h2>
        <div className="grid grid-cols-2 gap-2">
          {ALLERGENS.map((a, i) => {
            const active = profile.allergens.includes(a.key)
            return (
              <motion.button
                key={a.key}
                initial={{ opacity: 0, scale: 0.95 }}
                animate={{ opacity: 1, scale: 1 }}
                transition={{ delay: i * 0.05 }}
                onClick={() => toggleAllergen(a.key)}
                className={`glass-panel p-3.5 text-left transition-all duration-200 active:scale-95
                  ${active
                    ? 'border-green-500/60 bg-green-500/15 ring-1 ring-green-500/30'
                    : 'border-slate-700/50 hover:border-slate-600/70'}`}
              >
                <div className="text-2xl mb-2">{a.emoji}</div>
                <div className={`font-medium text-sm ${active ? 'text-green-400' : 'text-white'}`}>
                  {a.label}
                </div>
                <div className="text-xs text-slate-500 mt-0.5">{a.season}</div>
              </motion.button>
            )
          })}
        </div>
      </div>

      {/* Чувствительность */}
      <div>
        <h2 className="text-sm font-medium text-slate-400 uppercase tracking-wider mb-3">
          Чувствительность
        </h2>
        <div className="glass-panel p-4">
          <div className="flex justify-between text-xs text-slate-400 mb-3">
            <span>Слабая</span>
            <span className="text-white font-medium">{
              ['', 'Слабая', 'Лёгкая', 'Средняя', 'Высокая', 'Острая'][profile.sensitivity]
            }</span>
            <span>Острая</span>
          </div>
          <div className="flex gap-2">
            {[1, 2, 3, 4, 5].map(level => (
              <button
                key={level}
                onClick={() => setProfile({ sensitivity: level })}
                className={`flex-1 h-2 rounded-full transition-all duration-200
                  ${level <= profile.sensitivity ? 'bg-green-500' : 'bg-slate-600'}`}
              />
            ))}
          </div>
          <p className="text-xs text-slate-500 mt-3">
            Влияет на порог уведомлений и расчёт безопасного маршрута
          </p>
        </div>
      </div>

      {/* Уведомления */}
      <div>
        <h2 className="text-sm font-medium text-slate-400 uppercase tracking-wider mb-3">
          Уведомления
        </h2>
        <div className="glass-panel p-4">
          <p className="text-sm text-slate-400">
            Push-уведомления при превышении уровня пыльцы в вашем районе —
            <span className="text-slate-300"> скоро</span>
          </p>
        </div>
      </div>
    </div>
  )
}
