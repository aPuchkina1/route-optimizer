# единый способ получить список точек для генетического алгоритма

from typing import List
import csv
from pathlib import Path

from .models import Point
from .db import SessionLocal
from .models_db import PointEntity

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DEFAULT_POINTS_FILE = DATA_DIR / "points_example.csv"


def load_points_from_csv(path: Path) -> List[Point]:
    """
    Загружает точки из CSV-файла.
    Формат: id,x,y (первая строка - заголовок).
    """
    points: List[Point] = []

    with open(path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = sorted(reader, key=lambda row: int(row["id"]))
        for row in rows:
            x = float(row["x"])
            y = float(row["y"])
            points.append((x, y))

    return points


def load_points_from_db(dataset_id: int) -> List[Point]:
    """
    Загружает точки из БД для указанного dataset_id.
    """
    with SessionLocal() as session:
        rows = (
            session.query(PointEntity)
            .filter(PointEntity.dataset_id == dataset_id)
            .order_by(PointEntity.index)
            .all()
        )

        return [(row.x, row.y) for row in rows]


def get_points_for_dataset(dataset_id: int) -> List[Point]:
    """
    Универсальная функция: пытается взять точки из БД.
    Если для dataset_id=1 в БД пусто — падает обратно на CSV.
    """
    points = load_points_from_db(dataset_id)
    if points:
        return points

    if dataset_id == 1 and DEFAULT_POINTS_FILE.exists():
        return load_points_from_csv(DEFAULT_POINTS_FILE)

    return []


def get_example_points() -> List[Point]:
    """
    Возвращает набор точек для "примерного" датасета.
    Сейчас это dataset_id = 1.
    """
    points = get_points_for_dataset(1)
    if points:
        return points

    return [
        (0.0, 0.0),
        (1.0, 5.0),
        (5.0, 2.0),
        (6.0, 6.0),
        (2.0, 8.0),
        (7.0, 3.0),
        (3.0, 1.0),
        (8.0, 8.0),
        (4.0, 7.0),
        (9.0, 2.0),
    ]
