# АЛЛЕРГИК 🌿

> **⚠️ ВНИМАНИЕ: Это MVP (минимально жизнеспособный продукт) в активной разработке.**
> Проект сырой, содержит заглушки вместо реальных данных, не прошёл продакшн-тестирование и **не готов к реальному использованию**. Код публикуется в открытый доступ для обратной связи и совместной разработки. Любые PR и issues приветствуются.

---

> Гиперлокальный мониторинг аллергенов Москвы — тепловая карта пыльцы и гипоаллергенные маршруты.

## Статус проекта

| Компонент | Статус | Примечание |
|-----------|--------|------------|
| Docker-инфраструктура | ✅ Готово | PostgreSQL+PostGIS, Redis, Nginx |
| Backend API (FastAPI) | ✅ Скелет | Все эндпоинты работают на моках |
| Математическое ядро | ✅ Реализовано | H3, формула дисперсии, погода |
| Frontend PWA | ✅ Скелет | Карта, маршруты, профиль, UGC |
| ETL data.mos.ru | ⚠️ Частично | Скрипт готов, нужны API-ключи |
| Реальные данные деревьев | ❌ Нет | Используются тестовые координаты |
| Яндекс.Карты на фронте | ❌ Нет | Нужен API-ключ для рендера |
| Маршрутизация (A*) | ⚠️ Частично | Алгоритм готов, OSM граф не загружен |
| Alembic миграции БД | ✅ Готово | Все таблицы PostGIS |
| Деплой | ❌ Нет | Только локально через Docker |
| Тесты | ❌ Нет | Нет ни unit, ни e2e тестов |
| Push-уведомления | ❌ Нет | Запланировано в Фазе 5 |

## Что требует доработки

- [ ] **API-ключи** — вставить реальные ключи в `.env` (Яндекс.Погода, Яндекс.Карты, DaData, data.mos.ru)
- [ ] **ETL прогон** — загрузить реальные данные о деревьях Хамовников из data.mos.ru
- [ ] **Ручная валидация данных** — очистка «грязных» адресов из реестра насаждений
- [ ] **Отрисовка маршрутов на карте** — LineString поверх Яндекс.Карт
- [ ] **OSM граф** — при первом запуске скачивается автоматически (~2 минуты)
- [ ] **Тесты** — unit-тесты для математического ядра, e2e для API
- [ ] **Калибровка модели** — сравнение с реальными измерениями пыльцы
- [ ] **Деплой** — настройка Yandex Cloud или VDS с HTTPS
- [ ] **Push-уведомления** — веб-пуши при превышении порога пыльцы в районе
- [ ] **Расширение зоны** — сейчас только Хамовники, потом вся Москва



### 1. Требования
- Docker Desktop (Windows/Mac) или Docker Engine (Linux)
- Git

### 2. Клонировать и настроить
```bash
# Скопировать шаблон окружения
cp .env.example .env

# Открыть .env и вставить API-ключи:
#   YANDEX_WEATHER_API_KEY  → developer.tech.yandex.ru
#   VITE_YANDEX_MAPS_API_KEY→ developer.tech.yandex.ru  
#   DADATA_API_KEY          → dadata.ru/api
#   DATA_MOS_API_KEY        → apidata.mos.ru
```

### 3. Запустить
```bash
docker compose up --build
```

| Сервис | URL |
|--------|-----|
| Приложение | http://localhost:5173 |
| API документация | http://localhost:8000/api/docs |
| Healthcheck | http://localhost:8000/api/health |

### 4. Инициализировать БД
```bash
# Запустить Alembic миграции (один раз)
docker compose exec backend alembic upgrade head
```

### 5. Загрузить данные (ETL)
```bash
# Загрузить деревья Хамовников из data.mos.ru
docker compose exec backend python -c "
import asyncio
from app.services.etl.data_mos import fetch_all_trees_hamovniki
asyncio.run(main())
"
```

### 6. Запустить первый расчёт тепловой карты
```bash
docker compose exec backend python -c "
from app.tasks.heatmap import recalculate_heatmap
recalculate_heatmap()
"
```

---

## Архитектура

```
Browser (PWA)
    ↕ HTTP/JSON
Nginx
    ├── /       → Frontend (Vite/React)
    └── /api/   → Backend (FastAPI)
                     ├── PostgreSQL+PostGIS  (растения, гексагоны, отчёты)
                     └── Redis               (кэш тепловых карт, очереди)
                     └── Celery Beat         (пересчёт каждые 3ч)
```

## Стек
- **Backend**: Python 3.12 + FastAPI + SQLAlchemy 2 + GeoAlchemy2
- **БД**: PostgreSQL 16 + PostGIS 3.4
- **Кэш**: Redis 7
- **Математика**: H3, scipy, OSMnx, NumPy
- **Frontend**: React 19 + Vite + TypeScript + TailwindCSS 4 + Framer Motion
- **Карты**: Яндекс.Карты JS API 3.0

## Структура проекта

```
аллергик/
├── backend/app/
│   ├── api/           FastAPI роутеры (heatmap, route, reports, geocode)
│   ├── core/          Конфиги, БД, Redis
│   ├── models/        SQLAlchemy модели
│   ├── services/
│   │   ├── dispersion/  Математическое ядро (P_local, H3, W_weather)
│   │   ├── etl/         Парсер data.mos.ru + DaData геокодирование
│   │   ├── routing/     A* маршрутизатор на OSM
│   │   └── weather/     Яндекс.Погода API клиент
│   └── tasks/         Celery periodic tasks
├── frontend/src/
│   ├── pages/         MapPage, RoutePage, ProfilePage, AboutPage
│   ├── components/    WeatherWidget, AllergenSelector, ReportButton, etc.
│   ├── store/         Zustand global state
│   └── api/           React Query хуки
├── docker-compose.yml
└── PROJECT_SPEC.md    ← Живое ТЗ (обновляется с прогрессом)
```
