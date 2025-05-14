import numpy as np

from agents.car_agent import Car


def init_cars(osm_map, nb_car, speed_kmh):
    cars = [Car(osm_map, speed_kmh=speed_kmh) for _ in range(nb_car)]
    return cars

def step_all(cars: list[Car], dt: float):
    """
    Advance all cars by dt seconds, using their speed_m_s.
    """
    for car in cars:
        car.step(dt)
