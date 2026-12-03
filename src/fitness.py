# длина маршрута: сумма евклидовых расстояний

import math
from typing import List

from .models import Point, Route


def distance(p1: Point, p2: Point) -> float:
    """Евклидово расстояние между двумя точками."""
    return math.sqrt((p1[0] - p2[0]) ** 2 + (p1[1] - p2[1]) ** 2)


def route_length(route: Route, points: List[Point]) -> float:
    """
    Длина маршрута.
    route - список индексов точек, например [0, 2, 3, 1, 4, 5]
    Мы считаем, что курьер возвращается в начальную точку (0).
    """
    total = 0.0
    for i in range(len(route) - 1):
        a = points[route[i]]
        b = points[route[i + 1]]
        total += distance(a, b)

    if route[0] != route[-1]:
        total += distance(points[route[-1]], points[route[0]])

    return total
