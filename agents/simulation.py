# simulation.py
from agents.car_agent import Car

class Simulation:
    """Encapsulates your agent-based simulation: creation and advancement of cars."""
    def __init__(self, osm_map, nb_car: int = 50, speed_kmh: float = 50):
        self.osm_map    = osm_map
        self.nb_car     = nb_car
        self.speed_kmh  = speed_kmh
        self.cars       = []

    def init_cars(self) -> list[Car]:
        """Instantiate cars and store them."""
        self.cars = [Car(self.osm_map, self.speed_kmh) for _ in range(self.nb_car)]
        return self.cars

    def step_all(self, dt: float) -> list[Car]:
        """Advance each car, remove dead ones."""
        alive = []
        for car in self.cars:
            car.step(dt)
            if getattr(car, "alive", True):
                alive.append(car)
        self.cars = alive
        return self.cars
