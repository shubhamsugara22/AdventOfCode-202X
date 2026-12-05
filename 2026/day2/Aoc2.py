from collections import Counter
from pathlib import Path


COLORS = "roygbv"


def total_distance(program):
    position = 0
    distance = 0

    for color in program.strip():
        if color not in COLORS:
            raise ValueError(f"Invalid waypoint color: {color!r}")

        target = COLORS.index(color)
        steps = (target - position) % len(COLORS)
        if steps == 0:
            steps = len(COLORS)

        distance += steps
        position = target

    return distance


def maximum_distance(program):
    remaining = Counter(program.strip())
    position = 0
    distance = 0

    while remaining:
        next_color = max(
            (color for color in COLORS if remaining[color]),
            key=lambda color: (COLORS.index(color) - position - 1) % len(COLORS) + 1,
        )
        steps = (COLORS.index(next_color) - position - 1) % len(COLORS) + 1
        distance += steps
        position = COLORS.index(next_color)
        remaining[next_color] -= 1
        if remaining[next_color] == 0:
            del remaining[next_color]

    return distance


if __name__ == "__main__":
    input_path = Path(__file__).with_name("input_day_2")
    program = input_path.read_text(encoding="utf-8")
    print("Part 1 distance:", total_distance(program))
    print("Part 2 distance:", maximum_distance(program))