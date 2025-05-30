# test_distance_map.py

import random
import math
import matplotlib.pyplot as plt
from matplotlib import cm

from mapping.map_loader import MapLoader

def calculate_bearing(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Compute forward azimuth (bearing) from point 1 to point 2 in degrees [0,360).
    """
    φ1 = math.radians(lat1)
    φ2 = math.radians(lat2)
    Δλ = math.radians(lon2 - lon1)
    x = math.sin(Δλ) * math.cos(φ2)
    y = math.cos(φ1)*math.sin(φ2) - math.sin(φ1)*math.cos(φ2)*math.cos(Δλ)
    θ = math.degrees(math.atan2(x, y))
    return (θ + 360) % 360

def angle_difference(b1: float, b2: float) -> float:
    """
    Smallest difference between two bearings in degrees [0,180].
    """
    d = abs(b1 - b2) % 360
    return d if d <= 180 else 360 - d

def sample_pairs(loader: MapLoader, num_tests: int, angle_threshold: float):
    """
    Sample random pairs of points on random edges whose road bearings
    differ by <= angle_threshold. Returns list of (lon1, lat1, lon2, lat2)
    and count of skipped pairs.
    """
    G = loader.road_graph
    edges = list(G.edges)
    valid = []
    skipped = 0

    for _ in range(num_tests):
        u1, v1 = random.choice(edges)
        u2, v2 = random.choice(edges)

        # compute bearings of each edge
        lat_u1, lon_u1 = loader.nodes[u1][:2]
        lat_v1, lon_v1 = loader.nodes[v1][:2]
        b1 = calculate_bearing(lat_u1, lon_u1, lat_v1, lon_v1)

        lat_u2, lon_u2 = loader.nodes[u2][:2]
        lat_v2, lon_v2 = loader.nodes[v2][:2]
        b2 = calculate_bearing(lat_u2, lon_u2, lat_v2, lon_v2)

        if angle_difference(b1, b2) > angle_threshold:
            skipped += 1
            continue

        # sample random point on each edge
        t1 = random.random()
        lat1 = lat_u1 + (lat_v1 - lat_u1) * t1
        lon1 = lon_u1 + (lon_v1 - lon_u1) * t1

        t2 = random.random()
        lat2 = lat_u2 + (lat_v2 - lat_u2) * t2
        lon2 = lon_u2 + (lon_v2 - lon_u2) * t2

        valid.append((lon1, lat1, lon2, lat2))

    return valid, skipped

def draw_segments_with_labels(
    loader: MapLoader,
    segments: list[tuple[float,float,float,float]],
    num_segments: int = 10
):
    """
    Plot the road network and draw `num_segments` straight segments between
    sampled pairs, each in a distinct color and labeled with its length.
    """
    fig, ax = plt.subplots(figsize=(10,10))
    ax.set_title(f"Top {num_segments} straight segments")
    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")

    # draw base road network in light gray
    for u, v in loader.road_graph.edges:
        lat_u, lon_u = loader.nodes[u][:2]
        lat_v, lon_v = loader.nodes[v][:2]
        ax.plot([lon_u, lon_v], [lat_u, lat_v], linewidth=0.5, color="#DDDDDD")

    cmap = cm.get_cmap("tab10", num_segments)

    for i, (lon1, lat1, lon2, lat2) in enumerate(segments[:num_segments]):
        # compute haversine distance in meters
        length_m = loader.haversine(lat1, lon1, lat2, lon2)

        color = cmap(i)
        ax.plot([lon1, lon2], [lat1, lat2], color=color, linewidth=2)

        # midpoint for label
        mx = (lon1 + lon2) / 2
        my = (lat1 + lat2) / 2
        ax.text(mx, my, f"{length_m:.1f} m",
                color=color, fontsize=9,
                ha="center", va="center",
                bbox=dict(boxstyle="round,pad=0.2", fc="white", ec=color))

    plt.tight_layout()
    plt.show()

if __name__ == "__main__":
    OSM_PATH     = "data/craiova_electroputere.osm"
    NUM_TESTS    = 500
    ANGLE_THRESH = 45.0
    NUM_SEGMENTS = 10

    loader = MapLoader(OSM_PATH)
    segments, skipped = sample_pairs(loader, NUM_TESTS, ANGLE_THRESH)
    print(f"Tested {NUM_TESTS}, skipped {skipped}, plotting {NUM_SEGMENTS} segments")

    draw_segments_with_labels(loader, segments, num_segments=NUM_SEGMENTS)
