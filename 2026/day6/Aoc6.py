from collections import deque
from math import isqrt
from pathlib import Path


def parse_connections(manual):
    graph = {}
    for line in manual.splitlines():
        if not line.strip():
            continue
        light, neighbors = line.strip().split("-", 1)
        light_id = int(light)
        graph.setdefault(light_id, set())
        for neighbor in neighbors.split(","):
            neighbor_id = int(neighbor)
            if neighbor_id == light_id:
                raise ValueError(f"Light {light_id} cannot be connected to itself")
            graph.setdefault(neighbor_id, set()).add(light_id)
            graph[light_id].add(neighbor_id)
    return graph


def distances_from(graph, start):
    distances = {start: 0}
    queue = deque([start])
    while queue:
        light = queue.popleft()
        for neighbor in graph[light]:
            if neighbor not in distances:
                distances[neighbor] = distances[light] + 1
                queue.append(neighbor)
    return distances


def middle_light(manual):
    graph = parse_connections(manual)
    side = isqrt(len(graph))
    if side < 3 or side % 2 == 0 or side * side != len(graph):
        raise ValueError("The lights must form an odd square grid of at least 3 by 3")

    corners = [light for light, neighbors in graph.items() if len(neighbors) == 2]
    if len(corners) != 4:
        raise ValueError("The grid must have exactly four corners")

    distances = [distances_from(graph, corner) for corner in corners]
    if any(len(distance) != len(graph) for distance in distances):
        raise ValueError("The lights must form a connected grid")

    candidates = [
        light for light in graph
        if all(distance[light] == side - 1 for distance in distances)
    ]
    if len(candidates) != 1:
        raise ValueError("The grid does not have a unique middle light")
    return candidates[0]


def light_coordinates(manual, known_coordinates, target):
    graph = parse_connections(manual)
    side = isqrt(len(graph))
    if side < 2 or side * side != len(graph):
        raise ValueError("The lights must form a square grid")
    if target not in graph or not known_coordinates or not set(known_coordinates) <= graph.keys():
        raise ValueError("Target and reference lights must exist in the grid")

    corners = [light for light, neighbors in graph.items() if len(neighbors) == 2]
    if len(corners) != 4:
        raise ValueError("The grid must have exactly four corners")

    first_distances = distances_from(graph, corners[0])
    if len(first_distances) != len(graph):
        raise ValueError("The lights must form a connected grid")
    adjacent = [corner for corner in corners if first_distances[corner] == side - 1]
    if len(adjacent) != 2:
        raise ValueError("Could not identify adjacent corners")
    second_distances = distances_from(graph, adjacent[0])

    coordinates = {}
    for light in graph:
        d1, d2 = first_distances[light], second_distances[light]
        x_numerator = d1 - d2 + side - 1
        y_numerator = d1 + d2 - side + 1
        if x_numerator % 2 or y_numerator % 2:
            raise ValueError("Invalid grid distances")
        coordinates[light] = (x_numerator // 2, y_numerator // 2)

    if len(set(coordinates.values())) != len(graph) or any(
        not (0 <= x < side and 0 <= y < side)
        for x, y in coordinates.values()
    ):
        raise ValueError("Could not reconstruct a square grid")
    for light, neighbors in graph.items():
        x, y = coordinates[light]
        if any(
            abs(x - coordinates[neighbor][0]) + abs(y - coordinates[neighbor][1]) != 1
            for neighbor in neighbors
        ):
            raise ValueError("A wire does not connect adjacent grid positions")

    reference = next(iter(known_coordinates))
    answers = []
    for swap in (False, True):
        for x_sign in (-1, 1):
            for y_sign in (-1, 1):
                def transform(point):
                    x, y = point
                    if swap:
                        x, y = y, x
                    return x_sign * x, y_sign * y

                base_x, base_y = transform(coordinates[reference])
                offset_x = known_coordinates[reference][0] - base_x
                offset_y = known_coordinates[reference][1] - base_y

                def oriented(light):
                    x, y = transform(coordinates[light])
                    return x + offset_x, y + offset_y

                if all(oriented(light) == point for light, point in known_coordinates.items()):
                    answers.append(oriented(target))

    if len(answers) != 1:
        raise ValueError("Reference coordinates do not determine a unique orientation")
    return answers[0]


if __name__ == "__main__":
    input_path = Path(__file__).with_name("input_day_6")
    manual = input_path.read_text(encoding="utf-8")
    print("Middle light:", middle_light(manual))
    references = {1: (47, 30), 2: (29, 59), 3: (56, 35)}
    x, y = light_coordinates(manual, references, 2026)
    print(f"Light 2026 coordinates: {x},{y}")