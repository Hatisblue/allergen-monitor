-- Инициализация БД АЛЛЕРГИК
-- Расширения PostGIS

CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS postgis_topology;
CREATE EXTENSION IF NOT EXISTS pg_trgm;  -- для быстрого поиска по строкам

-- Индексы создаются Alembic-миграциями после того, как таблицы созданы.
-- Этот файл только активирует расширения.
