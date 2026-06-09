import math
import random

import numpy as np
from mesa import Model

from analysis.collision_analysis import CollisionAnalysis
from agents.pedestrian_agent import PedestrianAgent
from agents.car_agent import CarAgent, ResponsibleCar, HurriedCar, DistractedCar
from mapping.map_loader import MapLoader
from mapping.map_renderer import MapRenderer
from model.rule_engine import RuleEngine
from model.safety_distance_rule import calculate_bearing, ANGLE_THRESHOLD

CAR_LENGTH_M = 4.2  # Vehicle length threshold for collisions

class TrafficModel(Model):
    """Mesa model for pedestrians, cars, traffic signals, trips, and collisions."""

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
        self.traffic_scenario = scenario

        self.completed_trips = 0
        self.total_trip_time = 0.0
        self.signal_timer = 0.0

        # collision tracking
        self.collision_history = []
        self._collision_count = 0
        self.collision_analysis = CollisionAnalysis(self)

        # projection parameters
        nodes = list(self.osm_map.nodes.values())
        lats = np.array([coord[0] for coord in nodes])
        lons = np.array([coord[1] for coord in nodes])
        self._base_lat = float(lats.mean())
        self._base_lon = float(lons.mean())
        self._m_per_deg_lat = 111_320.0
        self._m_per_deg_lon = 111_320.0 * math.cos(math.radians(self._base_lat))

        # traffic signals
        self.signals = {}
        green_dur, red_dur = 30.0, 30.0
        for lat, lon in self.osm_map.traffic_signals:
            node = self.osm_map._find_nearest_node(lat, lon)
            self.signals[node] = {
                "state": "green",
                "pedestrian_state": "red",
                "timer": 0.0,
                "green_duration": green_dur,
                "red_duration": red_dur,
            }

        self.rule_engine = RuleEngine(self)

        # spawn pedestrians
        for _ in range(self.num_peds):
            PedestrianAgent(self)

        # spawn cars
        cars = []
        attempts = 0
        car_types = [ResponsibleCar, HurriedCar, DistractedCar]
        while len(cars) < self.num_cars and attempts < self.num_cars * 10:
            attempts += 1
            cls = random.choice(car_types)
            car = cls(self)
            if not getattr(car, "alive", False):
                continue
            # tag respawn step
            car.respawn_step = self.steps
            # ice awareness
            if self.traffic_scenario == "icy_road":
                car.aware_of_ice = random.random() < getattr(cls, "ice_awareness_chance", 0.5)
            # enforce spacing
            too_close = False
            for other in cars:
                if self.osm_map.haversine(car.lat, car.lon, other.lat, other.lon) < self.min_gap:
                    car.remove()
                    too_close = True
                    break
            if not too_close:
                cars.append(car)

    @property
    def average_trip_time(self) -> float:
        if self.completed_trips > 0:
            return self.total_trip_time / self.completed_trips
        return 0.0

    def step(self):
        """
        Advance model one step: update signals, move agents,
        collect collisions via safety rule, assign front agents, increment counter.
        """
        # 1) Update traffic signals
        self.signal_timer += self.dt
        cycle = (
            self.signals[next(iter(self.signals))]["green_duration"]
            + self.signals[next(iter(self.signals))]["red_duration"]
        )
        for sig in self.signals.values():
            t = self.signal_timer % cycle
            if t < sig["green_duration"]:
                sig["state"], sig["pedestrian_state"] = "green", "red"
            elif t < sig["green_duration"] + 3.0:
                sig["state"], sig["pedestrian_state"] = "red", "red"
            elif t < sig["green_duration"] + sig["red_duration"] - 3.0:
                sig["state"], sig["pedestrian_state"] = "red", "green"
            else:
                sig["state"], sig["pedestrian_state"] = "red", "red"

        # 2) Reset collision counter for this tick
        self._collision_count = 0

        # 3) Move all agents (safety rule will record collisions)
        self.agents.do("step")

        # 4) Save collision count
        self.collision_history.append(self._collision_count)

        # 5) Assign front_agent for each car
        cars = [
            a for a in self.agents
            if isinstance(a, CarAgent) and getattr(a, "alive", False)
        ]
        if len(cars) >= 2:
            lat_arr = np.array([c.lat for c in cars])
            lon_arr = np.array([c.lon for c in cars])
            xs = (lon_arr - self._base_lon) * self._m_per_deg_lon
            ys = (lat_arr - self._base_lat) * self._m_per_deg_lat

            bearings = np.array([
                calculate_bearing(
                    *self.osm_map.nodes[c.current_edge[0]][:2],
                    *self.osm_map.nodes[c.current_edge[1]][:2]
                ) for c in cars
            ])
            dx = xs[np.newaxis, :] - xs[:, np.newaxis]
            dy = ys[np.newaxis, :] - ys[:, np.newaxis]

            eb_diff = np.abs(bearings[:, None] - bearings[None, :])
            eb_diff = np.minimum(eb_diff, 360.0 - eb_diff)
            mask_edge = eb_diff <= ANGLE_THRESHOLD

            dir_bear = (np.degrees(np.arctan2(dx, dy)) + 360.0) % 360.0
            db_diff = np.abs(dir_bear - bearings[:, None])
            db_diff = np.minimum(db_diff, 360.0 - db_diff)
            mask_dir = db_diff <= ANGLE_THRESHOLD

            mask = mask_edge & mask_dir
            np.fill_diagonal(mask, False)

            dist_sq = dx * dx + dy * dy
            dist_sq[~mask] = np.inf
            jmin = np.argmin(dist_sq, axis=1)

            for i, c in enumerate(cars):
                c.front_agent = cars[jmin[i]] if dist_sq[i, jmin[i]] < np.inf else None

        # 6) Increment step counter
        self.steps += 1
