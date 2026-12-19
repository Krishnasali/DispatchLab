# DispatchLab

**Python 3.12 · Dynamic programming · Local search · Canvas 2D**

Plan delivery trips from a single depot under a load limit. Compare a simple input-order baseline with exact optimization and a faster heuristic. Drag stops, change demand and export the resulting visit sequence.

![Optimized routes in the default 18-stop synthetic service area](preview.png)

## Run locally

Python 3.12 is sufficient. From this directory run

```sh
python app.py
```

Open [the planner](http://127.0.0.1:8713/). On Windows you can use `py -3.12 app.py`. Press Ctrl+C to stop the server.

1. Toggle **Input order** and **Optimized**. The initial seeded 18-stop example produced four trips totaling 73.73 km, saving 50.9% against the input order in this simulation.
2. Select the 8-stop demo. Compare **Automatic** and **Heuristic only** without changing the stops.
3. Drag a stop or click an empty area to add one. Use the selected stop panel to adjust demand. Lower the capacity and inspect trip loads.
4. Export the optimized visit order as CSV. Trip distance is repeated on every stop of a trip. Sum one value per trip to avoid double counting.

## Model

The service area is a 20 × 12 km rectangle. The origin is the upper left, with x increasing eastward and y southward. The depot is at (10, 6). Each stop must be served exactly once. Every trip starts and ends at the depot and has the same load capacity. The objective minimizes total Euclidean distance with an unrestricted number of trips. It does not minimize vehicle count or travel time.

### Solver design

- The baseline packs stops in input order, returning to the depot when the next load would exceed capacity.
- Through 10 stops, automatic mode computes the shortest depot tour for each feasible subset using a Held–Karp recurrence. A second dynamic program partitions the unserved stops into trips. Requiring the next subset to contain the lowest remaining stop avoids enumerating trip permutations. Subset partitioning has exponential cost, roughly O(3ⁿ).
- For larger problems, Clarke–Wright savings joins compatible route endpoints. Local search compares segment reversals and inter-trip relocations, choosing the most profitable move at each iteration for up to 120 iterations. It also improves the baseline and retains the best feasible candidate including the original baseline. The heuristic has no optimality guarantee.

## Verify the results

```sh
python -m unittest -v
python benchmark.py
```

The tests compare the exact solver against all orders and trip breaks on a six-stop instance. They check coverage, loads and baseline distance for sizes through 50 stops.

The benchmark uses 30 seeded nine-stop scenarios with capacity 16. The heuristic matched the optimum within numerical tolerance on **16 of 30**. Its mean distance gap was **1.28%** and its largest gap was **5.42%**. The gap is heuristic distance divided by optimal distance, minus one. These numbers describe the supplied generator and cannot establish a bound on other inputs.

## JSON API

Send a JSON object to `POST /api/run` on the local server.

```json
{
  "points": [{"x": 4, "y": 2, "demand": 3}, {"x": 8, "y": 9, "demand": 5}],
  "capacity": 10,
  "method": "auto"
}
```

The response includes baseline and optimized distance, saved fraction, exact-solver status and ordered routes. Stop numbers are one-based positions in the input. The API accepts 1–50 stops, positive integer capacity up to 200, and demand no larger than capacity. Choose `heuristic` to bypass the exact solver.

The grid is illustrative. Real dispatch requires road-network distances, schedules and additional operational constraints. A good extension is a travel-time matrix with separate departure and return costs. The reversal formula would also need to handle asymmetric distances.

## Development

Run these checks in the project directory after setup. They exercise the local web server, the browser assets and the core algorithms. The benchmark uses synthetic inputs.

```sh
python -m unittest -v
python benchmark.py
```

[Automated tests](https://github.com/Krishnasali/DispatchLab/actions/workflows/tests.yml) · [Contribution guide](CONTRIBUTING.md) · [Report a bug](https://github.com/Krishnasali/DispatchLab/issues/new)

## Maintainer

[Krishna Sali](https://github.com/Krishnasali) · Developed with AI assistance. This prototype uses synthetic examples and runs on the local machine.
