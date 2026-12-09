from collections import deque
from pathlib import Path


PORTS = {
    "|": frozenset(("N", "S")),
    "-": frozenset(("E", "W")),
    "F": frozenset(("S", "E")),
    "7": frozenset(("S", "W")),
    "L": frozenset(("N", "E")),
    "J": frozenset(("N", "W")),
}
PRINT_TIMES = {"|": 2, "-": 3, "F": 5, "7": 7, "L": 11, "J": 13}
DIRECTIONS = {
    "N": (-1, 0, "S"),
    "E": (0, 1, "W"),
    "S": (1, 0, "N"),
    "W": (0, -1, "E"),
}
SHAPES = tuple(PORTS)
PORT_MASKS = tuple(
    sum(
        1 << index
        for index, direction in enumerate(DIRECTIONS)
        if direction in PORTS[shape]
    )
    for shape in SHAPES
)
OPPOSITE = (2, 3, 0, 1)
ALL_SHAPES_MASK = (1 << len(SHAPES)) - 1
PORT_SHAPE_MASKS = tuple(
    sum(
        1 << shape_index
        for shape_index, ports in enumerate(PORT_MASKS)
        if ports & (1 << direction)
    )
    for direction in range(4)
)
CAN_CONNECT = tuple(
    tuple(bool(domain & PORT_SHAPE_MASKS[direction]) for domain in range(64))
    for direction in range(4)
)
CAN_DISCONNECT = tuple(
    tuple(
        bool(domain & (ALL_SHAPES_MASK ^ PORT_SHAPE_MASKS[direction]))
        for domain in range(64)
    )
    for direction in range(4)
)


def parse_board(board_text):
    rows = [line.strip() for line in board_text.splitlines() if line.strip()]
    if not rows:
        raise ValueError("The board is empty.")

    width = len(rows[0])
    if any(len(row) != width for row in rows):
        raise ValueError("The board must be rectangular.")
    if any(tile not in "#.|-F7LJ" for row in rows for tile in row):
        raise ValueError("The board contains an unknown tile.")
    return rows


def build_domains(rows):
    height, width = len(rows), len(rows[0])
    domains = bytearray(height * width)
    adjacency = [[] for _ in domains]

    for r, row in enumerate(rows):
        for c, tile in enumerate(row):
            index = r * width + c
            if tile == "#":
                continue

            candidates = (tile,) if tile != "." else SHAPES
            for shape in candidates:
                ports = PORTS[shape]
                if any(
                    direction in ports and (
                        r + dr < 0 or r + dr >= height
                        or c + dc < 0 or c + dc >= width
                        or rows[r + dr][c + dc] == "#"
                    )
                    for direction, (dr, dc, _) in DIRECTIONS.items()
                ):
                    continue
                domains[index] |= 1 << SHAPES.index(shape)

            if not domains[index]:
                raise ValueError(f"No valid trace shape at row {r}, column {c}.")

            for direction_index, (direction, (dr, dc, _)) in enumerate(DIRECTIONS.items()):
                nr, nc = r + dr, c + dc
                if 0 <= nr < height and 0 <= nc < width and rows[nr][nc] != "#":
                    adjacency[index].append((nr * width + nc, direction_index))

    return domains, adjacency, width


def propagate_domains(domains, adjacency):
    while True:
        changed = False
        for source, neighbors in enumerate(adjacency):
            source_mask = domains[source]
            if not source_mask:
                continue

            for target, direction in neighbors:
                target_mask = domains[target]
                allowed = 0
                if CAN_CONNECT[direction][source_mask]:
                    allowed |= PORT_SHAPE_MASKS[OPPOSITE[direction]]
                if CAN_DISCONNECT[direction][source_mask]:
                    allowed |= ALL_SHAPES_MASK ^ PORT_SHAPE_MASKS[OPPOSITE[direction]]

                revised = target_mask & allowed
                if revised == target_mask:
                    continue
                if not revised:
                    raise ValueError("The trace constraints have no valid arrangement.")
                domains[target] = revised
                changed = True

        if not changed:
            return


def board_from_domains(domains, rows, width):
    result = []
    total_time = 0
    for r, row in enumerate(rows):
        output = []
        for c, tile in enumerate(row):
            if tile == "#":
                output.append("#")
                continue
            mask = domains[r * width + c]
            if mask & (mask - 1) == 0:
                shape = SHAPES[mask.bit_length() - 1]
                output.append(shape)
                total_time += PRINT_TIMES[shape] * (1 + r + 1000 * c)
            else:
                output.append(".")
        result.append("".join(output))
    return total_time, "\n".join(result)


def repair_board(board_text):
    rows = parse_board(board_text)
    domains, adjacency, width = build_domains(rows)
    propagate_domains(domains, adjacency)
    return board_from_domains(domains, rows, width)


def repair_single_circuit(board_text):
    rows = parse_board(board_text)
    domains, adjacency, width = build_domains(rows)
    propagate_domains(domains, adjacency)
    active = [index for index, domain in enumerate(domains) if domain]
    active_count = len(active)

    def port_status(domain, direction):
        return CAN_CONNECT[direction][domain], CAN_DISCONNECT[direction][domain]

    def partial_is_possible(state):
        possible_graph = [[] for _ in state]
        forced_graph = [[] for _ in state]

        for index, neighbors in enumerate(adjacency):
            for neighbor, direction in neighbors:
                if neighbor <= index:
                    continue
                here_on, here_off = port_status(state[index], direction)
                there_on, there_off = port_status(
                    state[neighbor], OPPOSITE[direction]
                )
                if here_on and there_on:
                    possible_graph[index].append(neighbor)
                    possible_graph[neighbor].append(index)
                    if not here_off and not there_off:
                        forced_graph[index].append(neighbor)
                        forced_graph[neighbor].append(index)

        visited = {active[0]}
        queue = deque([active[0]])
        while queue:
            index = queue.popleft()
            for neighbor in possible_graph[index]:
                if neighbor not in visited:
                    visited.add(neighbor)
                    queue.append(neighbor)
        if len(visited) != active_count:
            return False

        visited.clear()
        for start in active:
            if start in visited:
                continue
            component = []
            stack = [start]
            visited.add(start)
            while stack:
                index = stack.pop()
                component.append(index)
                for neighbor in forced_graph[index]:
                    if neighbor not in visited:
                        visited.add(neighbor)
                        stack.append(neighbor)
            if len(component) < active_count and all(
                len(forced_graph[index]) == 2 for index in component
            ):
                return False

        return True

    stack = [domains]
    while stack:
        state = stack.pop()
        try:
            propagate_domains(state, adjacency)
        except ValueError:
            continue

        if not partial_is_possible(state):
            continue

        unresolved = [
            index for index in active if state[index] & (state[index] - 1)
        ]
        if not unresolved:
            total_time, repaired = board_from_domains(state, rows, width)
            return total_time, repaired

        branch_index = min(
            unresolved,
            key=lambda index: (
                state[index].bit_count(),
                -sum(
                    1 for neighbor, _ in adjacency[index]
                    if state[neighbor] & (state[neighbor] - 1) == 0
                ),
                index,
            ),
        )
        choices = [
            1 << shape_index
            for shape_index in range(len(SHAPES))
            if state[branch_index] & (1 << shape_index)
        ]
        for choice in reversed(choices):
            branch = state.copy()
            branch[branch_index] = choice
            stack.append(branch)

    raise ValueError("No single-loop repair satisfies the trace constraints.")


if __name__ == "__main__":
    input_path = Path(__file__).with_name("input_day_9")
    board = input_path.read_text(encoding="utf-8")
    total, repaired_board = repair_board(board)
    print("Part 1 print time:", total)
    circuit_time, _ = repair_single_circuit(board)
    print("Part 2 print time:", circuit_time)