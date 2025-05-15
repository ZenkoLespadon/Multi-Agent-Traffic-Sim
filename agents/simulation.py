# agents/simulation.py
from agents.car_agent import Car
from agents.pedestrian_agent import Pedestrian

class Simulation:
    """Encapsulates your agent-based simulation: creation and advancement of cars and pedestrians."""
    def __init__(self, osm_map, nb_car: int = 50, nb_pedestrian: int = 50, speed_kmh: float = 50):
        self.osm_map = osm_map
        self.nb_car = nb_car
        self.nb_pedestrian = nb_pedestrian
        self.speed_kmh = speed_kmh
        self.cars = []
        self.pedestrians = []

    def init_cars(self) -> list:
        """Instantiate cars and store them."""
        self.cars = [Car(self.osm_map, self.speed_kmh) for _ in range(self.nb_car)]
        return self.cars

    def init_pedestrians(self) -> list:
        """Instantiate pedestrians and store them."""
        self.pedestrians = [Pedestrian(self.osm_map, speed_kmh=5) for _ in range(self.nb_pedestrian)]
        return self.pedestrians

    def step_all(self, dt: float) -> tuple[list, list]:
        """Advance each car and pedestrian, remove dead ones."""
        alive_cars = []
        for car in self.cars:
            car.step(dt)
            if getattr(car, "alive", True):
                alive_cars.append(car)
        self.cars = alive_cars

        alive_pedestrians = []
        for pedestrian in self.pedestrians:
            pedestrian.step(dt)
            if getattr(pedestrian, "alive", True):
                alive_pedestrians.append(pedestrian)
        self.pedestrians = alive_pedestrians

        return self.cars, self.pedestrians