"""
network.py -- Weighted undirected road graph and Dijkstra shortest paths.

Nodes represent delivery zones or hubs; edges represent two-way roads labeled
with non-negative distances in kilometers.

Time complexity : O((V + E) log V) per single-source query via binary min-heap
Space complexity: O(V + E) for the adjacency list
"""

import heapq


class RoadNetwork:
    """Adjacency-list representation of a weighted undirected road map."""

    def __init__(self):
        self.adjacency = {}

    def connect(self, zone_a, zone_b, distance_km):
        """Register a bidirectional road segment between zone_a and zone_b."""
        self.adjacency.setdefault(zone_a, []).append((zone_b, distance_km))
        self.adjacency.setdefault(zone_b, []).append((zone_a, distance_km))

    def zones(self):
        """Return all registered zone names in the network."""
        return list(self.adjacency.keys())

    def shortest_distances(self, origin):
        """
        Run Dijkstra's algorithm from origin.

        Returns:
            (dist_map, parent_map) where dist_map[z] is the shortest km from origin.
        """
        if origin not in self.adjacency:
            return {origin: 0}, {origin: None}

        dist_map = {zone: float("inf") for zone in self.adjacency}
        parent_map = {zone: None for zone in self.adjacency}
        dist_map[origin] = 0
        pq = [(0, origin)]

        while pq:
            curr_dist, curr_zone = heapq.heappop(pq)
            if curr_dist > dist_map[curr_zone]:
                continue

            for neighbor, edge_km in self.adjacency[curr_zone]:
                candidate_dist = curr_dist + edge_km
                if candidate_dist < dist_map[neighbor]:
                    dist_map[neighbor] = candidate_dist
                    parent_map[neighbor] = curr_zone
                    heapq.heappush(pq, (candidate_dist, neighbor))

        return dist_map, parent_map

    def shortest_route(self, origin, destination):
        """Reconstruct the list of zones along the shortest path origin -> destination."""
        _, parent_map = self.shortest_distances(origin)
        if destination not in parent_map:
            return []

        trail = []
        cursor = destination
        while cursor is not None:
            trail.append(cursor)
            cursor = parent_map.get(cursor)
        trail.reverse()

        return trail if trail and trail[0] == origin else []
