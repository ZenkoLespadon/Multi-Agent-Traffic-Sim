import numpy as np
from agents.car import Car

def init_cars(osm_map, num: int = 50, speed_kmh: float = 50) -> list[Car]:
    """
    Initialize a list of Car instances on valid routes,
    each with a random starting position.
    """
    valid_routes = [
        r for r in osm_map.routes
        if sum(1 for n in r if n in osm_map.nodes) >= 2
    ]
    cars = []
    for i in range(num):
        route = valid_routes[i % len(valid_routes)]
        car = Car(route, osm_map.nodes, speed_kmh)
        # assign a random start position in meters
        car.position_m = np.random.random() * car.total_m
        cars.append(car)
    return cars

def step_all(cars: list[Car], dt: float):
    """
    Advance all cars by dt seconds.
    """
    for car in cars:
        car.step(dt)
