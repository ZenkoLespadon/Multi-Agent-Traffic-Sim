from mesa import Model

from agents.car_agent import CarAgent
from agents.pedestrian_agent import PedestrianAgent
from mapping.map_loader import MapLoader


class TrafficModel(Model):
    """Modèle Mesa pour piétons et voitures"""
    def __init__(self, osm_file, num_peds=50, num_cars=20, min_car_gap=30, dt=0.1, seed=None):
        super().__init__(seed=seed)  # appel obligatoire
        self.osm_map   = MapLoader(osm_file)
        self.dt        = dt
        self.min_gap   = min_car_gap
        self.num_peds  = num_peds
        self.num_cars  = num_cars
        # création agents
        for _ in range(self.num_peds):
            PedestrianAgent(self)
        cars = []
        attempts = 0
        while len(cars) < self.num_cars and attempts < self.num_cars*10:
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

    def step(self):
        # activation : tous les agents font step()
        self.agents.do('step')
        self.steps += 1  # incrément automatique géré par Mesa, mais explicité si besoin
