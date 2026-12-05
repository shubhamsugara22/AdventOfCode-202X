from pathlib import Path


COLORS = set("roygbv")


def minimum_instruction_count(barcode):
    barcode = barcode.strip()
    if not barcode:
        return 0
    if any(color != "?" and color not in COLORS for color in barcode):
        raise ValueError(f"Invalid barcode: {barcode!r}")

    for period in range(1, len(barcode) + 1):
        pattern = [None] * period
        compatible = True

        for index, color in enumerate(barcode):
            if color == "?":
                continue

            slot = index % period
            if pattern[slot] is None:
                pattern[slot] = color
            elif pattern[slot] != color:
                compatible = False
                break

        if compatible:
            return period

    raise RuntimeError("No compatible instruction sequence found.")


def total_instruction_count(barcodes):
    return sum(minimum_instruction_count(line) for line in barcodes.splitlines() if line.strip())


if __name__ == "__main__":
    input_path = Path(__file__).with_name("input_day_4")
    barcode_list = input_path.read_text(encoding="utf-8")
    print("Total required instructions:", total_instruction_count(barcode_list))

    single_barcode = "".join(barcode_list.split())
    print("Part 2 required instructions:", minimum_instruction_count(single_barcode))