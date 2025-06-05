# model/pedestrian_crossing_rule.py

import math
from model.traffic_rule import TrafficRule
from agents.car_agent import CarAgent
from agents.pedestrian_agent import PedestrianAgent
from model.safety_distance_rule import calculate_bearing, ANGLE_THRESHOLD


class PedestrianCrossingRule(TrafficRule):
    """
    Cars must yield to pedestrians on crosswalks:
      - A pedestrian is 'on_crosswalk' only if within DETECT_RADIUS of a crosswalk segment.
      - Cars only react to crosswalk segments that lie roughly ahead of them (within ANGLE_THRESHOLD).
      - If a car is within YIELD_DIST meters of the relevant crossing segment, it stops immediately.
      - Pedestrians wait on the crosswalk until no moving car is within YIELD_DIST of the crossing segment.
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
        # 1) Pedestrian branch: unchanged
        if isinstance(agent, PedestrianAgent) and agent.on_crosswalk:
            # Determine which segment(s) this pedestrian is on
            ped_segments = []
            rad_sq = self.DETECT_RADIUS ** 2
            for (x1, y1, x2, y2) in self.model.osm_map.crosswalk_segments:
                if PedestrianCrossingRule._point_to_segment_dist_sq(agent.x, agent.y, x1, y1, x2, y2) <= rad_sq:
                    ped_segments.append((x1, y1, x2, y2))

            if not ped_segments:
                return desired_move

            # A moving car within YIELD_DIST of any of those segments forces pedestrian to wait
            for car in self.model.agents_by_type[CarAgent]:
                if not getattr(car, "alive", False):
                    continue
                # Compute car bearing along its current edge
                u, v = car.current_edge
                lat_u, lon_u = self.model.osm_map.nodes[u][:2]
                lat_v, lon_v = self.model.osm_map.nodes[v][:2]
                car_edge_bear = calculate_bearing(lat_u, lon_u, lat_v, lon_v)

                for (x1, y1, x2, y2) in ped_segments:
                    # Midpoint of that crossing segment in projected coords
                    mid_x = 0.5 * (x1 + x2)
                    mid_y = 0.5 * (y1 + y2)
                    # Bearing from car to the midpoint of segment (in projected plane)
                    dx = mid_x - car.x
                    dy = mid_y - car.y
                    bear_to_seg = (math.degrees(math.atan2(dy, dx)) + 360.0) % 360.0
                    diff = abs(car_edge_bear - bear_to_seg)
                    diff = min(diff, 360.0 - diff)

                    # Only consider segment if it's roughly ahead
                    if diff <= ANGLE_THRESHOLD:
                        dist_car = math.hypot(dx, dy)
                        print(f"[PedRule] Ped @({agent.x:.2f},{agent.y:.2f}) on segment midpoint ({mid_x:.1f},{mid_y:.1f}); "
                              f"Car @({car.x:.2f},{car.y:.2f}) dist_to_seg={dist_car:.2f}m, car.speed={car.speed_m_s:.2f}m/s")
                        if dist_car <= PedestrianCrossingRule.YIELD_DIST and car.speed_m_s > 0:
                            print("    → Pedestrian stops because a moving car is near the relevant crossing segment")
                            return 0.0

            # No moving car within YIELD_DIST ahead of any relevant segment
            print("    → Pedestrian can proceed (no moving car near crossing segments ahead)")
            return desired_move

        # 2) Car branch: only react to pedestrians on crossing segments ahead
        if isinstance(agent, CarAgent):
            # Compute car's direction bearing along its current edge
            u, v = agent.current_edge
            lat_u, lon_u = self.model.osm_map.nodes[u][:2]
            lat_v, lon_v = self.model.osm_map.nodes[v][:2]
            car_edge_bear = calculate_bearing(lat_u, lon_u, lat_v, lon_v)

            for ped in self.model.agents_by_type[PedestrianAgent]:
                if not ped.on_crosswalk:
                    continue

                # Find the segment(s) the pedestrian is on
                ped_segments = []
                rad_sq = PedestrianCrossingRule.DETECT_RADIUS ** 2
                for (x1, y1, x2, y2) in self.model.osm_map.crosswalk_segments:
                    if PedestrianCrossingRule._point_to_segment_dist_sq(ped.x, ped.y, x1, y1, x2, y2) <= rad_sq:
                        ped_segments.append((x1, y1, x2, y2))

                if not ped_segments:
                    continue

                # For each relevant segment, check if it's ahead
                for (x1, y1, x2, y2) in ped_segments:
                    mid_x = 0.5 * (x1 + x2)
                    mid_y = 0.5 * (y1 + y2)
                    dx = mid_x - agent.x
                    dy = mid_y - agent.y
                    bear_to_seg = (math.degrees(math.atan2(dy, dx)) + 360.0) % 360.0
                    diff = abs(car_edge_bear - bear_to_seg)
                    diff = min(diff, 360.0 - diff)

                    # Only stop if the segment is roughly ahead within ANGLE_THRESHOLD
                    if diff <= ANGLE_THRESHOLD:
                        dist_car = math.hypot(dx, dy)
                        print(f"[PedRule] Car @({agent.x:.2f},{agent.y:.2f}) sees Ped @({ped.x:.2f},{ped.y:.2f}) "
                              f"on segment midpoint ({mid_x:.1f},{mid_y:.1f}), dist_to_seg={dist_car:.2f}m")
                        if dist_car <= PedestrianCrossingRule.YIELD_DIST:
                            print("    → Car stops immediately because pedestrian is on crossing segment ahead")
                            return 0.0

        # 3) Otherwise, no restriction
        return desired_move
