/**
 * API-клиент: React Query хуки для АЛЛЕРГИК backend.
 */
import { useQuery, useMutation } from '@tanstack/react-query'
import axios from 'axios'

const api = axios.create({
  baseURL: '/api/v1',
  timeout: 15_000,
})

// ─── Types ────────────────────────────────────────────────────────────────────
export interface HeatmapFeature {
  type: 'Feature'
  geometry: { type: 'Polygon'; coordinates: number[][][] }
  properties: {
    h3_index: string
    p_total: number
    danger_level: number
    p_birch?: number
    p_grass?: number
    p_wormwood?: number
    [key: string]: number | string | undefined
  }
}

export interface HeatmapData {
  type: 'FeatureCollection'
  features: HeatmapFeature[]
}

export interface HeatmapMeta {
  calculated_at?: string
  weather?: {
    temp: number
    humidity: number
    wind_speed: number
    wind_deg: number
    condition: string
    w_weather: number
  }
  hex_count?: number
  sources_count?: number
  status?: string
}

export interface RouteVariant {
  mode: 'fast' | 'balanced' | 'safe'
  geometry: { type: 'LineString'; coordinates: number[][] }
  length_m: number
  length_km: number
  duration_min: number
  pollen_index: number
  pollen_reduction_pct: number
}

// ─── Heatmap ──────────────────────────────────────────────────────────────────
export function useHeatmap(allergen = 'total') {
  return useQuery<HeatmapData>({
    queryKey: ['heatmap', allergen],
    queryFn: () => api.get(`/heatmap?allergen=${allergen}`).then(r => r.data),
    staleTime: 1000 * 60 * 10, // 10 минут
    refetchInterval: 1000 * 60 * 30, // авто-рефетч каждые 30 мин
  })
}

export function useHeatmapMeta() {
  return useQuery<HeatmapMeta>({
    queryKey: ['heatmap-meta'],
    queryFn: () => api.get('/heatmap/meta').then(r => r.data),
    refetchInterval: 1000 * 60 * 5,
  })
}

// ─── Route ────────────────────────────────────────────────────────────────────
export function useRoutes() {
  return useMutation<
    { routes: RouteVariant[]; weather_info: HeatmapMeta['weather'] | null },
    Error,
    { origin_lat: number; origin_lon: number; dest_lat: number; dest_lon: number; allergen?: string }
  >({
    mutationFn: (req) => api.post('/route', req).then(r => r.data),
  })
}

// ─── Reports ──────────────────────────────────────────────────────────────────
export function useNearbyReports(lat: number, lon: number, enabled = true) {
  return useQuery({
    queryKey: ['reports', lat, lon],
    queryFn: () => api.get(`/reports?lat=${lat}&lon=${lon}&radius_m=2000`).then(r => r.data),
    enabled,
    staleTime: 1000 * 60 * 2,
  })
}

export function useCreateReport() {
  return useMutation({
    mutationFn: (report: {
      report_type: 'blooming' | 'mowing'
      allergen_type?: string
      lat: number
      lon: number
      description?: string
    }) => api.post('/reports', report).then(r => r.data),
  })
}

// ─── Health ───────────────────────────────────────────────────────────────────
export function useHealth() {
  return useQuery({
    queryKey: ['health'],
    queryFn: () => api.get('/health').then(r => r.data),
    retry: 1,
  })
}
