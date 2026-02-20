/**
 * Виджет текущей погоды — отображается на карте снизу.
 */
import { Wind } from 'lucide-react'

interface WeatherWidgetProps {
  weather: {
    temp: number
    humidity: number
    wind_speed: number
    wind_deg: number
    condition: string
    w_weather: number
  }
  calculatedAt?: string
}

function WindArrow({ deg }: { deg: number }) {
  return (
    <Wind
      className="w-4 h-4 text-blue-300"
      style={{ transform: `rotate(${deg}deg)` }}
    />
  )
}

const CONDITION_EMOJI: Record<string, string> = {
  clear: '☀️', cloudy: '☁️', overcast: '🌥️',
  rain: '🌧️', drizzle: '🌦️', snow: '❄️',
  thunderstorm: '⛈️', fog: '🌫️',
}

export function WeatherWidget({ weather, calculatedAt }: WeatherWidgetProps) {
  const emoji = CONDITION_EMOJI[weather.condition] ?? '🌤️'
  const updatedTime = calculatedAt
    ? new Date(calculatedAt).toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit' })
    : null

  return (
    <div className="glass-panel px-4 py-2.5 flex items-center gap-4 text-sm">
      <span className="text-lg">{emoji}</span>
      <span className="text-white font-medium">{Math.round(weather.temp)}°C</span>
      <div className="flex items-center gap-1.5 text-slate-300">
        <WindArrow deg={weather.wind_deg} />
        <span>{weather.wind_speed} м/с</span>
      </div>
      <span className="text-slate-400">💧 {weather.humidity}%</span>
      {updatedTime && (
        <span className="text-slate-600 text-xs ml-auto">обн. {updatedTime}</span>
      )}
    </div>
  )
}
