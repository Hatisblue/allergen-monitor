/**
 * UGC кнопка «Сообщить о цветении / покосе».
 */
import { useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { Plus, Flower2, Scissors, X } from 'lucide-react'
import { useCreateReport } from '@/api/allergik.api'

export function ReportButton() {
  const [open, setOpen] = useState(false)
  const [success, setSuccess] = useState(false)
  const { mutate: createReport, isPending } = useCreateReport()

  const handleReport = (type: 'blooming' | 'mowing') => {
    // В реальном приложении берём координаты из геолокации пользователя
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        createReport(
          { report_type: type, lat: pos.coords.latitude, lon: pos.coords.longitude },
          {
            onSuccess: () => {
              setSuccess(true)
              setOpen(false)
              setTimeout(() => setSuccess(false), 3000)
            },
          }
        )
      },
      () => {
        // Fallback — центр Хамовников
        createReport(
          { report_type: type, lat: 55.7350, lon: 37.5810 },
          { onSuccess: () => { setSuccess(true); setOpen(false); setTimeout(() => setSuccess(false), 3000) } }
        )
      }
    )
  }

  return (
    <>
      {/* Успешное сообщение */}
      <AnimatePresence>
        {success && (
          <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -10 }}
            className="absolute bottom-28 right-4 glass-panel px-4 py-2 text-sm text-green-400 z-50"
          >
            ✅ Спасибо! Данные учтены на 4 часа
          </motion.div>
        )}
      </AnimatePresence>

      {/* Меню UGC */}
      <AnimatePresence>
        {open && (
          <motion.div
            initial={{ opacity: 0, scale: 0.85, y: 8 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 0.85, y: 8 }}
            className="flex flex-col gap-2 items-end mb-2"
          >
            <button
              onClick={() => handleReport('blooming')}
              disabled={isPending}
              className="glass-panel flex items-center gap-2 px-3 py-2 text-sm text-white hover:bg-white/10 transition-colors"
            >
              <Flower2 className="w-4 h-4 text-pink-400" />
              Сообщить о цветении
            </button>
            <button
              onClick={() => handleReport('mowing')}
              disabled={isPending}
              className="glass-panel flex items-center gap-2 px-3 py-2 text-sm text-white hover:bg-white/10 transition-colors"
            >
              <Scissors className="w-4 h-4 text-green-400" />
              Тут косят траву
            </button>
          </motion.div>
        )}
      </AnimatePresence>

      {/* FAB кнопка */}
      <button
        onClick={() => setOpen(v => !v)}
        className={`w-12 h-12 rounded-full flex items-center justify-center shadow-lg transition-all duration-200 active:scale-90
          ${open ? 'bg-slate-600 rotate-45' : 'bg-green-500 hover:bg-green-400'}`}
      >
        {open ? <X className="w-5 h-5 text-white" /> : <Plus className="w-5 h-5 text-white" />}
      </button>
    </>
  )
}
