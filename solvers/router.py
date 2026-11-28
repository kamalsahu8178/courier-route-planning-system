"""
router.py -- Route sequencing via Nearest-Neighbour + 2-Opt TSP Approximation.

Finding the exact shortest closed tour over k stops is the Travelling Salesman
Problem (NP-hard, O(k!) brute force). We construct a fast initial tour with
Nearest-Neighbour in O(k^2) and refine it using 2-Opt edge swaps.

Note on 2-Opt complexity:
  Each pass evaluates O(k^2) segment reversals and recomputes tour length in
  O(k), giving O(k^3) per pass (kept explicit for clarity; delta evaluation
  would lower each pass to O(k^2)).
"""


def pairwise_distances(network, locations):
    """Precompute shortest road distances between every pair in locations."""
    matrix = {}
    for src in locations:
        dist_map, _ = network.shortest_distances(src)
        matrix[src] = {dst: dist_map.get(dst, float("inf")) for dst in locations}
    return matrix


def tour_distance(tour, dist_matrix):
    """Compute total distance (km) along an ordered sequence of stops."""
    return sum(dist_matrix[tour[idx]][tour[idx + 1]] for idx in range(len(tour) - 1))


def greedy_nearest_tour(hub, stops, dist_matrix):
    """Construct a closed round-trip tour starting and ending at hub."""
    tour = [hub]
    remaining = list(stops)
    current = hub

    while remaining:
        nearest = min(remaining, key=lambda stop: dist_matrix[current][stop])
        tour.append(nearest)
        remaining.remove(nearest)
        current = nearest

    tour.append(hub)
    return tour


def improve_with_two_opt(tour, dist_matrix):
    """Iteratively reverse tour segments whenever doing so reduces total distance."""
    best_tour = list(tour)
    best_len = tour_distance(best_tour, dist_matrix)
    improved = True

    while improved:
        improved = False
        for i in range(1, len(best_tour) - 2):
            for j in range(i + 1, len(best_tour) - 1):
                candidate = (
                    best_tour[:i]
                    + best_tour[i : j + 1][::-1]
                    + best_tour[j + 1 :]
                )
                cand_len = tour_distance(candidate, dist_matrix)
                if cand_len < best_len:
                    best_tour = candidate
                    best_len = cand_len
                    improved = True

    return best_tour


def optimize_trip_route(network, hub, stops):
    """
    Plan an approximate shortest round-trip route covering all stops.

    Returns:
        (improved_tour, improved_km, nn_km)
    """
    locations = [hub] + list(stops)
    dist_matrix = pairwise_distances(network, locations)
    nn_tour = greedy_nearest_tour(hub, stops, dist_matrix)
    best_tour = improve_with_two_opt(nn_tour, dist_matrix)
    return best_tour, tour_distance(best_tour, dist_matrix), tour_distance(nn_tour, dist_matrix)
