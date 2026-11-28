"""
benchmark.py -- Empirical runtime & scaling benchmarks for SwiftDispatch.

Runs two scaling experiments:
  Experiment A: End-to-end pipeline scaling from 15 to 2400 shipments
                (Merge Sort, Knapsack DP, Dijkstra distance table, Nearest-Neighbour).
  Experiment B: Route optimization scaling from 6 to 130 stops
                (Dijkstra distance table, Nearest-Neighbour, 2-Opt improvement,
                 and route-length reduction %).

Outputs CSV data tables and log-scale runtime charts into results/.

Run:  python benchmark.py
(Optional PNG export requires: pip install -r requirements.txt)
"""

import csv
import math
import os
import random
import time

from solvers.sorter import stable_merge_sort
from solvers.cargo_dp import select_optimal_load
from solvers.network import RoadNetwork
from solvers.router import (
    pairwise_distances,
    greedy_nearest_tour,
    improve_with_two_opt,
    tour_distance,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RESULTS_DIR = os.path.join(BASE_DIR, "results")
VAN_CAPACITY = 250
TRIALS = 3

SERIES_COLORS = ["#2563eb", "#dc2626", "#059669", "#d97706"]


def generate_network(num_zones, rng):
    """Build a random connected road network with CentralHub and Z1..Zk."""
    zone_names = ["CentralHub"] + [f"Z{i}" for i in range(1, num_zones)]
    net = RoadNetwork()
    for i in range(1, num_zones):
        net.connect(zone_names[i], zone_names[rng.randrange(i)], rng.randint(1, 25))
    for _ in range(num_zones * 2):
        u, v = rng.sample(zone_names, 2)
        net.connect(u, v, rng.randint(1, 25))
    return net, zone_names


def generate_shipments(count, zone_names, rng):
    """Create count synthetic shipments targeting non-hub zones."""
    return [
        {
            "code": f"S{i}",
            "wt": rng.randint(1, 25),
            "revenue": rng.randint(15, 250),
            "urgency": rng.randint(1, 3),
            "zone": rng.choice(zone_names[1:]),
        }
        for i in range(count)
    ]


def measure_best_ms(fn, *args, **kwargs):
    """Execute fn TRIALS times and return (result, min_elapsed_ms)."""
    fastest_ms = float("inf")
    output = None
    for _ in range(TRIALS):
        t0 = time.perf_counter()
        output = fn(*args, **kwargs)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        if elapsed_ms < fastest_ms:
            fastest_ms = elapsed_ms
    return output, fastest_ms


def run_pipeline_experiment():
    rng = random.Random(2026)
    rows = []
    for n in [15, 60, 120, 300, 600, 1200, 2400]:
        num_zones = max(12, n // 2)
        net, zone_names = generate_network(num_zones, rng)
        shipments = generate_shipments(n, zone_names, rng)

        ordered, sort_ms = measure_best_ms(
            stable_merge_sort,
            shipments,
            key_fn=lambda item: (item["urgency"], item["revenue"]),
            descending=True,
        )
        (_, packed), dp_ms = measure_best_ms(select_optimal_load, ordered, VAN_CAPACITY)

        stops = sorted({item["zone"] for item in packed})
        dist_matrix, dijkstra_ms = measure_best_ms(
            pairwise_distances, net, ["CentralHub"] + stops
        )
        _, nn_ms = measure_best_ms(greedy_nearest_tour, "CentralHub", stops, dist_matrix)

        rows.append(
            {
                "shipments": n,
                "zones": num_zones,
                "stops_in_trip": len(stops),
                "sort_ms": sort_ms,
                "knapsack_ms": dp_ms,
                "dijkstra_ms": dijkstra_ms,
                "nearest_neighbour_ms": nn_ms,
            }
        )
    return rows


def run_routing_experiment():
    rng = random.Random(77)
    rows = []
    for k in [6, 12, 24, 48, 90, 130]:
        net, zone_names = generate_network(k + 1, rng)
        stops = zone_names[1:]
        dist_matrix, dijkstra_ms = measure_best_ms(pairwise_distances, net, zone_names)
        nn_tour, nn_ms = measure_best_ms(greedy_nearest_tour, "CentralHub", stops, dist_matrix)
        opt_tour, two_opt_ms = measure_best_ms(improve_with_two_opt, nn_tour, dist_matrix)

        nn_km = tour_distance(nn_tour, dist_matrix)
        opt_km = tour_distance(opt_tour, dist_matrix)
        saved_pct = 100.0 * (nn_km - opt_km) / nn_km if nn_km else 0.0

        rows.append(
            {
                "stops": k,
                "dijkstra_ms": dijkstra_ms,
                "nearest_neighbour_ms": nn_ms,
                "two_opt_ms": two_opt_ms,
                "nn_length_km": nn_km,
                "two_opt_length_km": opt_km,
                "saved_pct": saved_pct,
            }
        )
    return rows


def export_csv(rows, filename):
    os.makedirs(RESULTS_DIR, exist_ok=True)
    path = os.path.join(RESULTS_DIR, filename)
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    return path


def display_table(heading, rows):
    print("\n" + heading)
    print("-" * len(heading))
    cols = list(rows[0].keys())
    print("  ".join(f"{col:>20}" for col in cols))
    for row in rows:
        formatted = []
        for col in cols:
            val = row[col]
            formatted.append(f"{val:>20.3f}" if isinstance(val, float) else f"{val:>20}")
        print("  ".join(formatted))


def render_svg_chart(rows, x_key, y_keys, labels, title, xlabel, svg_name):
    """Generate a standalone log-scale line chart in SVG without external packages."""
    os.makedirs(RESULTS_DIR, exist_ok=True)
    width, height = 780, 460
    pad_left, pad_right, pad_top, pad_bottom = 80, 30, 52, 60
    plot_w = width - pad_left - pad_right
    plot_h = height - pad_top - pad_bottom

    xs = [r[x_key] for r in rows]
    x_min, x_max = min(xs), max(xs)
    all_ys = [max(r[k], 1e-3) for r in rows for k in y_keys]
    log_min = math.floor(math.log10(min(all_ys)))
    log_max = math.ceil(math.log10(max(all_ys)))
    if log_max == log_min:
        log_max += 1

    def to_px_x(x_val):
        span = (x_max - x_min) or 1
        return pad_left + (x_val - x_min) / span * plot_w

    def to_px_y(y_val):
        lv = math.log10(max(y_val, 1e-4))
        return pad_top + plot_h - (lv - log_min) / (log_max - log_min) * plot_h

    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" style="background:#ffffff;font-family:Segoe UI,Arial,sans-serif">',
        f'<text x="{width/2}" y="28" text-anchor="middle" font-size="16" font-weight="600" fill="#111827">{title}</text>',
    ]

    for exp in range(log_min, log_max + 1):
        val = 10 ** exp
        py = to_px_y(val)
        svg.append(f'<line x1="{pad_left}" y1="{py:.1f}" x2="{width - pad_right}" y2="{py:.1f}" stroke="#e5e7eb" stroke-width="1"/>')
        label = f"{val:g}"
        svg.append(f'<text x="{pad_left - 10}" y="{py + 4:.1f}" text-anchor="end" font-size="11" fill="#4b5563">{label}</text>')

    for x_val in xs:
        px = to_px_x(x_val)
        svg.append(f'<line x1="{px:.1f}" y1="{pad_top}" x2="{px:.1f}" y2="{pad_top + plot_h}" stroke="#f3f4f6" stroke-width="1"/>')
        svg.append(f'<text x="{px:.1f}" y="{pad_top + plot_h + 20}" text-anchor="middle" font-size="11" fill="#4b5563">{x_val}</text>')

    svg.append(f'<rect x="{pad_left}" y="{pad_top}" width="{plot_w}" height="{plot_h}" fill="none" stroke="#9ca3af" stroke-width="1.2"/>')
    svg.append(f'<text x="{pad_left + plot_w / 2}" y="{height - 14}" text-anchor="middle" font-size="13" fill="#1f2937">{xlabel}</text>')
    svg.append(
        f'<text x="20" y="{pad_top + plot_h / 2}" text-anchor="middle" font-size="13" fill="#1f2937" '
        f'transform="rotate(-90 20 {pad_top + plot_h / 2})">Runtime (ms, log scale)</text>'
    )

    for idx, (y_key, label) in enumerate(zip(y_keys, labels)):
        color = SERIES_COLORS[idx % len(SERIES_COLORS)]
        pts = [(to_px_x(r[x_key]), to_px_y(r[y_key])) for r in rows]
        poly = " ".join(f"{px:.1f},{py:.1f}" for px, py in pts)
        svg.append(f'<polyline fill="none" stroke="{color}" stroke-width="2.2" points="{poly}"/>')
        for px, py in pts:
            svg.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="3.8" fill="{color}"/>')

    leg_x = pad_left + 16
    leg_y = pad_top + 14
    leg_h = 16 + len(labels) * 20
    svg.append(f'<rect x="{leg_x}" y="{leg_y}" width="215" height="{leg_h}" rx="4" fill="#ffffff" fill-opacity="0.92" stroke="#d1d5db"/>')
    for idx, label in enumerate(labels):
        color = SERIES_COLORS[idx % len(SERIES_COLORS)]
        ly = leg_y + 18 + idx * 20
        svg.append(f'<line x1="{leg_x + 10}" y1="{ly - 4}" x2="{leg_x + 28}" y2="{ly - 4}" stroke="{color}" stroke-width="2.4"/>')
        svg.append(f'<circle cx="{leg_x + 19}" cy="{ly - 4}" r="3.2" fill="{color}"/>')
        svg.append(f'<text x="{leg_x + 36}" y="{ly}" font-size="12" fill="#111827">{label}</text>')

    svg.append("</svg>")
    out_path = os.path.join(RESULTS_DIR, svg_name)
    with open(out_path, "w", encoding="utf-8") as handle:
        handle.write("\n".join(svg))
    print(f"SVG chart saved: {out_path}")


def render_png_chart(rows, x_key, y_keys, labels, title, xlabel, png_name):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib not installed -> PNG skipped (SVG chart generated instead).")
        return

    plt.figure(figsize=(8, 5))
    for y_key, label in zip(y_keys, labels):
        plt.plot(
            [r[x_key] for r in rows],
            [max(r[y_key], 1e-4) for r in rows],
            marker="o",
            label=label,
        )
    plt.yscale("log")
    plt.xlabel(xlabel)
    plt.ylabel("Runtime (ms, log scale)")
    plt.title(title)
    plt.grid(True, alpha=0.3)
    plt.legend()
    plt.tight_layout()
    out_path = os.path.join(RESULTS_DIR, png_name)
    plt.savefig(out_path, dpi=150)
    plt.close()
    print(f"PNG chart saved: {out_path}")


def main():
    print(f"SwiftDispatch Benchmark (van_capacity={VAN_CAPACITY} kg, best of {TRIALS} trials)")

    pipeline_rows = run_pipeline_experiment()
    display_table("Experiment A: End-to-End Pipeline Runtime vs Shipments (ms)", pipeline_rows)
    print("CSV saved:", export_csv(pipeline_rows, "pipeline_runtime.csv"))
    render_svg_chart(
        pipeline_rows,
        "shipments",
        ["sort_ms", "knapsack_ms", "dijkstra_ms", "nearest_neighbour_ms"],
        ["Merge Sort", "Knapsack DP", "Dijkstra (Distance Matrix)", "Nearest-Neighbour"],
        "Experiment A: Pipeline Step Runtime vs Number of Shipments",
        "Number of Shipments",
        "pipeline_runtime.svg",
    )
    render_png_chart(
        pipeline_rows,
        "shipments",
        ["sort_ms", "knapsack_ms", "dijkstra_ms", "nearest_neighbour_ms"],
        ["Merge Sort", "Knapsack DP", "Dijkstra (Distance Matrix)", "Nearest-Neighbour"],
        "Experiment A: Pipeline Step Runtime vs Number of Shipments",
        "Number of Shipments",
        "pipeline_runtime.png",
    )

    routing_rows = run_routing_experiment()
    display_table("Experiment B: Route Planning Runtime & Tour Length vs Stops", routing_rows)
    print("CSV saved:", export_csv(routing_rows, "route_runtime.csv"))
    render_svg_chart(
        routing_rows,
        "stops",
        ["dijkstra_ms", "nearest_neighbour_ms", "two_opt_ms"],
        ["Dijkstra (Distance Matrix)", "Nearest-Neighbour", "2-Opt Improvement"],
        "Experiment B: Route Planning Runtime vs Delivery Stops",
        "Number of Delivery Stops",
        "route_runtime.svg",
    )
    render_png_chart(
        routing_rows,
        "stops",
        ["dijkstra_ms", "nearest_neighbour_ms", "two_opt_ms"],
        ["Dijkstra (Distance Matrix)", "Nearest-Neighbour", "2-Opt Improvement"],
        "Experiment B: Route Planning Runtime vs Delivery Stops",
        "Number of Delivery Stops",
        "route_runtime.png",
    )


if __name__ == "__main__":
    main()
