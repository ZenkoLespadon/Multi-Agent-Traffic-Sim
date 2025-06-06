# model/pedestrian_crossing_rule.py

import math
from model.traffic_rule import TrafficRule
from agents.car_agent import CarAgent
from agents.pedestrian_agent import PedestrianAgent
from model.safety_distance_rule import calculate_bearing, ANGLE_THRESHOLD


class PedestrianCrossingRule(TrafficRule):
    """
    Cars must yield to pedestrians on crosswalks only when the pedestrian‐signal is GREEN.
    When pedestrian‐signal is RED, cars ignore pedestrians on crosswalks.
    """

    YIELD_DIST = 30.0       # meters: how far a car looks ahead toward a crossing segment
    DETECT_RADIUS = 2.0     # meters: how far a pedestrian can be from a segment to count as 'on_crosswalk'

    def __init__(self, model):
        super().__init__(model)

    @staticmethod
    def _point_to_segment_dist_sq(px, py, x1, y1, x2, y2):
        """Compute squared distance from point (px, py) to segment [(x1,y1),(x2,y2)]."""
        dx, dy = x2 - x1, y2 - y1
        if dx == 0 and dy == 0:
            return (px - x1) ** 2 + (py - y1) ** 2
        t = ((px - x1) * dx + (py - y1) * dy) / (dx * dx + dy * dy)
        t = max(0.0, min(1.0, t))
        qx = x1 + t * dx
        qy = y1 + t * dy
        return (px - qx) ** 2 + (py - qy) ** 2

    def max_advance(self, agent, desired_move: float) -> float:
        # 1) Pedestrian branch: unchanged (we only change car behavior)
        any_signal = next(iter(self.model.signals.values()))
        ped_signal_state = any_signal["pedestrian_state"]

        if isinstance(agent, PedestrianAgent) and agent.on_crosswalk:
            if ped_signal_state == "red":
                return 0.0

        # 2) Car branch: yield only if pedestrian signal is GREEN
        if isinstance(agent, CarAgent):
            if ped_signal_state == "red":
                return desired_move

            # Otherwise (pedestrian signal == "green"), apply yielding logic as before
            # Compute car's current bearing along its edge
            u, v = agent.current_edge
            lat_u, lon_u = self.model.osm_map.nodes[u][:2]
            lat_v, lon_v = self.model.osm_map.nodes[v][:2]
            car_edge_bear = calculate_bearing(lat_u, lon_u, lat_v, lon_v)

            for ped in self.model.agents_by_type[PedestrianAgent]:
                if not ped.on_crosswalk:
                    continue

                # Gather all crosswalk segments where ped is within DETECT_RADIUS
                ped_segments = []
                rad_sq = PedestrianCrossingRule.DETECT_RADIUS ** 2

                for (x1, y1, x2, y2) in self.model.osm_map.crosswalk_segments:
                    dist_sq = PedestrianCrossingRule._point_to_segment_dist_sq(
                        ped.x, ped.y, x1, y1, x2, y2
                    )
                    if dist_sq <= rad_sq:
                        ped_segments.append((x1, y1, x2, y2))

                if not ped_segments:
                    continue

                # For each valid segment, check if it's roughly ahead of the car and within YIELD_DIST
                for (x1, y1, x2, y2) in ped_segments:
                    mid_x = 0.5 * (x1 + x2)
                    mid_y = 0.5 * (y1 + y2)
                    dx = mid_x - agent.x
                    dy = mid_y - agent.y

                    bear_to_seg = (math.degrees(math.atan2(dy, dx)) + 360.0) % 360.0
                    diff = abs(car_edge_bear - bear_to_seg)
                    diff = min(diff, 360.0 - diff)

                    if diff <= ANGLE_THRESHOLD:
                        dist_car = math.hypot(dx, dy)
                        if dist_car <= PedestrianCrossingRule.YIELD_DIST:
                            # Pedestrian is on a green crosswalk ahead within YIELD_DIST → stop
                            return 0.0

        # 3) No restriction → allow full desired movement
        return desired_move
