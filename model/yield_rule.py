# traffic/rules/yield_rule.py

from agents.car_agent import CarAgent
from model.traffic_rule import TrafficRule


class YieldRule(TrafficRule):
    def max_advance(self, agent: CarAgent, desired_move: float) -> float:
        # si l'agent arrive sur un noeud à cédez-le-passage,
        # vérifier présence de véhicule prioritaire, etc.
        # pour l'instant on laisse passer
        return desired_move
