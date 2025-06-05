# model/pedestrian_crossing_rule.py

import math
from model.traffic_rule import TrafficRule
from agents.car_agent import CarAgent
from agents.pedestrian_agent import PedestrianAgent

class PedestrianCrossingRule(TrafficRule):
    """
    Cars must yield to pedestrians on crosswalks:
      - A pedestrian is considered 'on_crosswalk' only if within DETECT_RADIUS of a crosswalk segment.
      - Once on_crosswalk is True, cars only react if they are close enough to that same segment.
      - If a car is within YIELD_DIST meters of the crossing segment where the pedestrian is,
        it stops immediately (allowed_move=0).
      - Pedestrians wait on the crosswalk until no moving car is within YIELD_DIST of that segment.
    """

    YIELD_DIST = 15.0       # meters: how far a car looks ahead toward the segment
    DETECT_RADIUS = 2.0     # meters: how far a pedestrian can be from a segment to count as 'on_crosswalk'

    def __init__(self, model):
        super().__init__(model)

    @staticmethod
    def _point_to_segment_dist_sq(px, py, x1, y1, x2, y2):
        """Compute squared distance from point (px, py) to segment [(x1,y1),(x2,y2)]."""
        dx, dy = x2 - x1, y2 - y1
        if dx == 0 and dy == 0:
            return (px - x1)**2 + (py - y1)**2
        t = ((px - x1)*dx + (py - y1)*dy) / (dx*dx + dy*dy)
        t = max(0.0, min(1.0, t))
        qx = x1 + t * dx
        qy = y1 + t * dy
        return (px - qx)**2 + (py - qy)**2

    def max_advance(self, agent, desired_move: float) -> float:
        # 1) If agent is a pedestrian, update on_crosswalk already done in PedestrianAgent.step()
        if isinstance(agent, PedestrianAgent) and agent.on_crosswalk:
            # Determine which segment(s) this pedestrian is on
            ped_segments = []
            rad_sq = self.DETECT_RADIUS ** 2
            for (x1, y1, x2, y2) in self.model.osm_map.crosswalk_segments:
                if PedestrianCrossingRule._point_to_segment_dist_sq(agent.x, agent.y, x1, y1, x2, y2) <= rad_sq:
                    ped_segments.append((x1, y1, x2, y2))

            # If no actual segment found (edge case), allow pedestrian to proceed
            if not ped_segments:
                return desired_move

            # For each car, check if any is moving within YIELD_DIST of any ped_segment
            for car in self.model.agents_by_type[CarAgent]:
                if not getattr(car, "alive", False):
                    continue
                for (x1, y1, x2, y2) in ped_segments:
                    dist_sq_car = PedestrianCrossingRule._point_to_segment_dist_sq(car.x, car.y, x1, y1, x2, y2)
                    dist_car = math.sqrt(dist_sq_car)
                    print(f"[PedRule] Ped @({agent.x:.2f},{agent.y:.2f}) on segment ({x1:.1f},{y1:.1f})-({x2:.1f},{y2:.1f}); "
                          f"Car @({car.x:.2f},{car.y:.2f}) dist_to_seg={dist_car:.2f}m, car.speed={car.speed_m_s:.2f}m/s")
                    if dist_car <= PedestrianCrossingRule.YIELD_DIST and car.speed_m_s > 0:
                        print("    → Pedestrian stops because a moving car is near the crossing segment")
                        return 0.0
            # No moving car within YIELD_DIST of the crossing segment(s): pedestrian can proceed
            print("    → Pedestrian can proceed (no moving car near any relevant segment)")
            return desired_move

        # 2) If agent is a car, check each pedestrian that is on_crosswalk
        if isinstance(agent, CarAgent):
            for ped in self.model.agents_by_type[PedestrianAgent]:
                if not ped.on_crosswalk:
                    continue

                # Determine which segment(s) this pedestrian is on
                ped_segments = []
                rad_sq = PedestrianCrossingRule.DETECT_RADIUS ** 2
                for (x1, y1, x2, y2) in self.model.osm_map.crosswalk_segments:
                    if PedestrianCrossingRule._point_to_segment_dist_sq(ped.x, ped.y, x1, y1, x2, y2) <= rad_sq:
                        ped_segments.append((x1, y1, x2, y2))

                # If no actual segment found (edge case), skip this pedestrian
                if not ped_segments:
                    continue

                # If car is within YIELD_DIST of any of those segments, must stop
                for (x1, y1, x2, y2) in ped_segments:
                    dist_sq_car = PedestrianCrossingRule._point_to_segment_dist_sq(agent.x, agent.y, x1, y1, x2, y2)
                    dist_car = math.sqrt(dist_sq_car)
                    print(f"[PedRule] Car @({agent.x:.2f},{agent.y:.2f}) sees Ped @({ped.x:.2f},{ped.y:.2f}) "
                          f"on segment ({x1:.1f},{y1:.1f})-({x2:.1f},{y2:.1f}), dist_to_seg={dist_car:.2f}m")
                    if dist_car <= PedestrianCrossingRule.YIELD_DIST:
                        print("    → Car stops immediately because pedestrian is on crossing segment within range")
                        return 0.0

        # 3) Otherwise, no restriction
        return desired_move
