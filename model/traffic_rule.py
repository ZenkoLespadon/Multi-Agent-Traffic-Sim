# model/traffic_rule.py

from abc import ABC, abstractmethod
from agents.car_agent import CarAgent


class TrafficRule(ABC):
    """Abstract base for a traffic rule."""

    def __init__(self, model):
        self.model = model

    @abstractmethod
    def max_advance(self, agent: CarAgent, desired_move: float) -> float:
        pass
