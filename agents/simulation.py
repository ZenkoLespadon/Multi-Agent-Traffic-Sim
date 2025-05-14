import numpy as np
from agents.car_agent import Car

def init_cars(osm_map, nb_car: int = 50, speed_kmh: float = 50) -> list[Car]:
    return [Car(osm_map, speed_kmh) for _ in range(nb_car)]

def step_all(cars: list[Car], dt: float) -> list[Car]:
    alive = []
    for car in cars:
        car.step(dt)
        if car.alive:
            alive.append(car)
    return alive
