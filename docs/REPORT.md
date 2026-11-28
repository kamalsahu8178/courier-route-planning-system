# SwiftDispatch — Smart Parcel & Route Optimization System: Final Report

**Author:** [Your Name]  **Roll No.:** [Your Roll No.]  **Course:** Analysis & Design of Algorithms

> Runtime measurements below were recorded on the test machine (best of 3 trials per point, fixed random seeds). Exact millisecond timings vary by CPU, while algorithm outputs, tour distances, and verification checks are deterministic.

## 1. Introduction
SwiftDispatch is a modular courier planning prototype that turns a raw shipment queue and road map into actionable dispatch manifests and delivery routes. It demonstrates four core algorithmic paradigms working together in a unified pipeline: **divide-and-conquer sorting, dynamic programming, greedy shortest-path search, and local-search TSP approximation**. Full architectural details appear in [`DESIGN.md`](DESIGN.md).

## 2. System Design Summary (Phase 1)
- **Data schema:** Shipments carry `{code, wt, revenue, urgency, zone}`; roads form a weighted undirected graph stored as an adjacency list in [`RoadNetwork`](../solvers/network.py).
- **Pipeline:** `stable_merge_sort` -> feasibility filter -> `select_optimal_load` (0/1 Knapsack DP) -> `pairwise_distances` (Dijkstra) -> `greedy_nearest_tour` + `improve_with_two_opt` -> repeat per dispatch.

## 3. Prioritization & Load Packing (Phase 2)

**Manifest sorting.** [`stable_merge_sort`](../solvers/sorter.py) orders shipments by `urgency` (3 -> 1) and breaks ties by `revenue` in guaranteed `O(n log n)` time while maintaining stability.

**0/1 Knapsack DP.** `dp[row][cap]` stores the best revenue achievable using the first `row` shipments within `cap` kg. On the bundled sample (`9` shipments, `capacity_kg = 20`), the final rows of the DP matrix (`data/sample_output.txt`, `python main.py --show-dp`) are:

```text
Item             0    1    2    3    4    5    6    7    8    9   10   11   12   13   14   15   16   17   18   19   20
S9 (w=5)         0    0    0   40   40   60   75   85  100  115  125  135  150  160  175  185  200  210  225  235  245
S8 (w=4)         0    0    0   40   55   60   75   95  100  115  130  140  155  170  180  190  205  215  230  240  255
S4 (w=4)         0    0    0   40   55   60   75   95  100  115  130  140  155  170  180  190  205  215  230  240  255
```

Optimal revenue for 20 kg is **255**. Backtracking selects **S1 (6 kg), S6 (3 kg), S5 (7 kg), S8 (4 kg)** = 20/20 kg. Subsequent iterations pack Dispatches #2 and #3:

| Dispatch | Packed Shipments | Payload | Revenue |
|---|---|---|---|
| #1 | S1, S6, S5, S8 | 20/20 kg | 255 |
| #2 | S7, S2, S9 | 19/20 kg | 220 |
| #3 | S3, S4 | 12/20 kg | 140 |

## 4. Network Shortest Paths & Routing (Phase 3)
The sample city graph spans 8 zones connected by 12 bidirectional roads (`3` to `11` km). For each dispatch, Dijkstra builds the exact pairwise distance matrix across `CentralHub` and the trip's unique zones, Nearest-Neighbour constructs a round trip, and 2-Opt reverses crossed segments:

| Dispatch | Stop Sequence | Expanded Road Traversal | Distance (NN Baseline) |
|---|---|---|---|
| #1 | CentralHub -> North -> East -> Midtown -> South -> CentralHub | CentralHub -> North -> East -> Midtown -> South -> Midtown -> CentralHub | **29 km** (NN: 35 km) |
| #2 | CentralHub -> North -> TechPark -> Harbor -> CentralHub | CentralHub -> North -> TechPark -> Harbor -> East -> Midtown -> CentralHub | **31 km** (NN: 31 km) |
| #3 | CentralHub -> West -> Harbor -> CentralHub | CentralHub -> West -> South -> Harbor -> East -> Midtown -> CentralHub | **31 km** (NN: 31 km) |

Combined across 3 dispatches: **91 km**. Notably, 2-Opt eliminates a tour crossing in Dispatch #1 to save **6 km** (17.1% shorter than Nearest-Neighbour alone), and Dijkstra routes non-adjacent legs through shortest intermediate junctions (e.g., `Harbor -> East -> Midtown -> CentralHub`).

## 5. Verification & Performance Analysis (Phase 4)

### 5.1 Correctness Verification (`python tests/test_correctness.py`)
| Verification Check | Outcome |
|---|---|
| `stable_merge_sort` vs Python `sorted()` across 250 random lists + stability check | PASS |
| `select_optimal_load` vs exhaustive subset brute force across 200 random cases | PASS |
| `RoadNetwork` Dijkstra vs Bellman-Ford across 100 random connected graphs | PASS |
| Round-trip validity & 2-Opt monotonicity (`2-Opt <= NN`) across 60 cases | PASS |
| Tour optimality gap (60 small cases, 3–7 stops vs exact TSP) | NN up to **1.26x** optimal; 2-Opt up to **1.10x** |

### 5.2 Experiment A: End-to-End Pipeline Scaling (`capacity = 250 kg`)
| Shipments | Zones | Stops in Trip | Merge Sort (ms) | Knapsack DP (ms) | Dijkstra Matrix (ms) | Nearest-Neighbour (ms) |
|---|---|---|---|---|---|---|
| 15 | 12 | 6 | 0.028 | 0.574 | 0.119 | 0.005 |
| 60 | 30 | 21 | 0.155 | 1.918 | 1.306 | 0.036 |
| 120 | 60 | 33 | 0.355 | 3.617 | 3.281 | 0.082 |
| 300 | 150 | 53 | 1.094 | 9.527 | 19.627 | 0.341 |
| 600 | 300 | 73 | 2.487 | 21.105 | 50.974 | 0.384 |
| 1200 | 600 | 110 | 5.182 | 41.285 | 152.632 | 1.060 |
| 2400 | 1200 | 141 | 13.722 | 85.157 | 453.498 | 2.435 |

![Experiment A Runtime Chart](../results/pipeline_runtime.svg)

### 5.3 Experiment B: Route Optimization Scaling vs Delivery Stops
| Stops | Dijkstra Matrix (ms) | Nearest-Neighbour (ms) | 2-Opt (ms) | NN Length (km) | 2-Opt Length (km) | Distance Saved |
|---|---|---|---|---|---|---|
| 6 | 0.118 | 0.009 | 0.099 | 82 | 71 | 13.4% |
| 12 | 0.273 | 0.014 | 0.586 | 73 | 62 | 15.1% |
| 24 | 1.581 | 0.066 | 2.644 | 250 | 234 | 6.4% |
| 48 | 4.500 | 0.172 | 37.925 | 427 | 351 | 17.8% |
| 90 | 16.536 | 0.556 | 264.550 | 829 | 725 | 12.5% |
| 130 | 33.403 | 1.149 | 1143.210 | 1247 | 1076 | 13.7% |

![Experiment B Runtime Chart](../results/route_runtime.svg)

### 5.4 Scaling Observations
- **Merge Sort** scaled from 0.028 ms at 15 shipments to 13.722 ms at 2,400 shipments (~490x runtime for 160x input size), consistent with `O(n log n)` growth plus small-input recursion overhead.
- **Knapsack DP** scaled roughly linearly with shipment count (160x more shipments -> ~148x runtime: 0.574 ms to 85.157 ms) because `VAN_CAPACITY` remained fixed at 250 kg (`O(n * W)`).
- **Dijkstra Pairwise Matrix** overtook Knapsack DP beyond 300 shipments and reached 453.498 ms at 2,400 shipments because both the number of stops per trip (6 -> 141) and the underlying graph size (12 -> 1,200 zones) grew simultaneously.
- **Nearest-Neighbour** stayed near-instantaneous across all sizes (1.149 ms at 130 stops).
- **2-Opt** dominated route planning at larger stop counts (1,143.2 ms at 130 stops vs 1.15 ms for Nearest-Neighbour), reflecting its `O(k^3)` per-pass full-tour recalculation. In return, it cut tour distances by **6.4% to 17.8%** across all tested stop counts.

### 5.5 Optimization Opportunities
1. **O(1) Delta Evaluation in 2-Opt:** Replace full `tour_distance(candidate)` calls with an edge-delta check (`d(i-1, j) + d(i, j+1) - d(i-1, i) - d(j, j+1)`), reducing each pass from `O(k^3)` to `O(k^2)`.
2. **Global All-Pairs Caching:** Cache Dijkstra outputs across dispatches rather than recomputing shortest paths for overlapping zones on every trip.
3. **Target-Bounded Dijkstra:** Terminate Dijkstra early once all required stops in the current trip have been settled.
4. **Zone-Aware Clustering:** Grouping nearby zones before knapsack selection can prevent cross-city zigzags across separate dispatches.
5. **Stronger TSP Heuristics:** Pairing Christofides / MST-based 2-approximation with Or-opt node relocations can further tighten worst-case bounds.

## 6. Conclusion
SwiftDispatch demonstrates how classical sorting, dynamic programming, graph shortest paths, and approximation heuristics compose cleanly into a real-world logistics planner. Exhaustive verification confirms exactness of the sorting, knapsack, and shortest-path components, while scaling benchmarks confirm theoretical asymptotic behavior and pinpoint 2-Opt tour recalculation and repeated Dijkstra runs as the primary optimization targets.
