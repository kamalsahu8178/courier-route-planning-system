"""
cargo_dp.py -- 0/1 Knapsack via Dynamic Programming for van load selection.

Given a set of candidate shipments and an integer van capacity (kg), selects a
subset of whole shipments that maximizes total revenue without exceeding weight.

State definition:
  dp[i][w] = maximum revenue achievable from the first i shipments under cap w

Time complexity : O(n * max_capacity)
Space complexity: O(n * max_capacity)
Note: shipment weights ('wt') must be non-negative integers.
"""


def compute_dp_matrix(shipments, max_capacity):
    """Build and return the (n + 1) x (max_capacity + 1) DP table."""
    count = len(shipments)
    dp = [[0] * (max_capacity + 1) for _ in range(count + 1)]

    for row in range(1, count + 1):
        item_wt = shipments[row - 1]["wt"]
        item_rev = shipments[row - 1]["revenue"]
        prev_row = dp[row - 1]
        curr_row = dp[row]

        for cap in range(max_capacity + 1):
            best = prev_row[cap]
            if item_wt <= cap:
                with_item = prev_row[cap - item_wt] + item_rev
                if with_item > best:
                    best = with_item
            curr_row[cap] = best

    return dp


def select_optimal_load(shipments, max_capacity):
    """
    Solve 0/1 knapsack for the given shipments and integer capacity.

    Returns:
        (max_revenue, selected_shipments)
    """
    count = len(shipments)
    dp = compute_dp_matrix(shipments, max_capacity)

    # Reconstruct selected items by walking backwards from dp[count][max_capacity].
    selected = []
    rem_cap = max_capacity
    for row in range(count, 0, -1):
        if dp[row][rem_cap] != dp[row - 1][rem_cap]:
            item = shipments[row - 1]
            selected.append(item)
            rem_cap -= item["wt"]

    selected.reverse()
    return dp[count][max_capacity], selected


def format_dp_matrix(shipments, max_capacity):
    """Format the full DP table as readable text for diagnostic output."""
    dp = compute_dp_matrix(shipments, max_capacity)
    lines = ["\nDP Matrix (rows = shipments considered, columns = capacity in kg):"]
    header = f"{'Item':<13}" + "".join(f"{cap:>5}" for cap in range(max_capacity + 1))
    lines.append(header)
    lines.append(f"{'(empty)':<13}" + "".join(f"{val:>5}" for val in dp[0]))

    for row, item in enumerate(shipments, start=1):
        label = f"{item['code']} (w={item['wt']})"
        lines.append(f"{label:<13}" + "".join(f"{val:>5}" for val in dp[row]))

    lines.append(f"Optimal revenue at capacity {max_capacity} kg: {dp[len(shipments)][max_capacity]}")
    return "\n".join(lines)
