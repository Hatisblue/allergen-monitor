/**
 * АЛЛЕРГИК — главный компонент приложения.
 * Реализует Bottom Navigation + адаптивный layout.
 */
import { BrowserRouter } from 'react-router-dom'
import { AnimatePresence, motion } from 'framer-motion'
import { Map, Route, User, Info } from 'lucide-react'
import { useAppStore } from '@/store/app.store'
import { MapPage } from '@/pages/MapPage'
import { RoutePage } from '@/pages/RoutePage'
import { ProfilePage } from '@/pages/ProfilePage'
import { AboutPage } from '@/pages/AboutPage'

const TABS = [
  { id: 'map',     label: 'Карта',     Icon: Map },
  { id: 'route',   label: 'Маршрут',   Icon: Route },
  { id: 'profile', label: 'Профиль',   Icon: User },
  { id: 'about',   label: 'О сервисе', Icon: Info },
] as const

function BottomNav() {
  const { activeTab, setActiveTab } = useAppStore()

  return (
    <nav className="glass-panel rounded-none border-t border-white/[0.08] safe-area-bottom flex-shrink-0">
      <div className="flex items-center justify-around h-16 px-2">
        {TABS.map(({ id, label, Icon }) => {
          const active = activeTab === id
          return (
            <button
              key={id}
              onClick={() => setActiveTab(id)}
              className={`flex flex-col items-center gap-0.5 px-4 py-2 rounded-xl transition-all duration-200
                ${active ? 'text-green-400' : 'text-slate-500 hover:text-slate-300'}`}
            >
              <div className="relative">
                <Icon className="w-5 h-5" strokeWidth={active ? 2.5 : 1.7} />
                {active && (
                  <motion.div
                    layoutId="nav-indicator"
                    className="absolute -inset-2 bg-green-500/15 rounded-lg -z-10"
                    transition={{ type: 'spring', stiffness: 400, damping: 30 }}
                  />
                )}
              </div>
              <span className={`text-[10px] font-medium transition-colors ${active ? 'text-green-400' : 'text-slate-600'}`}>
                {label}
              </span>
            </button>
          )
        })}
      </div>
    </nav>
  )
}

const PAGE_MAP = {
  map:     <MapPage />,
  route:   <RoutePage />,
  profile: <ProfilePage />,
  about:   <AboutPage />,
}

export default function App() {
  const { activeTab } = useAppStore()

  return (
    <BrowserRouter>
      <div className="flex flex-col h-screen bg-slate-950 overflow-hidden">
        {/* Контент (занимает всё доступное пространство) */}
        <main className="flex-1 relative overflow-hidden">
          <AnimatePresence mode="wait">
            <motion.div
              key={activeTab}
              className="absolute inset-0"
              initial={{ opacity: 0, y: activeTab === 'map' ? 0 : 12 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -8 }}
              transition={{ duration: 0.2, ease: 'easeOut' }}
            >
              {PAGE_MAP[activeTab]}
            </motion.div>
          </AnimatePresence>
        </main>

        {/* Bottom Navigation */}
        <BottomNav />
      </div>
    </BrowserRouter>
  )
}
