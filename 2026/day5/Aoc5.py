import re
from pathlib import Path


def parse_buttons(button_text):
    tokens = re.findall(r"\[([^\]]+)\]", button_text)
    if button_text.count("[") != len(tokens) or button_text.count("]") != len(tokens):
        raise ValueError("Malformed button list.")

    buttons = []
    for token in tokens:
        if token in ("oct", "bksp"):
            buttons.append((token,))
        elif "->" in token:
            source, destination = token.split("->", 1)
            if len(source) != 1 or len(destination) != 1 or not source.isdigit() or not destination.isdigit():
                raise ValueError(f"Invalid replacement button: [{token}]")
            buttons.append(("replace", source, destination))
        elif token.startswith("*") or token.startswith("/"):
            operation = "multiply" if token[0] == "*" else "divide"
            operand = int(token[1:])
            if operation == "divide" and operand == 0:
                raise ValueError("A division button cannot divide by zero.")
            buttons.append((operation, operand))
        elif token.isdigit():
            buttons.append(("append", token))
        else:
            raise ValueError(f"Unknown button: [{token}]")

    return buttons


def press_button(value, button, max_value=None):
    operation = button[0]

    if operation == "append":
        digit = button[1]
        result = int(str(value) + digit) if value else int(digit)
    elif operation == "multiply":
        result = value * button[1]
    elif operation == "divide":
        result = value // button[1]
    elif operation == "replace":
        result = int(str(value).replace(button[1], button[2]))
    elif operation == "oct":
        result = int(format(value, "o"))
    elif operation == "bksp":
        result = value // 10
    else:
        raise ValueError(f"Unknown operation: {operation}")

    return value if max_value is not None and result > max_value else result


def reachable_values(buttons, max_presses=3):
    reachable = {0}
    frontier = {0}

    for _ in range(max_presses):
        frontier = {
            press_button(value, button)
            for value in frontier
            for button in buttons
        }
        reachable.update(frontier)

    return reachable


def reachable_values_unlimited(buttons, max_value=9999):
    reachable = {0}
    frontier = [0]
    index = 0

    while index < len(frontier):
        value = frontier[index]
        index += 1

        for button in buttons:
            result = press_button(value, button, max_value)
            if result not in reachable:
                reachable.add(result)
                frontier.append(result)

    return reachable


def solve(button_text):
    buttons = parse_buttons(button_text)
    values = reachable_values(buttons)
    return sum(values), values


def solve_unlimited(button_text):
    buttons = parse_buttons(button_text)
    values = reachable_values_unlimited(buttons)
    return sum(values), values


if __name__ == "__main__":
    input_path = Path(__file__).with_name("input_day_5")
    button_text = input_path.read_text(encoding="utf-8")
    total, values = solve(button_text)
    print("Part 1 distinct reachable values:", len(values))
    print("Part 1 sum:", total)

    unlimited_total, unlimited_values = solve_unlimited(button_text)
    print("Part 2 distinct reachable values:", len(unlimited_values))
    print("Part 2 sum:", unlimited_total)