# model/rule_engine.py

from line_profiler import profile

from model.pedestrian_crossing_rule import PedestrianCrossingRule
from model.red_light_rule import RedLightRule
from model.safety_distance_rule import SafetyDistanceRule
from model.yield_rule import YieldRule


class RuleEngine:

    def __init__(self, model):
        self.rules = [
            RedLightRule(model),
            PedestrianCrossingRule(model),
            SafetyDistanceRule(model),
            YieldRule(model),
        ]


    def compute_move(self, agent, desired_move: float) -> float:
        move = desired_move
        i = 0
        while i < len(self.rules) and move > 0.0:
            move = self.rules[i].max_advance(agent, move)
            i += 1
        return move

