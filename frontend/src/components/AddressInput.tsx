/**
 * Поле ввода адреса с autocomplete через DaData suggestions.
 */
import { useState, useEffect, useRef } from 'react'
import axios from 'axios'

interface Suggestion {
  value: string
  data: { geo_lat: string; geo_lon: string }
}

interface AddressInputProps {
  placeholder?: string
  value: string
  onChange: (address: string, coords?: { lat: number; lon: number }) => void
}

export function AddressInput({ placeholder, value, onChange }: AddressInputProps) {
  const [query, setQuery] = useState(value)
  const [suggestions, setSuggestions] = useState<Suggestion[]>([])
  const [showSuggest, setShowSuggest] = useState(false)
  const debounceRef = useRef<ReturnType<typeof setTimeout>>()

  useEffect(() => { setQuery(value) }, [value])

  const fetchSuggestions = async (q: string) => {
    if (q.length < 3) { setSuggestions([]); return }
    try {
      // В prod — проксируем через бэкенд чтобы не светить API ключ
      const resp = await axios.post('/api/v1/geocode/suggest', { query: q })
      setSuggestions(resp.data.suggestions ?? [])
    } catch {
      setSuggestions([])
    }
  }

  const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const v = e.target.value
    setQuery(v)
    onChange(v, undefined)
    clearTimeout(debounceRef.current)
    debounceRef.current = setTimeout(() => fetchSuggestions(v), 300)
    setShowSuggest(true)
  }

  const handleSelect = (s: Suggestion) => {
    setQuery(s.value)
    setSuggestions([])
    setShowSuggest(false)
    onChange(s.value, {
      lat: parseFloat(s.data.geo_lat),
      lon: parseFloat(s.data.geo_lon),
    })
  }

  return (
    <div className="relative w-full">
      <input
        type="text"
        value={query}
        onChange={handleChange}
        onFocus={() => setShowSuggest(true)}
        onBlur={() => setTimeout(() => setShowSuggest(false), 150)}
        placeholder={placeholder}
        className="w-full bg-transparent text-white placeholder-slate-500 text-sm outline-none py-1"
      />
      {showSuggest && suggestions.length > 0 && (
        <div className="absolute top-full left-0 right-0 mt-1 glass-panel z-50 overflow-hidden max-h-48 overflow-y-auto">
          {suggestions.map((s, i) => (
            <button
              key={i}
              onMouseDown={() => handleSelect(s)}
              className="w-full text-left px-3 py-2.5 text-sm text-slate-200 hover:bg-white/10 transition-colors border-b border-white/[0.06] last:border-0"
            >
              {s.value}
            </button>
          ))}
        </div>
      )}
    </div>
  )
}
