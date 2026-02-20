FROM python:3.12-slim

# System dependencies for PostGIS, GDAL, OSMnx
RUN apt-get update && apt-get install -y --no-install-recommends \
    gdal-bin libgdal-dev \
    libgeos-dev \
    libproj-dev \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

COPY . .

# Создаём директории для кэша OSM данных
RUN mkdir -p /app/data/osm /app/data/cache

EXPOSE 8000
