"""Compare the heuristic to exact solutions for reproducible small instances."""
from statistics import mean
from random import Random

from engine import run


def compare():
    gaps = []
    for seed in range(30):
        rng = Random(seed)
        points = [dict(x=rng.uniform(0, 20), y=rng.uniform(0, 12), demand=rng.randint(1, 8))
                  for _ in range(9)]
        case = dict(points=points, capacity=16)
        optimal = run(case)["distance"]
        estimate = run(dict(case, method="heuristic"))["distance"]
        gaps.append(max(0, estimate/optimal-1))
    print("30 synthetic nine-stop scenarios, capacity 16")
    print(f"Exact matches within tolerance: {sum(gap < 1e-8 for gap in gaps)}")
    print(f"Mean gap: {mean(gaps):.2%}, worst gap: {max(gaps):.2%}")


if __name__ == "__main__":
    compare()
