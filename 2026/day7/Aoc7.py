import re
from fractions import Fraction
from pathlib import Path


AT_PATTERN = re.compile(r"([A-Z]+) is at (-?\d+),(-?\d+)")
OFFSET_PATTERN = re.compile(r"([A-Z]+) is ([+-]\d+),([+-]\d+) from ([A-Z]+)")
BETWEEN_PATTERN = re.compile(r"([A-Z]+) is between ([A-Z]+) and ([A-Z]+)")


def parse_instructions(text):
    instructions = {}

    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue

        if match := AT_PATTERN.fullmatch(line):
            name, x, y = match.groups()
            instruction = ("at", int(x), int(y))
        elif match := OFFSET_PATTERN.fullmatch(line):
            name, dx, dy, origin = match.groups()
            instruction = ("offset", origin, int(dx), int(dy))
        elif match := BETWEEN_PATTERN.fullmatch(line):
            name, first, second = match.groups()
            instruction = ("between", first, second)
        else:
            raise ValueError(f"Unrecognized instruction: {line!r}")

        instructions.setdefault(name, []).append(instruction)

    return instructions


def locate(text, target="SHOVEL"):
    instructions = parse_instructions(text)
    if target not in instructions:
        raise ValueError(f"No instruction found for {target}")

    names = set(instructions)
    for definitions in instructions.values():
        for instruction in definitions:
            if instruction[0] == "offset":
                names.add(instruction[1])
            elif instruction[0] == "between":
                names.update(instruction[1:])

    ordered_names = [target] + sorted(names - {target})
    indexes = {name: index for index, name in enumerate(ordered_names)}
    equations = []

    def add_coefficient(coefficients, name, amount):
        index = indexes[name]
        coefficients[index] = coefficients.get(index, 0) + amount
        if coefficients[index] == 0:
            del coefficients[index]

    for name, definitions in instructions.items():
        for instruction in definitions:
            coefficients = {}
            kind = instruction[0]

            if kind == "at":
                add_coefficient(coefficients, name, 1)
                right_hand_side = (instruction[1], instruction[2])
            elif kind == "offset":
                origin, dx, dy = instruction[1:]
                add_coefficient(coefficients, name, 1)
                add_coefficient(coefficients, origin, -1)
                right_hand_side = (dx, dy)
            else:
                first, second = instruction[1:]
                add_coefficient(coefficients, name, 2)
                add_coefficient(coefficients, first, -1)
                add_coefficient(coefficients, second, -1)
                right_hand_side = (0, 0)

            equations.append((coefficients, right_hand_side))

    pivots = {}
    for coefficients, right_hand_side in equations:
        row = {index: Fraction(value) for index, value in coefficients.items()}
        rhs = [Fraction(value) for value in right_hand_side]

        while row:
            pivot = min(row)
            if pivot not in pivots:
                scale = row[pivot]
                row = {index: value / scale for index, value in row.items()}
                rhs = [value / scale for value in rhs]
                pivots[pivot] = (row, rhs)
                break

            pivot_row, pivot_rhs = pivots[pivot]
            scale = row[pivot]
            for index, value in pivot_row.items():
                updated = row.get(index, Fraction(0)) - scale * value
                if updated:
                    row[index] = updated
                else:
                    row.pop(index, None)
            rhs = [value - scale * known for value, known in zip(rhs, pivot_rhs)]

        if not row and any(rhs):
            raise ValueError("The location instructions are inconsistent")

    resolved = {}

    def resolve(index):
        if index in resolved:
            return resolved[index]
        if index not in pivots:
            return (Fraction(0), Fraction(0)), {index: Fraction(1)}

        row, rhs = pivots[index]
        constants = list(rhs)
        free_terms = {}
        for other, coefficient in row.items():
            if other == index:
                continue
            other_constants, other_terms = resolve(other)
            for axis in range(2):
                constants[axis] -= coefficient * other_constants[axis]
            for free_index, free_coefficient in other_terms.items():
                updated = free_terms.get(free_index, Fraction(0)) - coefficient * free_coefficient
                if updated:
                    free_terms[free_index] = updated
                else:
                    free_terms.pop(free_index, None)

        result = (tuple(constants), free_terms)
        resolved[index] = result
        return result

    constants, free_terms = resolve(indexes[target])
    if free_terms:
        raise ValueError(f"Could not uniquely determine coordinates for {target}")
    if any(value.denominator != 1 for value in constants):
        raise ValueError(f"{target} does not have integer coordinates")
    return tuple(int(value) for value in constants)


if __name__ == "__main__":
    input_path = Path(__file__).with_name("input_day_7")
    instructions = input_path.read_text(encoding="utf-8")
    x, y = locate(instructions)
    print(f"SHOVEL coordinates: {x},{y}")
    x, y = locate(instructions, "X")
    print(f"X coordinates: {x},{y}")