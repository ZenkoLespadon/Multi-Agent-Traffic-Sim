# model/pedestrian_crossing_rule.py

import math
from model.traffic_rule import TrafficRule
from agents.car_agent import CarAgent
from agents.pedestrian_agent import PedestrianAgent

class PedestrianCrossingRule(TrafficRule):
    """
    Cars must yield to pedestrians on crosswalks:
      - If a pedestrian’s `on_crosswalk` is True and within YIELD_DIST meters,
        then the car must come to a stop `extra_safety_gap` meters before that pedestrian.
    """

    YIELD_DIST = 20.0  # meters detection range

    def __init__(self, model):
        super().__init__(model)

    def max_advance(self, agent: CarAgent, desired_move: float) -> float:
        # Only apply to CarAgent
        if not isinstance(agent, CarAgent):
            return desired_move

        for ped in self.model.agents_by_type[PedestrianAgent]:
            if not getattr(ped, "on_crosswalk", False):
                continue

            dx = agent.x - ped.x
            dy = agent.y - ped.y
            if dx*dx + dy*dy <= self.YIELD_DIST ** 2:
                dist = math.hypot(dx, dy)
                stop_distance = max(0.0, dist - agent.extra_safety_distance)
                return min(desired_move, stop_distance)

        return desired_move
