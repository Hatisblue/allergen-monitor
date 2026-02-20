/**
 * Страница «О сервисе» с дисклеймером.
 */
export function AboutPage() {
  return (
    <div className="h-full overflow-y-auto px-4 pt-6 pb-4 flex flex-col gap-5">
      <div>
        <h1 className="text-xl font-semibold text-white mb-1">О сервисе</h1>
        <p className="text-sm text-slate-400">АЛЛЕРГИК v0.1 — MVP Хамовники</p>
      </div>

      {/* Дисклеймер — обязательный по ТЗ */}
      <div className="glass-panel p-4 border border-amber-500/30 bg-amber-500/5">
        <div className="flex items-start gap-3">
          <span className="text-2xl">⚠️</span>
          <div>
            <h2 className="font-semibold text-amber-400 mb-1.5">Важное предупреждение</h2>
            <p className="text-sm text-slate-300 leading-relaxed">
              Данные носят <strong>информационный характер</strong>. Прогноз уровня пыльцы является
              расчётным и не является медицинской рекомендацией.{' '}
              <strong className="text-white">Не отменяйте приём лекарств без консультации с врачом.</strong>
            </p>
          </div>
        </div>
      </div>

      {/* Описание */}
      <div className="glass-panel p-4 flex flex-col gap-3 text-sm text-slate-300">
        <h2 className="font-semibold text-white">Как это работает</h2>
        <p>
          Сервис скрещивает <strong className="text-white">данные реестра зелёных насаждений</strong> Москвы
          с текущей погодой (ветер, температура, влажность) для расчёта локальных «пыльцевых облаков».
        </p>
        <p>
          Тепловая карта обновляется каждые <strong className="text-white">3 часа</strong>.
          Гипоаллергенные маршруты рассчитываются на основе алгоритма A* с весами по концентрации пыльцы.
        </p>
      </div>

      {/* Источники данных */}
      <div className="glass-panel p-4 flex flex-col gap-2 text-sm">
        <h2 className="font-semibold text-white mb-1">Источники данных</h2>
        {[
          { name: 'data.mos.ru', desc: 'Реестр зелёных насаждений Москвы' },
          { name: 'Яндекс.Погода', desc: 'Метеоданные (ветер, температура)' },
          { name: 'DaData', desc: 'Геокодирование адресов' },
          { name: 'OpenStreetMap', desc: 'Граф дорог для маршрутизации' },
          { name: 'Uber H3', desc: 'Гексагональная сетка S2-уровня' },
        ].map(s => (
          <div key={s.name} className="flex gap-2">
            <span className="text-green-400 font-medium w-32 flex-shrink-0">{s.name}</span>
            <span className="text-slate-400">{s.desc}</span>
          </div>
        ))}
      </div>

      {/* Методология */}
      <div className="glass-panel p-4 text-sm text-slate-400">
        <h2 className="font-semibold text-white mb-2">Математическая модель</h2>
        <p className="font-mono text-xs text-slate-300 bg-slate-800/50 rounded-lg p-3 leading-relaxed">
          P = Σ (Qᵢ / dᵢ²) · max(0, cos θᵢ) · W
        </p>
        <p className="mt-2">
          Где Q — количество аллергенных деревьев, d — расстояние, θ — угол к ветру,
          W — коэффициент погодных условий.
        </p>
      </div>
    </div>
  )
}
