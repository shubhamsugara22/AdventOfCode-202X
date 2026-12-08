import re
from functools import lru_cache
from math import isqrt
from pathlib import Path


PART_TWO_OFFSET = 100_000_000_000_000


def parse_input(text):
    seed_match = re.search(r"^Seed:\s*(\w+)\s*$", text, re.MULTILINE)
    start_match = re.search(r"^Password start:\s*(\d+)\s*$", text, re.MULTILINE)
    length_match = re.search(r"^Password length:\s*(\d+)\s*$", text, re.MULTILINE)
    if not seed_match or not start_match or not length_match:
        raise ValueError("Input must specify Seed, Password start, and Password length.")

    return seed_match.group(1), int(start_match.group(1)), int(length_match.group(1))


def generate_password(seed, password_start, password_length):
    if password_start < 1:
        raise ValueError("Password start must be a 1-based positive position.")
    if password_length < 0:
        raise ValueError("Password length cannot be negative.")

    letters = seed
    step = 1
    required_length = password_start - 1 + password_length

    while len(letters) < required_length:
        copied = letters[step - 1:step - 1 + step]
        if len(copied) != step:
            raise ValueError(f"Not enough letters to perform step {step}.")
        letters += copied[::-1]
        step += 1

    start_index = password_start - 1
    return letters[start_index:start_index + password_length]


def solve(text):
    seed, password_start, password_length = parse_input(text)
    return generate_password(seed, password_start, password_length)


def generate_password_at_large_offset(seed, password_start, password_length):
    if password_start < 1:
        raise ValueError("Password start must be a 1-based positive position.")
    if password_length < 0:
        raise ValueError("Password length cannot be negative.")

    @lru_cache(maxsize=None)
    def character_at(index):
        if index < len(seed):
            return seed[index]

        steps_of_growth = index + 1 - len(seed)
        step = (isqrt(1 + 8 * steps_of_growth) - 1) // 2
        while step * (step + 1) // 2 < steps_of_growth:
            step += 1

        previous_length = len(seed) + (step - 1) * step // 2
        offset_in_copy = index - previous_length
        source_index = 2 * step - 2 - offset_in_copy
        return character_at(source_index)

    first_index = password_start - 1
    return "".join(
        character_at(index)
        for index in range(first_index, first_index + password_length)
    )


def solve_part_two(text):
    seed, password_start, password_length = parse_input(text)
    return generate_password_at_large_offset(
        seed,
        password_start + PART_TWO_OFFSET,
        password_length,
    )


if __name__ == "__main__":
    input_path = Path(__file__).with_name("input_day_8")
    puzzle_input = input_path.read_text(encoding="utf-8")
    print("Part 1 password:", solve(puzzle_input))
    print("Part 2 password:", solve_part_two(puzzle_input))