import math
from model.traffic_rule import TrafficRule
from agents.car_agent import CarAgent
from agents.pedestrian_agent import PedestrianAgent

class PedestrianCrossingRule(TrafficRule):
    """
    Cars must yield to pedestrians on crosswalks:
    - If a pedestrian's "on_crosswalk" flag is True and
      within YIELD_DIST meters, stop before the pedestrian.
    """
    # Detection range in meters
    YIELD_DIST = 20.0  # Adjust this as needed

    def __init__(self, model):
        super().__init__(model)

    def max_advance(self, agent: CarAgent, desired_move: float) -> float:
        # Only apply to cars
        if not isinstance(agent, CarAgent):
            return desired_move

        # Check all pedestrians
        for ped in self.model.agents_by_type[PedestrianAgent]:
            if not getattr(ped, 'on_crosswalk', False):
                continue
            dx = agent.x - ped.x
            dy = agent.y - ped.y
            # If pedestrian is within yield distance
            if dx*dx + dy*dy <= self.YIELD_DIST ** 2:
                # Compute actual distance
                dist = math.hypot(dx, dy)
                # Stop agent so that it remains stop_gap before pedestrian
                stop_distance = max(0.0, dist - agent.stop_gap)
                # Do not exceed its intended movement
                return min(desired_move, stop_distance)

        # No pedestrian conflict
        return desired_move
