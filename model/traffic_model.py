# model/traffic_model.py

import math
import numpy as np
import random
from mesa import Model
from agents.pedestrian_agent import PedestrianAgent
from agents.car_agent import CarAgent
from mapping.map_loader import MapLoader
from mapping.map_renderer import MapRenderer
from model.rule_engine import RuleEngine
from model.safety_distance_rule import calculate_bearing, ANGLE_THRESHOLD


class TrafficModel(Model):
    """Mesa model for pedestrians, cars, traffic lights, and trip-time tracking.
    Supports two scenarios: "default" and "icy_road".
    """

    def __init__(
        self,
        osm_file: str,
        num_peds: int = 50,
        num_cars: int = 20,
        min_car_gap: float = 30.0,
        dt: float = 0.1,
        scenario: str = "default",
        seed=None,
    ):
        super().__init__(seed=seed)
        self.osm_map = MapLoader(osm_file)
        self.renderer = MapRenderer(self.osm_map, figsize=(8, 6), dpi=100)
        self.m_per_px = self.renderer.m_per_px
        self.dt = dt
        self.min_gap = min_car_gap
        self.num_peds = num_peds
        self.num_cars = num_cars
        self.completed_trips = 0
        self.total_trip_time = 0.0

        self.signal_timer = 0.0

        # Scenario selection
        self.scenario = scenario

        # Precompute projection parameters (fixed map center)
        nodes = list(self.osm_map.nodes.values())
        lats = np.array([coord[0] for coord in nodes])
        lons = np.array([coord[1] for coord in nodes])
        self._base_lat = float(lats.mean())
        self._base_lon = float(lons.mean())
        self._m_per_deg_lat = 111_320.0
        self._m_per_deg_lon = 111_320.0 * math.cos(math.radians(self._base_lat))

        # Setup traffic signals (green/red cycles)
        self.signals = {}
        green_duration, red_duration = 30.0, 30.0
        for lat, lon in self.osm_map.traffic_signals:
            node = self.osm_map._find_nearest_node(lat, lon)
            self.signals[node] = {
                "state": "green",  # voiture
                "timer": 0.0,
                "green_duration": green_duration,
                "red_duration": red_duration,
                "pedestrian_state": "red"  # piéton
            }

        # Instantiate RuleEngine
        self.rule_engine = RuleEngine(self)

        # Spawn pedestrians
        for _ in range(self.num_peds):
            PedestrianAgent(self)

        # Spawn cars, ensuring minimum spacing at spawn
        cars = []
        attempts = 0
        while len(cars) < self.num_cars and attempts < self.num_cars * 10:
            attempts += 1
            car = CarAgent(self)
            if not getattr(car, "alive", False):
                continue

            # Assign ice awareness if in icy_road scenario
            if self.scenario == "icy_road":
                car.aware_of_ice = random.random() < 0.5

            too_close = False
            for other in cars:
                if (
                    self.osm_map.haversine(car.lat, car.lon, other.lat, other.lon)
                    < self.min_gap
                ):
                    too_close = True
                    car.remove()
                    break
            if not too_close:
                cars.append(car)

    @property
    def average_trip_time(self) -> float:
        if self.completed_trips > 0:
            return self.total_trip_time / self.completed_trips
        return 0.0

    def step(self):
        # 1) Update traffic lights
        # 1) Update traffic lights (car and pedestrian)
        self.signal_timer += self.dt
        cycle_time = self.signals[next(iter(self.signals))]["green_duration"] + \
                     self.signals[next(iter(self.signals))]["red_duration"]

        for sig in self.signals.values():
            t = self.signal_timer % cycle_time

            if t < sig["green_duration"]:
                sig["state"] = "green"
                sig["pedestrian_state"] = "red"
            elif t < sig["green_duration"] + 3.0:
                sig["state"] = "red"
                sig["pedestrian_state"] = "red"
            elif t < sig["green_duration"] + sig["red_duration"] - 3.0:
                sig["state"] = "red"
                sig["pedestrian_state"] = "green"
            else:
                sig["state"] = "red"
                sig["pedestrian_state"] = "red"

        # 2) Move all agents (cars now handle braking/acceleration in their step())
        self.agents.do("step")

        # 3) Assign front_agent to each car via vectorized computation
        cars = [c for c in self.agents_by_type[CarAgent] if getattr(c, "alive", False)]
        n = len(cars)
        if n < 2:
            self.steps += 1
            return

        # 3a) Project lat/lon to local meters
        lat_arr = np.array([c.lat for c in cars])
        lon_arr = np.array([c.lon for c in cars])
        xs = (lon_arr - self._base_lon) * self._m_per_deg_lon
        ys = (lat_arr - self._base_lat) * self._m_per_deg_lat

        # 3b) Compute bearings of each car's current edge
        edge_bear = np.array(
            [
                calculate_bearing(
                    *self.osm_map.nodes[c.current_edge[0]][:2],
                    *self.osm_map.nodes[c.current_edge[1]][:2],
                )
                for c in cars
            ]
        )

        # 3c) Pairwise differences in x/y
        dx = xs[np.newaxis, :] - xs[:, np.newaxis]
        dy = ys[np.newaxis, :] - ys[:, np.newaxis]

        # 3d) Edge alignment mask
        eb_diff = np.abs(edge_bear[:, None] - edge_bear[None, :])
        eb_diff = np.minimum(eb_diff, 360.0 - eb_diff)
        mask_edge = eb_diff <= ANGLE_THRESHOLD

        # 3e) Direction alignment mask
        dir_bear = (np.degrees(np.arctan2(dx, dy)) + 360.0) % 360.0
        db_diff = np.abs(dir_bear - edge_bear[:, None])
        db_diff = np.minimum(db_diff, 360.0 - db_diff)
        mask_dir = db_diff <= ANGLE_THRESHOLD

        # Exclude self
        mask = mask_edge & mask_dir
        np.fill_diagonal(mask, False)

        # 3f) Compute squared distances
        dist_sq = dx * dx + dy * dy
        dist_sq[~mask] = np.inf

        # 3g) Assign front_agent
        jmin = np.argmin(dist_sq, axis=1)
        for i, c in enumerate(cars):
            if dist_sq[i, jmin[i]] < np.inf:
                c.front_agent = cars[jmin[i]]
            else:
                c.front_agent = None

        # 4) Advance Mesa's internal step counter
        self.steps += 1
