# реализация генетического алгоритма

from random import Random
from typing import List

from .models import Point, Route
from .fitness import route_length


def create_random_route(num_points: int, rng: Random) -> Route:
    """
    Создаём случайный маршрут:
    0 - всегда депо (старт),
    остальные точки перемешиваем.
    """
    if num_points <= 1:
        return [0]

    points_indices = list(range(1, num_points))
    rng.shuffle(points_indices)
    route = [0] + points_indices
    return route


def initial_population(pop_size: int, num_points: int, rng: Random) -> List[Route]:
    return [create_random_route(num_points, rng) for _ in range(pop_size)]


def ordered_crossover(parent1: Route, parent2: Route, rng: Random) -> Route:
    """
    Упорядоченный кроссовер (OX) для перестановок.
    Депо (0) фиксируем в начале, не трогаем.
    """
    start = rng.randint(1, len(parent1) - 2)
    end = rng.randint(start + 1, len(parent1) - 1)

    child = [-1] * len(parent1)
    child[start:end] = parent1[start:end]

    p2_index = 1
    for i in range(1, len(child)):
        if child[i] == -1:
            while parent2[p2_index] in child:
                p2_index += 1
                if p2_index >= len(parent2):
                    p2_index = 1
            child[i] = parent2[p2_index]

    child[0] = 0
    return child


def mutate(route: Route, mutation_rate: float, rng: Random) -> Route:
    """
    Простая мутация: с некоторой вероятностью меняем местами две точки (кроме 0).
    """
    route = route.copy()
    for i in range(1, len(route)):
        if rng.random() < mutation_rate:
            j = rng.randint(1, len(route) - 1)
            route[i], route[j] = route[j], route[i]
    return route


def tournament_selection(scored_population, k: int, rng: Random) -> Route:
    """
    Турнирный отбор: случайно выбираем k особей и берём лучшую из них.
    scored_population: список (route, length), отсортирован по длине.
    """
    selected = rng.sample(scored_population, k)
    selected.sort(key=lambda x: x[1])
    return selected[0][0]


def run_ga(
    points: List[Point],
    population_size: int = 50,
    generations: int = 200,
    crossover_rate: float = 0.8,
    mutation_rate: float = 0.1,
    elite_size: int = 2,
    random_seed: int | None = None,
):
    """
    Запуск генетического алгоритма.
    Возвращает лучший маршрут и список лучшей длины по поколениям.
    """
    num_points = len(points)
    rng = Random(random_seed)
    population = initial_population(population_size, num_points, rng)

    best_lengths = []
    best_route_overall = None
    best_length_overall = float("inf")

    for gen in range(generations):
        scored = [(route, route_length(route, points)) for route in population]
        scored.sort(key=lambda x: x[1])

        best_route = scored[0][0]
        best_len = scored[0][1]

        if best_len < best_length_overall:
            best_length_overall = best_len
            best_route_overall = best_route

        best_lengths.append(best_len)

        new_population = [scored[i][0] for i in range(elite_size)]

        while len(new_population) < population_size:
            parent1 = tournament_selection(scored, k=5, rng=rng)
            parent2 = tournament_selection(scored, k=5, rng=rng)

            if rng.random() < crossover_rate:
                child = ordered_crossover(parent1, parent2, rng)
            else:
                child = parent1.copy()

            child = mutate(child, mutation_rate, rng)
            new_population.append(child)

        population = new_population

    return best_route_overall, best_length_overall, best_lengths
