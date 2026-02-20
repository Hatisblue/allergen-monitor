import { motion } from 'framer-motion'
import { Leaf } from 'lucide-react'

interface LoadingOverlayProps {
  message?: string
}

export function LoadingOverlay({ message = 'Загрузка...' }: LoadingOverlayProps) {
  return (
    <div className="absolute inset-0 bg-slate-950/80 backdrop-blur-sm flex flex-col items-center justify-center z-50 gap-4">
      <motion.div
        animate={{ rotate: 360 }}
        transition={{ duration: 2, repeat: Infinity, ease: 'linear' }}
      >
        <Leaf className="w-10 h-10 text-green-400" />
      </motion.div>
      <p className="text-slate-300 text-sm">{message}</p>
    </div>
  )
}
