from collections import defaultdict
from mesa import Model
from agents.pedestrian_agent import PedestrianAgent
from agents.car_agent import CarAgent
from mapping.map_loader import MapLoader

class TrafficModel(Model):
    """Mesa model for pedestrians, cars, traffic signals, and trip-time tracking."""
    def __init__(
        self,
        osm_file,
        num_peds=50,
        num_cars=20,
        min_car_gap=30,
        dt=0.1,
        seed=None
    ):
        super().__init__(seed=seed)
        self.osm_map = MapLoader(osm_file)
        self.dt = dt
        self.min_gap = min_car_gap
        self.num_peds = num_peds
        self.num_cars = num_cars

        # trip-time tracking
        self.completed_trips = 0
        self.total_trip_time = 0.0

        # initialize traffic signals
        self.signals = {}
        green_dur = 30.0
        red_dur = 30.0
        for lat, lon in self.osm_map.traffic_signals:
            node = self.osm_map._find_nearest_node(lat, lon)
            self.signals[node] = {
                "state": "green",
                "timer": 0.0,
                "green_duration": green_dur,
                "red_duration": red_dur
            }

        # create pedestrian agents
        for _ in range(self.num_peds):
            PedestrianAgent(self)

        # create car agents with spacing
        cars = []
        attempts = 0
        while len(cars) < self.num_cars and attempts < self.num_cars * 10:
            attempts += 1
            car = CarAgent(self)
            if not getattr(car, 'alive', False):
                continue
            too_close = False
            for other in cars:
                dist = self.osm_map.haversine(car.lat, car.lon, other.lat, other.lon)
                if dist < self.min_gap:
                    too_close = True
                    car.remove()
                    break
            if not too_close:
                cars.append(car)

    @property
    def average_trip_time(self):
        """Compute the average duration of completed trips."""
        return (
            self.total_trip_time / self.completed_trips
            if self.completed_trips > 0
            else 0.0
        )

    def step(self):
        # update traffic light timers
        for node, sig in self.signals.items():
            sig["timer"] += self.dt
            if sig["state"] == "green" and sig["timer"] >= sig["green_duration"]:
                sig["state"] = "red"
                sig["timer"] = 0.0
            elif sig["state"] == "red" and sig["timer"] >= sig["red_duration"]:
                sig["state"] = "green"
                sig["timer"] = 0.0

        # movement
        self.agents.do("step")

        # collect live cars
        cars = [c for c in self.agents_by_type[CarAgent] if getattr(c, "alive", False)]

        # assign front_agent
        for c in cars:
            c.front_agent = None
        edge_groups = defaultdict(list)
        for c in cars:
            edge_groups[c.current_edge].append(c)
        for group in edge_groups.values():
            group.sort(key=lambda c: c.dist_on_edge, reverse=True)
            for curr, prev in zip(group[1:], group[:-1]):
                curr.front_agent = prev

        # adjust speeds
        self.agents_by_type[CarAgent].do("adjust_speed")

        # increment step counter
        self.steps += 1
