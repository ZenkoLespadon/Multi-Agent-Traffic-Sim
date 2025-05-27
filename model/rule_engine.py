# traffic/rule_engine.py
from model.red_light_rule import RedLightRule
from model.yield_rule import YieldRule


class RuleEngine:
    def __init__(self, model):
        self.rules = [
            RedLightRule(model),
            YieldRule(model),
            # PedestrianCrossingRule(model), etc.
        ]

    def compute_move(self, agent, desired_move: float) -> float:
        move = desired_move
        for rule in self.rules:
            move = rule.max_advance(agent, move)
            if move <= 0:
                break
        return move
