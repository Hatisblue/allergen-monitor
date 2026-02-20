/**
 * Zustand стор — глобальное состояние приложения АЛЛЕРГИК.
 */
import { create } from 'zustand'
import { persist } from 'zustand/middleware'

export type AllergenType = 'total' | 'birch' | 'alder' | 'ash' | 'grass' | 'wormwood' | 'ragweed'

export interface UserProfile {
  allergens: AllergenType[]
  sensitivity: number  // 1-5 (1=слабая, 5=острая)
}

interface AppState {
  // Профиль пользователя
  profile: UserProfile
  setProfile: (profile: Partial<UserProfile>) => void

  // Текущий аллерген на карте
  activeAllergen: AllergenType
  setActiveAllergen: (allergen: AllergenType) => void

  // Режим карты
  mapCenter: [number, number]  // [lat, lon]
  mapZoom: number
  setMapView: (center: [number, number], zoom: number) => void

  // Маршрут
  routeOrigin: { lat: number; lon: number; label: string } | null
  routeDest: { lat: number; lon: number; label: string } | null
  setRouteOrigin: (point: AppState['routeOrigin']) => void
  setRouteDest: (point: AppState['routeDest']) => void

  // UI
  activeTab: 'map' | 'route' | 'profile' | 'about'
  setActiveTab: (tab: AppState['activeTab']) => void
}

export const useAppStore = create<AppState>()(
  persist(
    (set) => ({
      // Профиль
      profile: {
        allergens: ['birch', 'grass'],
        sensitivity: 3,
      },
      setProfile: (partial) =>
        set((state) => ({ profile: { ...state.profile, ...partial } })),

      // Аллерген на карте
      activeAllergen: 'total',
      setActiveAllergen: (allergen) => set({ activeAllergen: allergen }),

      // Карта — центр Хамовников
      mapCenter: [55.7350, 37.5810],
      mapZoom: 14,
      setMapView: (center, zoom) => set({ mapCenter: center, mapZoom: zoom }),

      // Маршрут
      routeOrigin: null,
      routeDest: null,
      setRouteOrigin: (point) => set({ routeOrigin: point }),
      setRouteDest: (point) => set({ routeDest: point }),

      // UI
      activeTab: 'map',
      setActiveTab: (tab) => set({ activeTab: tab }),
    }),
    {
      name: 'allergik-storage',
      partialize: (state) => ({ profile: state.profile }),
    }
  )
)
