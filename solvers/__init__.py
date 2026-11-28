"""Core algorithm solvers for SwiftDispatch."""

from .sorter import stable_merge_sort
from .cargo_dp import compute_dp_matrix, select_optimal_load, format_dp_matrix
from .network import RoadNetwork
from .router import (
    pairwise_distances,
    tour_distance,
    greedy_nearest_tour,
    improve_with_two_opt,
    optimize_trip_route,
)

__all__ = [
    "stable_merge_sort",
    "compute_dp_matrix",
    "select_optimal_load",
    "format_dp_matrix",
    "RoadNetwork",
    "pairwise_distances",
    "tour_distance",
    "greedy_nearest_tour",
    "improve_with_two_opt",
    "optimize_trip_route",
]
