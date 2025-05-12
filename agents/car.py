import numpy as np
from mapping.osm_map import haversine
from agents.agent import Agent

class Car(Agent):
    """
    A vehicle agent that moves along a sequence of GPS nodes
    at a specified speed (in km/h).
    """

    def __init__(self, route_node_ids, nodes_dict, speed_kmh: float = 50):
        # Build the path of (lat, lon) points
        coords = [nodes_dict[n][0:2] for n in route_node_ids if n in nodes_dict]
        self.path = np.array(coords)

        # Compute cumulative distances (in meters) along the path
        dists_m = [
            haversine(lat1, lon1, lat2, lon2)
            for (lat1, lon1), (lat2, lon2) in zip(coords, coords[1:])
        ]
        self.cumdist = np.concatenate(([0], np.cumsum(dists_m)))
        self.total_m = float(self.cumdist[-1])

        # Convert speed to meters per second
        self.speed_m_s = speed_kmh * 1000 / 3600
        self.position_m = 0.0

    def step(self, dt: float):
        """
        Advance the car by speed_m_s * dt meters along the path,
        wrapping around at the end.
        """
        self.position_m = (self.position_m + self.speed_m_s * dt) % self.total_m

    def get_pos_at(self, position: float) -> tuple[float, float]:
        """
        Return interpolated (lat, lon) at a given distance along the path.
        """
        pos = position % self.total_m
        idx = np.searchsorted(self.cumdist, pos) - 1
        idx = max(0, min(idx, len(self.path) - 2))
        frac = (pos - self.cumdist[idx]) / (self.cumdist[idx + 1] - self.cumdist[idx])
        lat = (1 - frac) * self.path[idx][0] + frac * self.path[idx + 1][0]
        lon = (1 - frac) * self.path[idx][1] + frac * self.path[idx + 1][1]
        return lat, lon

    def get_pos(self) -> tuple[float, float]:
        """
        Return current (lat, lon) position.
        """
        return self.get_pos_at(self.position_m)

    def get_heading_vector(self, delta_m: float = None) -> tuple[float, float]:
        """
        Compute a small displacement vector (dlat, dlon) by moving
        delta_m meters ahead on the path (default = 2 * speed_m_s).
        """
        if delta_m is None:
            delta_m = self.speed_m_s * 2
        lat1, lon1 = self.get_pos()
        lat2, lon2 = self.get_pos_at(self.position_m + delta_m)
        return lat2 - lat1, lon2 - lon1
