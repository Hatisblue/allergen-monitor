"""
Сервис маршрутизации — A* алгоритм на OSM графе.
Граф пешеходных маршрутов Хамовников + веса по P_local.

W_edge = d_edge * (1 + α * P_edge)
"""
import os
import pickle
import asyncio
import math
from typing import Literal
import networkx as nx
import osmnx as ox
from app.core.config import get_settings

settings = get_settings()

OSM_CACHE_PATH = "/app/data/osm/hamovniki_walk.pkl"

# Глобальный граф (загружается один раз при старте)
_graph: nx.MultiDiGraph | None = None
_graph_lock = asyncio.Lock()


async def get_osm_graph() -> nx.MultiDiGraph:
    """
    Возвращает граф OSM для зоны MVP.
    Загружается из кэша или скачивается с osmnx при первом запуске.
    """
    global _graph
    if _graph is not None:
        return _graph

    async with _graph_lock:
        if _graph is not None:
            return _graph
        _graph = await asyncio.get_event_loop().run_in_executor(
            None, _load_or_download_graph
        )
        return _graph


def _load_or_download_graph() -> nx.MultiDiGraph:
    """CPU-bound: загрузка/скачивание графа (в executor)."""
    if os.path.exists(OSM_CACHE_PATH):
        print("[OSM] Загружаем граф из кэша...")
        with open(OSM_CACHE_PATH, "rb") as f:
            return pickle.load(f)

    print("[OSM] Скачиваем граф Хамовников из OSM...")
    bbox = settings.mvp_bbox
    G = ox.graph_from_bbox(
        bbox_north=bbox["ne"][0],
        bbox_south=bbox["sw"][0],
        bbox_east=bbox["ne"][1],
        bbox_west=bbox["sw"][1],
        network_type="walk",
        simplify=True,
    )
    G = ox.add_edge_speeds(G)
    G = ox.add_edge_travel_times(G)

    os.makedirs(os.path.dirname(OSM_CACHE_PATH), exist_ok=True)
    with open(OSM_CACHE_PATH, "wb") as f:
        pickle.dump(G, f, protocol=pickle.HIGHEST_PROTOCOL)

    print(f"[OSM] Граф сохранён. Узлов: {len(G.nodes)}, Рёбер: {len(G.edges)}")
    return G


def _attach_pollen_weights(
    G: nx.MultiDiGraph,
    hex_data: dict[str, float],  # {h3_index: p_total}
    alpha: float,
) -> nx.MultiDiGraph:
    """
    Добавляет вес W_edge = length * (1 + α * P_edge) для каждого ребра.
    P_edge — среднее P_local узлов ребра из hex_data (через H3 lookup).
    """
    import h3 as h3lib

    for u, v, data in G.edges(data=True):
        u_data = G.nodes[u]
        v_data = G.nodes[v]

        # Получить H3-индекс для каждого узла
        u_h3 = h3lib.latlng_to_cell(u_data["y"], u_data["x"], settings.h3_resolution)
        v_h3 = h3lib.latlng_to_cell(v_data["y"], v_data["x"], settings.h3_resolution)

        p_u = hex_data.get(u_h3, 0.0)
        p_v = hex_data.get(v_h3, 0.0)
        p_edge = (p_u + p_v) / 2.0

        length = data.get("length", 1.0)
        data["w_pollen"] = length * (1 + alpha * p_edge)

    return G


RouteMode = Literal["fast", "safe", "balanced"]

ALPHA_MAP: dict[RouteMode, float] = {
    "fast": 0.0,
    "balanced": 1.0,
    "safe": 2.0,
}


async def find_routes(
    origin_lat: float,
    origin_lon: float,
    dest_lat: float,
    dest_lon: float,
    hex_pollen: dict[str, float],
) -> list[dict]:
    """
    Находит 3 варианта маршрута: fast / balanced / safe.
    Возвращает список объектов с геометрией и метриками.
    """
    G = await get_osm_graph()

    orig_node = ox.nearest_nodes(G, origin_lon, origin_lat)
    dest_node = ox.nearest_nodes(G, dest_lon, dest_lat)

    routes = []
    for mode, alpha in ALPHA_MAP.items():
        G_weighted = _attach_pollen_weights(G.copy(), hex_pollen, alpha)

        try:
            path_nodes = nx.astar_path(
                G_weighted,
                orig_node,
                dest_node,
                heuristic=_haversine_heuristic(G_weighted),
                weight="w_pollen",
            )
        except nx.NetworkXNoPath:
            continue

        # Собираем метрики маршрута
        total_length = 0.0
        total_pollen = 0.0
        coordinates = []

        for i, node in enumerate(path_nodes):
            n_data = G.nodes[node]
            coordinates.append([n_data["x"], n_data["y"]])  # [lon, lat]

            if i > 0:
                prev = path_nodes[i - 1]
                edge_data = G.get_edge_data(prev, node, default={})
                if isinstance(edge_data, dict) and 0 in edge_data:
                    edge_data = edge_data[0]
                total_length += edge_data.get("length", 0)

                import h3 as h3lib
                h3_idx = h3lib.latlng_to_cell(n_data["y"], n_data["x"], settings.h3_resolution)
                total_pollen += hex_pollen.get(h3_idx, 0.0)

        avg_pollen = total_pollen / max(len(path_nodes) - 1, 1)
        walk_time_min = total_length / 1000 / 5 * 60  # 5 км/ч средняя скорость ходьбы

        routes.append({
            "mode": mode,
            "geometry": {"type": "LineString", "coordinates": coordinates},
            "length_m": round(total_length),
            "length_km": round(total_length / 1000, 2),
            "duration_min": round(walk_time_min),
            "pollen_index": round(avg_pollen * 1000, 1),
        })

    # Высчитываем % снижения пыльцы относительно быстрого маршрута
    fast_pollen = next((r["pollen_index"] for r in routes if r["mode"] == "fast"), 0)
    for r in routes:
        if fast_pollen > 0:
            r["pollen_reduction_pct"] = round((1 - r["pollen_index"] / fast_pollen) * 100)
        else:
            r["pollen_reduction_pct"] = 0

    return routes


def _haversine_heuristic(G: nx.MultiDiGraph):
    """A* эвристика: расстояние по прямой между двумя узлами."""
    def heuristic(u, v):
        u_data = G.nodes[u]
        v_data = G.nodes[v]
        lat1, lon1 = u_data["y"], u_data["x"]
        lat2, lon2 = v_data["y"], v_data["x"]
        dlat = math.radians(lat2 - lat1)
        dlon = math.radians(lon2 - lon1)
        a = math.sin(dlat/2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon/2)**2
        return 6371000 * 2 * math.asin(math.sqrt(a))
    return heuristic
