"""
test_correctness.py -- Verification suite for SwiftDispatch solvers.

Compares each core algorithm against an independent brute-force or exact
reference implementation:
  1. stable_merge_sort    vs Python built-in sorted() + stability verification
  2. select_optimal_load  vs exhaustive subset enumeration (0/1 knapsack)
  3. shortest_distances   vs Bellman-Ford single-source shortest paths
  4. route optimization   vs exhaustive permutation TSP optimum (small k)

Run:  python tests/test_correctness.py
"""

import itertools
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from solvers.sorter import stable_merge_sort
from solvers.cargo_dp import select_optimal_load
from solvers.network import RoadNetwork
from solvers.router import (
    pairwise_distances,
    greedy_nearest_tour,
    improve_with_two_opt,
    tour_distance,
)


def build_connected_network(num_zones, rng):
    """Create a random connected RoadNetwork with zones CentralHub, Z1, Z2, ..."""
    zone_names = ["CentralHub"] + [f"Z{i}" for i in range(1, num_zones)]
    net = RoadNetwork()
    for i in range(1, num_zones):
        net.connect(zone_names[i], zone_names[rng.randrange(i)], rng.randint(1, 25))
    for _ in range(num_zones):
        u, v = rng.sample(zone_names, 2)
        net.connect(u, v, rng.randint(1, 25))
    return net, zone_names


def bellman_ford_reference(network, origin):
    """Independent Bellman-Ford reference for shortest distances."""
    dist = {z: float("inf") for z in network.adjacency}
    dist[origin] = 0
    for _ in range(len(network.adjacency) - 1):
        for u in network.adjacency:
            for v, km in network.adjacency[u]:
                if dist[u] + km < dist[v]:
                    dist[v] = dist[u] + km
    return dist


def brute_force_load(shipments, max_capacity):
    """Exhaustive subset check for 0/1 knapsack optimality."""
    best_rev = 0
    for size in range(len(shipments) + 1):
        for subset in itertools.combinations(shipments, size):
            if sum(item["wt"] for item in subset) <= max_capacity:
                best_rev = max(best_rev, sum(item["revenue"] for item in subset))
    return best_rev


def brute_force_tsp(hub, stops, dist_matrix):
    """Exhaustive permutation check for exact minimum tour distance."""
    best_len = float("inf")
    for order in itertools.permutations(stops):
        tour = [hub] + list(order) + [hub]
        best_len = min(best_len, tour_distance(tour, dist_matrix))
    return best_len


def verify_merge_sort():
    rng = random.Random(101)
    for _ in range(250):
        sample = [rng.randint(0, 60) for _ in range(rng.randint(0, 45))]
        assert stable_merge_sort(sample) == sorted(sample)
        assert stable_merge_sort(sample, descending=True) == sorted(sample, reverse=True)

    tied = [("k1", 2), ("k2", 2), ("k3", 1), ("k4", 2)]
    ordered_tags = [entry[0] for entry in stable_merge_sort(tied, key_fn=lambda e: e[1])]
    assert ordered_tags == ["k3", "k1", "k2", "k4"]
    print("PASS  stable_merge_sort matches sorted() on 250 random lists (stability verified)")


def verify_knapsack_dp():
    rng = random.Random(102)
    for _ in range(200):
        n = rng.randint(1, 10)
        shipments = [
            {"code": f"S{i}", "wt": rng.randint(1, 12), "revenue": rng.randint(5, 120)}
            for i in range(n)
        ]
        cap = rng.randint(1, 35)
        best_rev, chosen = select_optimal_load(shipments, cap)
        assert best_rev == brute_force_load(shipments, cap)
        assert sum(item["wt"] for item in chosen) <= cap
        assert sum(item["revenue"] for item in chosen) == best_rev
    print("PASS  select_optimal_load equals brute-force knapsack on 200 random cases")


def verify_dijkstra():
    rng = random.Random(103)
    for _ in range(100):
        net, _ = build_connected_network(rng.randint(3, 16), rng)
        dijkstra_dist, _ = net.shortest_distances("CentralHub")
        bf_dist = bellman_ford_reference(net, "CentralHub")
        assert dijkstra_dist == bf_dist
    print("PASS  RoadNetwork Dijkstra matches Bellman-Ford on 100 random networks")


def verify_routing():
    rng = random.Random(104)
    worst_nn_ratio = 1.0
    worst_2opt_ratio = 1.0

    for _ in range(60):
        k = rng.randint(3, 7)
        net, names = build_connected_network(k + 1, rng)
        stops = names[1:]
        dist_matrix = pairwise_distances(net, names)

        nn_tour = greedy_nearest_tour("CentralHub", stops, dist_matrix)
        opt_tour = improve_with_two_opt(nn_tour, dist_matrix)
        exact_km = brute_force_tsp("CentralHub", stops, dist_matrix)

        for tour in (nn_tour, opt_tour):
            assert tour[0] == tour[-1] == "CentralHub"
            assert sorted(tour[1:-1]) == sorted(stops)

        nn_km = tour_distance(nn_tour, dist_matrix)
        opt_km = tour_distance(opt_tour, dist_matrix)
        assert opt_km <= nn_km
        assert opt_km >= exact_km

        worst_nn_ratio = max(worst_nn_ratio, nn_km / exact_km)
        worst_2opt_ratio = max(worst_2opt_ratio, opt_km / exact_km)

    print("PASS  tours are valid round-trips; 2-Opt never worse than Nearest-Neighbour")
    print(
        f"      worst ratio vs exact TSP (60 cases, 3-7 stops): "
        f"Nearest-Neighbour x{worst_nn_ratio:.2f}, 2-Opt x{worst_2opt_ratio:.2f}"
    )


if __name__ == "__main__":
    verify_merge_sort()
    verify_knapsack_dp()
    verify_dijkstra()
    verify_routing()
    print("\nAll verification checks passed.")
