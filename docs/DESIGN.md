# Phase 1: SwiftDispatch Problem Design & Architecture

## 1. Problem Statement
A regional delivery van starts every shift at a central hub (`CentralHub`) with a queue of pending shipments. Because the van has a fixed weight limit (`capacity_kg`), multiple dispatches may be required. For every dispatch, the planner must decide:

1. **Cargo selection:** Which whole shipments should be loaded onto the van to maximize total delivery revenue within `capacity_kg`?
2. **Route sequencing:** In what order should the selected delivery zones be visited so the van completes a short round-trip back to the hub?

## 2. Data Model

### Shipment Records
| Field | Type | Purpose |
|---|---|---|
| `code` | string | Unique shipment identifier (`S1`, `S2`, ...) |
| `wt` | integer (kg) | Parcel weight; integer required by the DP capacity axis |
| `revenue` | number | Value earned upon delivery (maximized by knapsack DP) |
| `urgency` | integer (1–3) | Priority tier (`3` = highest urgency); primary sort key |
| `zone` | string | Destination node in the road network |

### Road Network (Weighted Undirected Graph)
- **Vertices:** Hub and delivery zones (`CentralHub`, `North`, `East`, `South`, `West`, `Midtown`, `Harbor`, `TechPark`).
- **Edges:** Two-way road links with positive distances in kilometers.
- **Storage:** Adjacency list `{zone: [(neighbor, distance_km), ...]}` in [`RoadNetwork`](../solvers/network.py), requiring `O(V + E)` memory for sparse city road graphs.

### Input Format (`data/parcels_network.json`)
```json
{
  "hub": "CentralHub",
  "capacity_kg": 20,
  "shipments": [
    {"code": "S1", "wt": 6, "revenue": 75, "urgency": 3, "zone": "East"}
  ],
  "roads": [
    ["CentralHub", "North", 5],
    ["CentralHub", "Midtown", 3]
  ]
}
```

## 3. Algorithm Selection Rationale

| Sub-problem | Chosen Algorithm | Rationale |
|---|---|---|
| Prioritize shipment manifest | **Stable Merge Sort** | Deterministic `O(n log n)` worst-case runtime (unlike Quicksort's `O(n^2)`) and preserves input ordering on ties. |
| Pack one van dispatch | **0/1 Knapsack (DP)** | Shipments cannot be split; greedy value-to-weight ratios fail on discrete weights, whereas DP guarantees exact optimal revenue in `O(n * W)`. |
| Zone-to-zone shortest paths | **Dijkstra (min-heap)** | All road lengths are non-negative, allowing exact single-source shortest paths in `O((V + E) log V)`. |
| Order delivery stops | **Nearest-Neighbour + 2-Opt** | Exact TSP is NP-hard (`O(k!)`). Nearest-Neighbour builds a valid tour in `O(k^2)`, and 2-Opt untangles route crossings to reduce mileage. |

## 4. End-to-End Pipeline

```text
 parcels_network.json
         |
         v
 [1] Load hub, capacity_kg, shipments, roads
         |
         v
 [2] STABLE MERGE SORT (urgency desc, then revenue desc)
         |
         v
 [3] Filter overweight / unreachable shipments
         |
         v
 +-> [4] KNAPSACK DP on pending shipments -> select van load
 |        |
 |        v
 |   [5] Extract unique destination zones (stops)
 |        |
 |        v
 |   [6] DIJKSTRA pairwise distances across {hub} U stops
 |        |
 |        v
 |   [7] NEAREST-NEIGHBOUR tour -> 2-OPT refinement -> expand road path
 |        |
 |        v
 |   [8] Print dispatch manifest, stop order, road trail, distance
 |        |
 +--------+  repeat while deliverable shipments remain
```

## 5. Key Assumptions & Trade-Offs
- Roads are symmetric (bidirectional) with integer/non-negative kilometer weights.
- Each dispatch begins and ends at `CentralHub`.
- Urgency drives manifest ordering and tie-breaking, while 0/1 Knapsack maximizes total revenue per van trip.
- Multi-trip scheduling is greedy across dispatches (optimal single-trip value first), trading global trip-count optimality for simplicity and explainability.
