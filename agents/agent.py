from abc import ABC, abstractmethod

class Agent(ABC):
    """
    Abstract base class for all moving entities in the simulation.
    """

    @abstractmethod
    def step(self, dt: float):
        """
        Advance the agent by dt seconds.
        """
        pass

    @abstractmethod
    def get_pos(self) -> tuple[float, float]:
        """
        Return the current (lat, lon) position of the agent.
        """
        pass

    @abstractmethod
    def get_heading_vector(self, delta_m: float = None) -> tuple[float, float]:
        """
        Return a small (dlat, dlon) vector indicating heading.
        """
        pass
