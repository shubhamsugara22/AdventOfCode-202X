from collections import Counter
from math import prod
from pathlib import Path

input_path = Path(__file__).with_name("input_day_1")
counts = Counter(map(int, input_path.read_text().split()))

most_three = counts.most_common(3)
print("Three most common IDs:", most_three)
print("Part 1 product:", prod(id_ for id_, _ in most_three))

least_three = sorted(counts.items(), key=lambda item: (item[1], item[0]))[:3]
print("Three least common IDs:", least_three)
print("Part 2 product:", prod(id_ for id_, _ in least_three))