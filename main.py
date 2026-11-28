"""
main.py -- SwiftDispatch: Smart Parcel & Route Optimization System.

Execution pipeline:
  1. Load shipment manifest and road topology from JSON.
  2. Order shipments by urgency (high -> low), breaking ties by revenue (Merge Sort).
  3. Pack each van trip to maximize revenue within capacity (0/1 Knapsack DP).
  4. Compute shortest zone-to-zone paths on the road map (Dijkstra).
  5. Sequence delivery stops into a round-trip tour (Nearest-Neighbour + 2-Opt).
  6. Repeat packing and routing until all deliverable shipments are dispatched.

Usage:
  python main.py
  python main.py --show-dp
  python main.py path/to/custom_input.json
"""

import json
import os
import sys

from solvers.sorter import stable_merge_sort
from solvers.cargo_dp import select_optimal_load, format_dp_matrix
from solvers.network import RoadNetwork
from solvers.router import optimize_trip_route


def load_manifest(file_path):
    """Read shipment and road configuration from a JSON file."""
    with open(file_path, "r", encoding="utf-8") as handle:
        return json.load(handle)


def build_road_network(road_list):
    """Construct a RoadNetwork instance from [zone_a, zone_b, km] triples."""
    net = RoadNetwork()
    for zone_a, zone_b, km in road_list:
        net.connect(zone_a, zone_b, km)
    return net


def expand_road_traversal(network, stop_sequence):
    """Expand an abstract stop order into every intermediate road junction."""
    full_trail = [stop_sequence[0]]
    for idx in range(len(stop_sequence) - 1):
        leg = network.shortest_route(stop_sequence[idx], stop_sequence[idx + 1])
        full_trail.extend(leg[1:])
    return full_trail


def partition_deliverable(shipments, capacity_kg, dist_from_hub):
    """Separate feasible shipments from overweight or unreachable ones."""
    feasible, skipped = [], []
    for item in shipments:
        if item["wt"] > capacity_kg:
            skipped.append((item, "exceeds van capacity"))
        elif dist_from_hub.get(item["zone"], float("inf")) == float("inf"):
            skipped.append((item, "zone unreachable from hub"))
        else:
            feasible.append(item)
    return feasible, skipped


def main():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    default_input = os.path.join(base_dir, "data", "parcels_network.json")
    show_dp = "--show-dp" in sys.argv
    positional = [arg for arg in sys.argv[1:] if not arg.startswith("--")]
    input_path = positional[0] if positional else default_input

    config = load_manifest(input_path)
    hub = config["hub"]
    capacity_kg = config["capacity_kg"]
    network = build_road_network(config["roads"])

    # Step 1: Sort shipments by urgency descending, then revenue descending.
    ordered = stable_merge_sort(
        config["shipments"],
        key_fn=lambda item: (item["urgency"], item["revenue"]),
        descending=True,
    )

    print("=" * 64)
    print(" SWIFTDISPATCH -- SMART PARCEL & ROUTE OPTIMIZATION SYSTEM")
    print("=" * 64)
    print(f"Dispatch Hub: {hub} | Van Capacity: {capacity_kg} kg\n")
    print("Prioritized Shipment Manifest (urgency high -> low):")
    print(f"  {'Code':<6} {'Wt':>4} {'Revenue':>8} {'Urgency':>8}  Zone")
    for item in ordered:
        print(
            f"  {item['code']:<6} {item['wt']:>4} {item['revenue']:>8} "
            f"{item['urgency']:>8}  {item['zone']}"
        )

    dist_from_hub, _ = network.shortest_distances(hub)
    pending, skipped = partition_deliverable(ordered, capacity_kg, dist_from_hub)

    # Step 2: Iteratively pack trips and optimize delivery routes.
    dispatch_num = 0
    total_distance_km = 0

    while pending:
        dispatch_num += 1
        if show_dp and dispatch_num == 1:
            print(format_dp_matrix(pending, capacity_kg))

        max_rev, packed = select_optimal_load(pending, capacity_kg)
        if not packed:
            break

        packed_codes = {item["code"] for item in packed}
        pending = [item for item in pending if item["code"] not in packed_codes]

        unique_zones = []
        for item in packed:
            if item["zone"] not in unique_zones:
                unique_zones.append(item["zone"])

        tour, opt_km, nn_km = optimize_trip_route(network, hub, unique_zones)
        road_trail = expand_road_traversal(network, tour)
        total_distance_km += opt_km
        payload_kg = sum(item["wt"] for item in packed)

        print("\n" + "-" * 64)
        print(f" DISPATCH #{dispatch_num}")
        print("-" * 64)
        print(f"Manifest      : {', '.join(item['code'] for item in packed)}")
        print(f"Payload       : {payload_kg}/{capacity_kg} kg | Total Revenue: {max_rev}")
        print(f"Stop Sequence : {' -> '.join(tour)}")
        print(f"Road Traversal: {' -> '.join(road_trail)}")
        print(f"Trip Distance : {opt_km} km (nearest-neighbour baseline: {nn_km} km)")

    print("\n" + "=" * 64)
    print(f" Total Dispatches: {dispatch_num} | Combined Distance: {total_distance_km} km")
    if skipped:
        print(" Undelivered Shipments:")
        for item, reason in skipped:
            print(f"   {item['code']} ({reason})")
    print("=" * 64)


if __name__ == "__main__":
    main()
