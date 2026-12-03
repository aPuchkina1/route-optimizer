from typing import List

from .db import SessionLocal
from .models_db import GARun, RouteEntity, RouteStepEntity


def save_ga_result(
    dataset_id: int,
    population_size: int,
    generations: int,
    crossover_rate: float,
    mutation_rate: float,
    elite_size: int,
    best_length: float,
    best_route: List[int],
) -> int:
    """
    Сохраняет запуск ГА и лучший маршрут в БД.
    Возвращает id созданного GARun.
    """
    with SessionLocal() as session:
        ga_run = GARun(
            dataset_id=dataset_id,
            population_size=population_size,
            generations=generations,
            crossover_rate=crossover_rate,
            mutation_rate=mutation_rate,
            elite_size=elite_size,
            best_length=best_length,
        )
        session.add(ga_run)
        session.flush()

        route = RouteEntity(
            ga_run_id=ga_run.id,
            total_length=best_length,
        )
        session.add(route)
        session.flush()

        for step_index, point_idx in enumerate(best_route):
            step = RouteStepEntity(
                route_id=route.id,
                step_index=step_index,
                point_index=point_idx,
            )
            session.add(step)

        session.commit()
        return ga_run.id
