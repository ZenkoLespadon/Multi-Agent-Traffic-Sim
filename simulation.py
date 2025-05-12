import numpy as np
from car import Car

def init_cars(osm_map, num=50, speed_factor=0.00002) -> list[Car]:
    valid = [
        r for r in osm_map.routes
        if sum(1 for n in r if n in osm_map.nodes) >= 2
    ]
    cars = []
    for i in range(num):
        route = valid[i % len(valid)]
        speed = speed_factor * np.random.uniform(0.5, 1.5)
        car = Car(route, osm_map.nodes, speed=speed)
        car.position = np.random.random() * car.total
        cars.append(car)
    return cars

def step_all(cars: list[Car]):
    for car in cars:
        car.step()
