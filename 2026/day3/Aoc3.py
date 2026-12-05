from itertools import combinations
from pathlib import Path


def parse_map(map_text):
    rows = [line.strip() for line in map_text.splitlines() if line.strip()]
    if not rows:
        return []

    width = len(rows[0])
    if any(len(row) != width for row in rows):
        raise ValueError("The map must be rectangular.")
    if any(cell not in ".#" for row in rows for cell in row):
        raise ValueError("The map may contain only '.' and '#'.")
    return rows


def count_squares(map_text):
    rows = parse_map(map_text)
    if not rows:
        return 0

    width = len(rows[0])
    square_count = 0
    for top in range(len(rows) - 1):
        for bottom in range(top + 1, len(rows)):
            side = bottom - top
            if side >= width:
                continue

            for left in range(width - side):
                right = left + side
                if (
                    rows[top][left] == "#"
                    and rows[top][right] == "#"
                    and rows[bottom][left] == "#"
                    and rows[bottom][right] == "#"
                ):
                    square_count += 1

    return square_count


def count_all_squares(map_text):
    rows = parse_map(map_text)
    if not rows:
        return 0

    height = len(rows)
    width = len(rows[0])
    trees = {
        (column, row)
        for row, line in enumerate(rows)
        for column, cell in enumerate(line)
        if cell == "#"
    }
    squares = set()

    def add_if_square(corners):
        if all(
            0 <= x < width and 0 <= y < height and (x, y) in trees
            for x, y in corners
        ):
            squares.add(tuple(sorted(corners)))

    for (x1, y1), (x2, y2) in combinations(trees, 2):
        dx = x2 - x1
        dy = y2 - y1
        perpendicular = (-dy, dx)

        for direction in (1, -1):
            px, py = direction * perpendicular[0], direction * perpendicular[1]
            add_if_square(
                (
                    (x1, y1),
                    (x2, y2),
                    (x2 + px, y2 + py),
                    (x1 + px, y1 + py),
                )
            )

        x_sum = x1 + x2
        y_sum = y1 + y2
        if (x_sum - dy) % 2 == 0 and (y_sum + dx) % 2 == 0:
            add_if_square(
                (
                    (x1, y1),
                    (x2, y2),
                    ((x_sum - dy) // 2, (y_sum + dx) // 2),
                    ((x_sum + dy) // 2, (y_sum - dx) // 2),
                )
            )

    return len(squares)


if __name__ == "__main__":
    input_path = Path(__file__).with_name("input_day_3")
    forest_map = input_path.read_text(encoding="utf-8")
    print("Part 1 squares:", count_squares(forest_map))
    print("Part 2 squares:", count_all_squares(forest_map))