from array import array
from collections import Counter, deque
from heapq import heappop, heappush
from math import prod
from pathlib import Path


def minimum_instructions(region):
    rows = region.splitlines()
    if not rows or not rows[0] or any(len(row) != len(rows[0]) for row in rows):
        raise ValueError("Each region must be a nonempty rectangular grid.")
    if any(tile not in "#.@S" for row in rows for tile in row):
        raise ValueError("A region contains an unknown tile.")

    paths = {
        (r, c)
        for r, row in enumerate(rows)
        for c, tile in enumerate(row)
        if tile != "#"
    }
    robots = [(r, c) for r, row in enumerate(rows) for c, tile in enumerate(row) if tile == "@"]
    shelters = [(r, c) for r, row in enumerate(rows) for c, tile in enumerate(row) if tile == "S"]
    if len(robots) != len(shelters) or not robots:
        raise ValueError("Each region must have the same nonzero number of robots and shelters.")

    def neighbors(point):
        r, c = point
        return ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1))

    distances = []
    parents = []
    for start in robots:
        distance = {start: 0}
        parent = {start: None}
        queue = deque([start])
        while queue:
            current = queue.popleft()
            for adjacent in neighbors(current):
                if adjacent in paths and adjacent not in distance:
                    distance[adjacent] = distance[current] + 1
                    parent[adjacent] = current
                    queue.append(adjacent)
        distances.append(distance)
        parents.append(parent)

    # Assign the indistinguishable robots to shelters with minimum total distance.
    # Intersecting routes can exchange robot identities, so they can be scheduled
    # as moves into empty tiles without increasing that minimum.
    count = len(robots)
    costs = {0: 0}
    choices = {}
    for mask in range(1 << count):
        if mask not in costs:
            continue
        robot_index = mask.bit_count()
        if robot_index == count:
            continue
        for shelter_index, shelter in enumerate(shelters):
            if mask & (1 << shelter_index) or shelter not in distances[robot_index]:
                continue
            new_mask = mask | (1 << shelter_index)
            new_cost = costs[mask] + distances[robot_index][shelter]
            if new_mask not in costs or new_cost < costs[new_mask]:
                costs[new_mask] = new_cost
                choices[new_mask] = (mask, shelter_index)

    full_mask = (1 << count) - 1
    if full_mask not in costs:
        raise ValueError("The robots cannot reach all shelters.")

    # Verify the matching can actually be executed without sharing a tile.
    remaining = Counter()
    mask = full_mask
    while mask:
        previous_mask, shelter_index = choices[mask]
        robot_index = previous_mask.bit_count()
        point = shelters[shelter_index]
        while point != robots[robot_index]:
            previous = parents[robot_index][point]
            remaining[(previous, point)] += 1
            point = previous
        mask = previous_mask

    outgoing = {}
    incoming = {}
    for start, end in remaining:
        outgoing.setdefault(start, []).append(end)
        incoming.setdefault(end, []).append(start)

    occupied = set(robots)
    queue = deque(remaining)
    moves = 0
    while queue:
        start, end = queue.popleft()
        if not remaining[(start, end)] or start not in occupied or end in occupied:
            continue
        remaining[(start, end)] -= 1
        occupied.remove(start)
        occupied.add(end)
        moves += 1
        queue.extend((end, next_point) for next_point in outgoing.get(end, ()))
        queue.extend((previous, start) for previous in incoming.get(start, ()))

    if occupied != set(shelters) or moves != costs[full_mask]:
        raise ValueError("Could not schedule the shortest paths without robot collisions.")
    return moves


def parse_regions(text):
    regions = []
    current = []
    for line in text.splitlines():
        if not line.strip():
            if current:
                regions.append("\n".join(current))
                current = []
        else:
            current.append(line.strip())
    if current:
        regions.append("\n".join(current))
    if not regions:
        raise ValueError("The input contains no regions.")
    return regions


def solve(text):
    minimums = [minimum_instructions(region) for region in parse_regions(text)]
    return minimums, prod(minimums)


def minimum_broadcast_instructions(region):
    rows = region.splitlines()
    if not rows or not rows[0] or any(len(row) != len(rows[0]) for row in rows):
        raise ValueError("Each region must be a nonempty rectangular grid.")
    if any(tile not in "#.@S" for row in rows for tile in row):
        raise ValueError("A region contains an unknown tile.")

    paths = {
        (r, c)
        for r, row in enumerate(rows)
        for c, tile in enumerate(row)
        if tile != "#"
    }
    remaining = set(paths)
    components = []
    location = {}
    steps = ((-1, 0), (1, 0), (0, -1), (0, 1))

    while remaining:
        start = remaining.pop()
        points = [start]
        for r, c in points:
            for dr, dc in steps:
                neighbor = (r + dr, c + dc)
                if neighbor in remaining:
                    remaining.remove(neighbor)
                    points.append(neighbor)

        component_id = len(components)
        indexes = {point: index for index, point in enumerate(points)}
        for point, index in indexes.items():
            location[point] = (component_id, index)
        goals = [index for index, (r, c) in enumerate(points) if rows[r][c] == "S"]
        robot_count = sum(rows[r][c] == "@" for r, c in points)
        if robot_count != len(goals):
            raise ValueError("Every connected area must have equal numbers of robots and shelters.")
        if not robot_count:
            components.append(None)
            continue

        moves = []
        reverse = [[[] for _ in points] for _ in steps]
        for index, (r, c) in enumerate(points):
            destinations = []
            for direction, (dr, dc) in enumerate(steps):
                destination = indexes.get((r + dr, c + dc), index)
                destinations.append(destination)
                reverse[direction][destination].append(index)
            moves.append(destinations)

        distances = [-1] * len(points)
        queue = deque(goals)
        for goal in goals:
            distances[goal] = 0
        while queue:
            current = queue.popleft()
            for destination in moves[current]:
                if distances[destination] == -1:
                    distances[destination] = distances[current] + 1
                    queue.append(destination)
        components.append((points, moves, reverse, goals, distances, robot_count))

    robots = [
        location[(r, c)]
        for r, row in enumerate(rows)
        for c, tile in enumerate(row)
        if tile == "@"
    ]
    if not robots:
        raise ValueError("A region must contain at least one robot.")

    # Exact two-robot distances provide admissible A* lower bounds. Where
    # robots share a component, allow extra waits in the abstraction.
    pair_cache = {}
    pair_tables = []
    for i in range(len(robots)):
        for j in range(i + 1, len(robots)):
            first_id, second_id = robots[i][0], robots[j][0]
            key = (first_id, second_id)
            if key not in pair_cache:
                first = components[first_id]
                second = components[second_id]
                size = len(second[0])
                distance = array("i", [-1]) * (len(first[0]) * size)
                queue = deque()
                for a in first[3]:
                    for b in second[3]:
                        position = a * size + b
                        distance[position] = 0
                        queue.append(position)

                allow_wait_first = first[5] > 1
                allow_wait_second = second[5] > 1
                while queue:
                    position = queue.popleft()
                    a, b = divmod(position, size)
                    next_distance = distance[position] + 1
                    for direction in range(4):
                        predecessors_a = first[2][direction][a]
                        predecessors_b = second[2][direction][b]
                        if allow_wait_first and a not in predecessors_a:
                            predecessors_a = (*predecessors_a, a)
                        if allow_wait_second and b not in predecessors_b:
                            predecessors_b = (*predecessors_b, b)
                        for previous_a in predecessors_a:
                            for previous_b in predecessors_b:
                                previous = previous_a * size + previous_b
                                if distance[previous] == -1:
                                    distance[previous] = next_distance
                                    queue.append(previous)
                pair_cache[key] = (distance, size)
            pair_tables.append((i, j, *pair_cache[key]))

    def heuristic(state):
        bound = 0
        for index, position in enumerate(state):
            value = components[robots[index][0]][4][position]
            if value < 0:
                return None
            bound = max(bound, value)
        for i, j, table, size in pair_tables:
            value = table[state[i] * size + state[j]]
            if value < 0:
                return None
            bound = max(bound, value)
        return bound

    initial = tuple(index for _, index in robots)
    estimate = heuristic(initial)
    if estimate is None:
        raise ValueError("The robots cannot reach all shelters in broadcast mode.")
    best = {initial: 0}
    heap = [(estimate, 0, initial)]

    while heap:
        _, distance, state = heappop(heap)
        if distance != best[state]:
            continue
        if all(state[i] in components[robot[0]][3] for i, robot in enumerate(robots)):
            return distance

        for direction, (dr, dc) in enumerate(steps):
            occupied = {
                components[robots[i][0]][0][position]
                for i, position in enumerate(state)
            }
            # Move the leading robots first, so a following robot can enter a
            # position vacated by the same broadcast.
            order = sorted(
                range(len(robots)),
                key=lambda i: sum(
                    coordinate * delta
                    for coordinate, delta in zip(
                        components[robots[i][0]][0][state[i]], (dr, dc)
                    )
                ),
                reverse=True,
            )
            updated = list(state)
            for i in order:
                component = components[robots[i][0]]
                position = state[i]
                destination = component[1][position][direction]
                point = component[0][position]
                target = component[0][destination]
                if destination != position and target not in occupied:
                    occupied.remove(point)
                    occupied.add(target)
                    updated[i] = destination

            next_state = tuple(updated)
            next_distance = distance + 1
            if next_distance >= best.get(next_state, float("inf")):
                continue
            estimate = heuristic(next_state)
            if estimate is not None:
                best[next_state] = next_distance
                heappush(heap, (next_distance + estimate, next_distance, next_state))

    raise ValueError("No broadcast sequence can place every robot in a shelter.")


def solve_part_two(text):
    minimums = [minimum_broadcast_instructions(region) for region in parse_regions(text)]
    return minimums, prod(minimums)


if __name__ == "__main__":
    input_path = Path(__file__).with_name("input_day_10")
    text = input_path.read_text(encoding="utf-8")
    minimums, answer = solve(text)
    print("Part 1 minimums:", minimums)
    print("Part 1 product:", answer)
    broadcast_minimums, broadcast_answer = solve_part_two(text)
    print("Part 2 minimums:", broadcast_minimums)
    print("Part 2 product:", broadcast_answer)