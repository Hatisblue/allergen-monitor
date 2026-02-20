/**
 * Страница маршрутизатора.
 * Поля "Откуда" / "Куда" → 3 варианта маршрута (fast/balanced/safe).
 */
import { useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { MapPin, Navigation, Leaf, Zap, Scale } from 'lucide-react'
import { useRoutes, type RouteVariant } from '@/api/allergik.api'
import { useAppStore } from '@/store/app.store'
import { AddressInput } from '@/components/AddressInput'

const ROUTE_ICONS = {
  fast: <Zap className="w-4 h-4 text-blue-400" />,
  balanced: <Scale className="w-4 h-4 text-yellow-400" />,
  safe: <Leaf className="w-4 h-4 text-green-400" />,
}

const ROUTE_LABELS = {
  fast: 'Быстрый',
  balanced: 'Баланс',
  safe: 'Безопасный',
}

const ROUTE_COLORS = {
  fast: 'border-blue-500/40 bg-blue-500/10',
  balanced: 'border-yellow-500/40 bg-yellow-500/10',
  safe: 'border-green-500/40 bg-green-500/10',
}

function PollenBar({ value, max = 100 }: { value: number; max?: number }) {
  const pct = Math.min((value / max) * 100, 100)
  const color = pct < 30 ? 'bg-green-500' : pct < 60 ? 'bg-yellow-500' : 'bg-red-500'
  return (
    <div className="w-full h-1.5 bg-slate-700 rounded-full overflow-hidden">
      <motion.div
        className={`h-full rounded-full ${color}`}
        initial={{ width: 0 }}
        animate={{ width: `${pct}%` }}
        transition={{ duration: 0.6, ease: 'easeOut' }}
      />
    </div>
  )
}

export function RoutePage() {
  const { routeOrigin, routeDest, setRouteOrigin, setRouteDest, activeAllergen } = useAppStore()
  const [selectedRoute, setSelectedRoute] = useState<string | null>(null)
  const { mutate: calculateRoutes, data: routeResult, isPending, error } = useRoutes()

  const canCalculate = routeOrigin && routeDest

  const handleCalculate = () => {
    if (!canCalculate) return
    calculateRoutes({
      origin_lat: routeOrigin.lat,
      origin_lon: routeOrigin.lon,
      dest_lat: routeDest.lat,
      dest_lon: routeDest.lon,
      allergen: activeAllergen,
    })
    setSelectedRoute(null)
  }

  return (
    <div className="h-full overflow-y-auto px-4 pt-6 pb-4 gap-4 flex flex-col">
      <div>
        <h1 className="text-xl font-semibold text-white mb-1">Маршрут</h1>
        <p className="text-sm text-slate-400">Построим путь с минимальной нагрузкой пыльцы</p>
      </div>

      {/* Поля ввода */}
      <div className="glass-panel p-4 flex flex-col gap-3">
        <div className="flex items-center gap-3">
          <div className="w-7 h-7 rounded-full bg-blue-500 flex items-center justify-center flex-shrink-0">
            <MapPin className="w-3.5 h-3.5 text-white" />
          </div>
          <AddressInput
            placeholder="Откуда"
            value={routeOrigin?.label ?? ''}
            onChange={(address, coords) => {
              if (coords) setRouteOrigin({ ...coords, label: address })
              else setRouteOrigin(null)
            }}
          />
        </div>

        {/* Вертикальная линия */}
        <div className="ml-3.5 w-px h-4 bg-slate-600" />

        <div className="flex items-center gap-3">
          <div className="w-7 h-7 rounded-full bg-green-500 flex items-center justify-center flex-shrink-0">
            <Navigation className="w-3.5 h-3.5 text-white" />
          </div>
          <AddressInput
            placeholder="Куда"
            value={routeDest?.label ?? ''}
            onChange={(address, coords) => {
              if (coords) setRouteDest({ ...coords, label: address })
              else setRouteDest(null)
            }}
          />
        </div>
      </div>

      {/* Кнопка расчёта */}
      <button
        onClick={handleCalculate}
        disabled={!canCalculate || isPending}
        className="w-full py-3.5 rounded-xl bg-green-500 hover:bg-green-400 disabled:bg-slate-700 disabled:text-slate-500
                   text-white font-semibold transition-all duration-200 active:scale-95"
      >
        {isPending ? 'Считаем маршруты...' : 'Найти маршрут'}
      </button>

      {/* Ошибка */}
      {error && (
        <div className="glass-panel px-4 py-3 text-sm text-red-400 border border-red-500/30">
          {error.message}
        </div>
      )}

      {/* Варианты маршрутов */}
      <AnimatePresence>
        {routeResult?.routes.map((route: RouteVariant, i: number) => (
          <motion.div
            key={route.mode}
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -10 }}
            transition={{ delay: i * 0.08 }}
            onClick={() => setSelectedRoute(route.mode)}
            className={`glass-panel p-4 cursor-pointer border transition-all duration-200
              ${ROUTE_COLORS[route.mode]}
              ${selectedRoute === route.mode ? 'ring-1 ring-white/20' : ''}`}
          >
            <div className="flex items-center justify-between mb-3">
              <div className="flex items-center gap-2">
                {ROUTE_ICONS[route.mode]}
                <span className="font-semibold text-white">{ROUTE_LABELS[route.mode]}</span>
              </div>
              {route.pollen_reduction_pct > 0 && (
                <span className="text-xs font-medium text-green-400 bg-green-500/15 px-2 py-0.5 rounded-full">
                  −{route.pollen_reduction_pct}% пыльцы
                </span>
              )}
            </div>

            <div className="flex gap-4 text-sm text-slate-300 mb-3">
              <span><span className="text-white font-medium">{route.length_km}</span> км</span>
              <span><span className="text-white font-medium">{route.duration_min}</span> мин</span>
            </div>

            <div className="flex items-center gap-2 text-xs text-slate-400">
              <Leaf className="w-3 h-3" />
              <span>Уровень пыльцы</span>
            </div>
            <PollenBar value={route.pollen_index} max={50} />
          </motion.div>
        ))}
      </AnimatePresence>

      {/* Погода во время расчёта */}
      {routeResult?.weather_info && (
        <div className="glass-panel-light px-4 py-3 text-xs text-slate-400 flex gap-4">
          <span>🌡️ {routeResult.weather_info.temp}°C</span>
          <span>💨 {routeResult.weather_info.wind_speed} м/с</span>
          <span>💧 {routeResult.weather_info.humidity}%</span>
        </div>
      )}
    </div>
  )
}
