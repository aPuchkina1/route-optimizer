from typing import List, Optional
from pathlib import Path
import yaml
from fastapi import FastAPI, HTTPException
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from .db import init_db, SessionLocal
from .data_loader import load_points_from_db
from .ga_core import run_ga
from .ga_repository import save_ga_result
from .models_db import GARun, RouteEntity, RouteStepEntity, PointEntity

app = FastAPI(title="Route Optimizer API")
BASE_DIR = Path(__file__).resolve().parent
FRONTEND_DIR = BASE_DIR / "frontend"
CONFIG_PATH = BASE_DIR / "system_config.yaml"

DEFAULT_GA_CFG = {
    "population_size": 50,
    "generations": 200,
    "crossover_rate": 0.8,
    "mutation_rate": 0.1,
    "elite_size": 2,
}

DEFAULT_RANDOM_SEED = 42

try:
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f) or {}
except FileNotFoundError:
    cfg = {}

ga_section = cfg.get("ga", {}) if isinstance(cfg, dict) else {}

GA_CFG = {
    "population_size": ga_section.get("population_size", DEFAULT_GA_CFG["population_size"]),
    "generations": ga_section.get("generations", DEFAULT_GA_CFG["generations"]),
    "crossover_rate": ga_section.get("crossover_rate", DEFAULT_GA_CFG["crossover_rate"]),
    "mutation_rate": ga_section.get("mutation_rate", DEFAULT_GA_CFG["mutation_rate"]),
    "elite_size": ga_section.get("elite_size", DEFAULT_GA_CFG["elite_size"]),
}

RANDOM_SEED = cfg.get("random_seed", DEFAULT_RANDOM_SEED)

app.mount("/ui", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")

init_db()

class GAParams(BaseModel):
    """
    Параметры запуска ГА, приходящие из запроса.
    Настройки самого алгоритма берутся из system_config.yaml.
    """
    dataset_id: int = Field(1, ge=1, description="ID набора точек (Dataset)")
    
    selected_point_indices: Optional[List[int]] = Field(
        default=None,
        description="Список индексов точек, которые должны войти в маршрут. "
        "Если не задано — используем все точки датасета.",
    )


class GAResult(BaseModel):
    """Результат работы ГА, который мы возвращаем клиенту."""
    ga_run_id: int
    best_route: List[int]
    best_length: float
    best_lengths: List[float]


class GARunInfo(BaseModel):
    """Краткая информация о запуске ГА (для списка)."""
    id: int
    dataset_id: int
    best_length: float
    population_size: int
    generations: int
    created_at: str


class RouteStepOut(BaseModel):
    """Один шаг маршрута с координатами точки."""
    step_index: int
    point_index: int
    x: float
    y: float
    name: Optional[str] = None


class GARouteDetail(BaseModel):
    """Детальная информация о маршруте для конкретного ga_run."""
    ga_run_id: int
    dataset_id: int
    best_length: float
    steps: List[RouteStepOut]
    best_lengths: List[float]


class PointOut(BaseModel):
    """Точка датасета (для отображения на карте)."""
    index: int
    x: float
    y: float
    name: Optional[str] = None


@app.get("/health")
def health_check():
    """Простой эндпоинт, чтобы проверить, что сервис жив."""
    return {"status": "ok"}


@app.get("/", include_in_schema=False)
def home():
    return RedirectResponse("/ui/")


@app.get("/datasets/{dataset_id}/points", response_model=List[PointOut])
def get_dataset_points(dataset_id: int):
    """
    Возвращает список точек датасета: индекс + координаты (x = lon, y = lat) + название аптеки.
    Используется фронтендом для отображения маркеров на карте.
    """
    with SessionLocal() as session:
        points = (
            session.query(PointEntity)
            .filter(PointEntity.dataset_id == dataset_id)
            .order_by(PointEntity.index)
            .all()
        )
        
        if not points:
            raise HTTPException(
                status_code=404,
                detail=f"Dataset {dataset_id} не найден или не содержит точек",
            )
        
        return [
            PointOut(
                index=p.index,
                x=float(p.x),
                y=float(p.y),
                name=p.name,
            )
            for p in points
        ]


@app.post("/run-ga", response_model=GAResult)
def run_ga_endpoint(params: GAParams):
    """
    Запускает генетический алгоритм на наборе точек из БД.
    Если передан список selected_point_indices, считаем маршрут только по этим точкам.
    Настройки алгоритма берём из system_config.yaml.
    """
    all_points = load_points_from_db(params.dataset_id)
    if not all_points:
        raise HTTPException(
            status_code=404,
            detail=f"Dataset {params.dataset_id} не найден или не содержит точек",
        )
    
    if params.selected_point_indices is None:
        global_indices = list(range(len(all_points)))
    else:
        global_indices = sorted(set(params.selected_point_indices))
        if any(index < 0 or index >= len(all_points) for index in global_indices):
            raise HTTPException(
                status_code=400,
                detail="В выбранном наборе данных есть неизвестные индексы точек.",
            )
    if len(global_indices) < 3:
        raise HTTPException(
            status_code=400,
            detail="Нужно выбрать минимум три точки для построения маршрута.",
        )
    points_for_ga = [all_points[index] for index in global_indices]
    
    best_route_local, best_length, best_lengths = run_ga(
        points_for_ga,
        population_size=GA_CFG["population_size"],
        generations=GA_CFG["generations"],
        crossover_rate=GA_CFG["crossover_rate"],
        mutation_rate=GA_CFG["mutation_rate"],
        elite_size=GA_CFG["elite_size"],
        random_seed=RANDOM_SEED,
    )
    
    best_route_global: List[int] = [global_indices[i] for i in best_route_local]
    
    ga_run_id = save_ga_result(
        dataset_id=params.dataset_id,
        population_size=GA_CFG["population_size"],
        generations=GA_CFG["generations"],
        crossover_rate=GA_CFG["crossover_rate"],
        mutation_rate=GA_CFG["mutation_rate"],
        elite_size=GA_CFG["elite_size"],
        best_length=best_length,
        best_route=best_route_global,
    )
    
    return GAResult(
        ga_run_id=ga_run_id,
        best_route=best_route_global,
        best_length=best_length,
        best_lengths=best_lengths,
    )


@app.get("/ga-runs", response_model=List[GARunInfo])
def list_ga_runs(limit: int = 10):
    with SessionLocal() as session:
        runs = (
            session.query(GARun)
            .order_by(GARun.created_at.desc())
            .limit(limit)
            .all()
        )
        
        return [
            GARunInfo(
                id=r.id,
                dataset_id=r.dataset_id,
                best_length=r.best_length,
                population_size=r.population_size,
                generations=r.generations,
                created_at=r.created_at.isoformat(),
            )
            for r in runs
        ]


@app.get("/ga-runs/{ga_run_id}", response_model=GARouteDetail)
def get_ga_run_detail(ga_run_id: int):
    """
    Детальная информация по одному запуску ГА:
    - длина лучшего маршрута
    - последовательность шагов с координатами точек
    - массив best_lengths для построения графика сходимости.
    """
    with SessionLocal() as session:
        ga_run = session.query(GARun).filter(GARun.id == ga_run_id).first()
        
        if not ga_run:
            raise HTTPException(status_code=404, detail="GA run не найден")
        
        route = (
            session.query(RouteEntity)
            .filter(RouteEntity.ga_run_id == ga_run.id)
            .first()
        )
        
        if not route:
            raise HTTPException(
                status_code=404,
                detail="Маршрут для этого запуска не найден",
            )
        
        steps_db = (
            session.query(RouteStepEntity)
            .filter(RouteStepEntity.route_id == route.id)
            .order_by(RouteStepEntity.step_index)
            .all()
        )
        
        points = load_points_from_db(ga_run.dataset_id)
        if not points:
            raise HTTPException(
                status_code=500,
                detail=f"Для dataset {ga_run.dataset_id} не найдены точки",
            )
        
        point_entities = (
            session.query(PointEntity)
            .filter(PointEntity.dataset_id == ga_run.dataset_id)
            .all()
        )
        idx_to_name = {p.index: p.name for p in point_entities}
        
        steps_out: List[RouteStepOut] = []
        for s in steps_db:
            if s.point_index < 0 or s.point_index >= len(points):
                raise HTTPException(
                    status_code=500,
                    detail=f"Некорректный point_index {s.point_index} для шага {s.id}",
                )
            
            x, y = points[s.point_index]
            steps_out.append(
                RouteStepOut(
                    step_index=s.step_index,
                    point_index=s.point_index,
                    x=float(x),
                    y=float(y),
                    name=idx_to_name.get(s.point_index),
                )
            )
        
        selected_indices = sorted({s.point_index for s in steps_db})
        points_for_ga = [points[i] for i in selected_indices]
        
        _, _, best_lengths = run_ga(
            points_for_ga,
            population_size=ga_run.population_size,
            generations=ga_run.generations,
            crossover_rate=ga_run.crossover_rate,
            mutation_rate=ga_run.mutation_rate,
            elite_size=ga_run.elite_size,
            random_seed=RANDOM_SEED,
        )
        
        return GARouteDetail(
            ga_run_id=ga_run.id,
            dataset_id=ga_run.dataset_id,
            best_length=ga_run.best_length,
            steps=steps_out,
            best_lengths=best_lengths,
        )
