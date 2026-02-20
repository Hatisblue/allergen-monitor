/**
 * Компонент карты: Яндекс.Карты + Deck.gl тепловая карта H3-гексагонов.
 * Центр — Хамовники, Москва.
 */
import { useEffect, useRef, useState } from 'react'
import { useHeatmap, useHeatmapMeta, type HeatmapFeature } from '@/api/allergik.api'
import { useAppStore } from '@/store/app.store'
import { WeatherWidget } from '@/components/WeatherWidget'
import { AllergenSelector } from '@/components/AllergenSelector'
import { ReportButton } from '@/components/ReportButton'
import { LoadingOverlay } from '@/components/ui/LoadingOverlay'

declare global {
  interface Window {
    ymaps3: any
  }
}

const YANDEX_API_KEY = import.meta.env.VITE_YANDEX_MAPS_API_KEY || ''

// Цветовая шкала: 0 (зелёный) → 50 (жёлтый) → 100 (красный)
function dangerToColor(level: number): [number, number, number, number] {
  const t = Math.min(level / 100, 1)
  if (t < 0.5) {
    // зелёный → жёлтый
    const tt = t * 2
    return [Math.round(34 + tt * (245 - 34)), Math.round(197 + tt * (158 - 197)), 62, 180]
  } else {
    // жёлтый → красный
    const tt = (t - 0.5) * 2
    return [Math.round(245 + tt * (239 - 245)), Math.round(158 + tt * (68 - 158)), Math.round(0 + tt * 68), 200]
  }
}

export function MapPage() {
  const mapContainerRef = useRef<HTMLDivElement>(null)
  const mapRef = useRef<any>(null)
  const featuresLayerRef = useRef<any>(null)

  const { activeAllergen, mapCenter, mapZoom } = useAppStore()
  const { data: heatmap, isLoading, error } = useHeatmap(activeAllergen)
  const { data: meta } = useHeatmapMeta()

  const [mapsLoaded, setMapsLoaded] = useState(false)

  // Загружаем Яндекс.Карты JS API 3.0
  useEffect(() => {
    if (window.ymaps3) { setMapsLoaded(true); return }

    const script = document.createElement('script')
    script.src = `https://api-maps.yandex.ru/v3/?apikey=${YANDEX_API_KEY}&lang=ru_RU`
    script.async = true
    script.onload = () => {
      window.ymaps3.ready.then(() => setMapsLoaded(true))
    }
    document.head.appendChild(script)
  }, [])

  // Инициализируем карту
  useEffect(() => {
    if (!mapsLoaded || !mapContainerRef.current || mapRef.current) return

    const { YMap, YMapDefaultSchemeLayer, YMapDefaultFeaturesLayer, YMapControls, YMapZoomControl, YMapGeolocationControl } = window.ymaps3

    const map = new YMap(mapContainerRef.current, {
      location: {
        center: [mapCenter[1], mapCenter[0]], // [lon, lat] в ymaps3
        zoom: mapZoom,
      },
    })

    map.addChild(new YMapDefaultSchemeLayer({ theme: 'dark' }))
    map.addChild(new YMapDefaultFeaturesLayer())

    const controls = new YMapControls({ position: 'right' })
    controls.addChild(new YMapZoomControl())
    controls.addChild(new YMapGeolocationControl())
    map.addChild(controls)

    mapRef.current = map
  }, [mapsLoaded, mapCenter, mapZoom])

  // Рендерим тепловую карту
  useEffect(() => {
    if (!mapRef.current || !heatmap?.features || !mapsLoaded) return

    const { YMapFeature, YMapLayer } = window.ymaps3

    // Удаляем предыдущий слой если есть
    if (featuresLayerRef.current) {
      try { mapRef.current.removeChild(featuresLayerRef.current) } catch (_) {}
    }

    // Добавляем новые гексагоны как features
    const features = heatmap.features.map((f: HeatmapFeature) => {
      const [r, g, b, a] = dangerToColor(f.properties.danger_level)
      return new YMapFeature({
        geometry: f.geometry,
        style: {
          fill: `rgba(${r},${g},${b},${a / 255})`,
          stroke: [{ color: `rgba(${r},${g},${b},0.3)`, width: 0.5 }],
        },
        properties: f.properties,
      })
    })

    // Батч-добавление через слой
    const layer = new YMapLayer({ type: 'features' })
    features.forEach((f: any) => layer.addChild(f))
    mapRef.current.addChild(layer)
    featuresLayerRef.current = layer
  }, [heatmap, mapsLoaded])

  return (
    <div className="relative w-full h-full">
      {/* Карта */}
      <div ref={mapContainerRef} className="absolute inset-0" />

      {/* Оверлей загрузки */}
      {(isLoading || !mapsLoaded) && <LoadingOverlay message="Загружаем карту пыльцы..." />}

      {/* Ошибка API */}
      {error && !isLoading && (
        <div className="absolute top-4 left-1/2 -translate-x-1/2 glass-panel px-4 py-2 text-sm text-amber-400 z-50">
          ⚠️ Данные обновляются, показываем кэш
        </div>
      )}

      {/* Селектор аллергена */}
      <div className="absolute top-4 left-4 right-4 z-40">
        <AllergenSelector />
      </div>

      {/* Виджет погоды */}
      {meta?.weather && (
        <div className="absolute bottom-24 left-4 right-4 z-40">
          <WeatherWidget weather={meta.weather} calculatedAt={meta.calculated_at} />
        </div>
      )}

      {/* Кнопка UGC */}
      <div className="absolute bottom-24 right-4 z-40">
        <ReportButton />
      </div>

      {/* Легенда */}
      <div className="absolute top-20 right-4 z-40 glass-panel p-3 flex flex-col gap-1.5 text-xs">
        {[
          { label: 'Безопасно', color: 'bg-green-500' },
          { label: 'Умеренно', color: 'bg-yellow-500' },
          { label: 'Высокий', color: 'bg-orange-500' },
          { label: 'Опасно', color: 'bg-red-500' },
        ].map(item => (
          <div key={item.label} className="flex items-center gap-2">
            <div className={`w-3 h-3 rounded-sm ${item.color}`} />
            <span className="text-slate-300">{item.label}</span>
          </div>
        ))}
      </div>
    </div>
  )
}
