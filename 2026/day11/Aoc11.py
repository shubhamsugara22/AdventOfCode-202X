import re
from pathlib import Path


INSTRUCTION_PATTERN = re.compile(
    r"acc = (?:acc \+ (-?\d+)|(-?\d+) - acc)"
    r"(?: if acc ([<>]) (-?\d+))?"
)


def parse_program(program):
    instructions = []
    for line_number, raw_line in enumerate(program.splitlines(), start=1):
        line = raw_line.strip()
        if not line:
            continue

        match = INSTRUCTION_PATTERN.fullmatch(line)
        if not match:
            raise ValueError(f"Invalid instruction on line {line_number}: {line!r}")

        add_value, subtract_value, operator, threshold = match.groups()
        instructions.append(
            (
                int(add_value) if add_value is not None else None,
                int(subtract_value) if subtract_value is not None else None,
                operator,
                int(threshold) if threshold is not None else None,
            )
        )
    return instructions


def run_program(program, initial_value=2026):
    accumulator = initial_value

    for add_value, subtract_value, operator, threshold in parse_program(program):
        if operator:
            if operator == "<" and not accumulator < threshold:
                continue
            if operator == ">" and not accumulator > threshold:
                continue

        if add_value is not None:
            accumulator += add_value
        else:
            accumulator = subtract_value - accumulator

    return accumulator


def merge_intervals(intervals):
    merged = []
    for start, end in sorted(intervals):
        if merged and start <= merged[-1][1] + 1:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    return merged


def intersect_interval(interval, lower=None, upper=None):
    start, end = interval
    if lower is not None:
        start = max(start, lower)
    if upper is not None:
        end = min(end, upper)
    return (start, end) if start <= end else None


def preimage_of_target(program, target=2026):
    intervals = [(target, target)]

    for add_value, subtract_value, operator, threshold in reversed(parse_program(program)):
        if operator == "<":
            active_bounds = (None, threshold - 1)
            inactive_bounds = (threshold, None)
        elif operator == ">":
            active_bounds = (threshold + 1, None)
            inactive_bounds = (None, threshold)
        else:
            active_bounds = (None, None)
            inactive_bounds = None

        previous = []
        if inactive_bounds is not None:
            for interval in intervals:
                clipped = intersect_interval(interval, *inactive_bounds)
                if clipped is not None:
                    previous.append(clipped)

        for start, end in intervals:
            if add_value is not None:
                source_interval = (start - add_value, end - add_value)
            else:
                source_interval = (subtract_value - end, subtract_value - start)
            clipped = intersect_interval(source_interval, *active_bounds)
            if clipped is not None:
                previous.append(clipped)

        intervals = merge_intervals(previous)
        if not intervals:
            break

    return intervals


def count_location_ids(program, target=2026):
    return sum(end - start + 1 for start, end in preimage_of_target(program, target))


if __name__ == "__main__":
    input_path = Path(__file__).with_name("input_day_11")
    program = input_path.read_text(encoding="utf-8")
    print("Location ID:", run_program(program))
    print("Location IDs producing item 2026:", count_location_ids(program))