# SwiftDispatch — Smart Parcel & Route Optimization System (ADA Capstone)

A Python prototype that takes a manifest of shipments and a city road topology, and computes an **optimal revenue van-loading plan** alongside an **approximate shortest delivery tour** for every dispatch. It integrates four core algorithm families from Analysis & Design of Algorithms: sorting, dynamic programming, shortest-path graph search, and TSP approximation.

## Project Structure
```text
swift-dispatch-ada/
├── main.py                      CLI planner entry point
├── run.bat                      Windows one-click launcher (auto-detects Python 3.14)
├── benchmark.py                 scaling experiments; outputs CSVs and charts to results/
├── requirements.txt             optional matplotlib dependency for PNG charts
├── solvers/
│   ├── __init__.py
│   ├── sorter.py                stable merge sort
│   ├── cargo_dp.py              0/1 knapsack dynamic programming
│   ├── network.py               weighted road graph + Dijkstra
│   └── router.py                nearest-neighbour + 2-opt TSP heuristic
├── data/
│   ├── parcels_network.json     sample hub, capacity, shipments, and roads
│   └── sample_output.txt        recorded output of: python main.py --show-dp
├── tests/
│   └── test_correctness.py      verification against exact/brute-force baselines
├── results/                     benchmark CSVs, SVG charts, and captured test logs
└── docs/
    ├── DESIGN.md                Phase 1: architecture & algorithm design
    └── REPORT.md                Final report: verification, benchmarks & analysis
```

## Algorithms Used

| Domain | Module | Technique | Time Complexity |
|---|---|---|---|
| Sorting | `solvers/sorter.py` | Stable Merge Sort (urgency, then revenue) | `O(n log n)` |
| Dynamic Programming | `solvers/cargo_dp.py` | 0/1 Knapsack DP | `O(n * W)` |
| Graph Algorithms | `solvers/network.py` | Dijkstra with binary min-heap | `O((V + E) log V)` |
| Approximation | `solvers/router.py` | Nearest-Neighbour + 2-Opt local search | NN: `O(k^2)`; 2-Opt: `O(k^3)` per pass |

Here `n` = shipments, `W` = van capacity (kg), `V / E` = zones / roads, `k` = distinct delivery stops in a dispatch. Since exact TSP routing is NP-hard, a tour-construction + local-improvement heuristic is used.

## Pipeline Overview
1. Load `data/parcels_network.json`.
2. Sort shipments using `stable_merge_sort` (urgency high to low, then revenue).
3. Filter out overweight or unreachable shipments and report them cleanly.
4. Run 0/1 Knapsack DP (`select_optimal_load`) on remaining shipments to fill one van dispatch.
5. Compute pairwise shortest road distances across the dispatch's stops via Dijkstra (`RoadNetwork`).
6. Sequence stops via Nearest-Neighbour + 2-Opt (`optimize_trip_route`), starting and ending at `CentralHub`.
7. Repeat from step 4 until every deliverable shipment is dispatched.

## Running the Project
Requires Python 3.8+. Both the planner and the correctness suite use only the Python standard library.

On Windows, if `python` is not added to your `PATH`, use `run.bat` or the explicit Python path:
```powershell
.\run.bat                           # runs main.py --show-dp and tests\test_correctness.py
.\run.bat benchmark.py              # runs benchmark.py
```

Or directly with Python:
```bash
python main.py                      # plan dispatches for data/parcels_network.json
python main.py --show-dp            # include the DP matrix for Dispatch #1
python main.py path/to/input.json   # run on a custom JSON manifest
python tests/test_correctness.py    # run all correctness checks
python benchmark.py                 # generate CSVs and SVG charts in results/
pip install -r requirements.txt     # optional: also export PNG charts in benchmark.py
```

## Input Schema (`data/parcels_network.json`)
- `hub`: origin dispatch hub name
- `capacity_kg`: van payload limit in kg (integer)
- `shipments`: list of `{code, wt (int), revenue, urgency (1-3), zone}`
- `roads`: list of `[zone_a, zone_b, distance_km]` (bidirectional roads)

## Sample Output Summary
With the bundled dataset (9 shipments, 20 kg van capacity, 8 zones), the planner produces **3 dispatches** totaling **91 km**, with 2-Opt shortening Dispatch #1 from 35 km down to 29 km (see `data/sample_output.txt`).

## Verification & Benchmarks
- `tests/test_correctness.py` checks `stable_merge_sort` against `sorted()`, `select_optimal_load` against exhaustive subset brute force, `RoadNetwork` Dijkstra against Bellman-Ford, and route tours against exact permutation TSP on small graphs.
- `benchmark.py` measures scaling from 15 to 2,400 shipments and 6 to 130 stops, saving CSVs and SVG charts into `results/`. Detailed analysis is documented in `docs/REPORT.md`.

## Limitations
- Shipment weights (`wt`) must be integers for tabular DP indexing.
- Route planning is heuristic and does not guarantee the global TSP optimum.
- Multi-trip scheduling is greedy per dispatch (highest-revenue single load first) rather than globally minimizing total trip count or cross-trip mileage.
