# model/red_light_rule.py

import math
from agents.car_agent import CarAgent
from model.traffic_rule import TrafficRule
from model.safety_distance_rule import calculate_bearing

# Angle margin (degrees) within which a red light is considered “ahead”
ANGLE_MARGIN = 5.0


class RedLightRule(TrafficRule):
    """
    If there is a red-light node roughly ahead of the car (within ANGLE_MARGIN),
    compute the straight-line distance to that node (ignoring the current edge)
    and force the allowed_move so that the car stops extra_safety_distance meters before the node.
    """

    def max_advance(self, agent: CarAgent, desired_move: float) -> float:
        # Only cars are subject to red-light stopping. Pedestrians and others are unaffected.
        if not isinstance(agent, CarAgent):
            return desired_move

        # 1) Compute bearing of the car's current edge
        u, v = agent.current_edge
        coord_u = self.model.osm_map.nodes[u]
        coord_v = self.model.osm_map.nodes[v]
        lat_u, lon_u = coord_u[0], coord_u[1]
        lat_v, lon_v = coord_v[0], coord_v[1]
        edge_bear = calculate_bearing(lat_u, lon_u, lat_v, lon_v)

        # 2) Initialize allowed_move to desired_move
        allowed_move = desired_move

        # 3) For each red-light signal in the model:
        for node_id, sig in self.model.signals.items():
            if sig["state"] != "red":
                continue

            # Get signal's geographic coordinates
            coord_s = self.model.osm_map.nodes[node_id]
            lat_s, lon_s = coord_s[0], coord_s[1]

            # 3a) Compute bearing from car to signal
            bear_to_sig = calculate_bearing(agent.lat, agent.lon, lat_s, lon_s)

            # 3b) Compute smallest angular difference
            diff = abs(edge_bear - bear_to_sig)
            diff = min(diff, 360.0 - diff)

            # 3c) If the signal is roughly ahead (within ANGLE_MARGIN):
            if diff <= ANGLE_MARGIN:
                # Project car and signal to pixel coordinates
                px_agent, py_agent = self.model.renderer.geo_to_pixel(agent.lat, agent.lon)
                px_sig, py_sig = self.model.renderer.geo_to_pixel(lat_s, lon_s)

                # Euclidean distance in pixels, then convert to meters
                dx_px = px_agent - px_sig
                dy_px = py_agent - py_sig
                gap_m = math.hypot(dx_px, dy_px) * self.model.m_per_px

                # Compute stop distance: stop extra_safety_distance before the signal
                stop_distance = gap_m - agent.extra_safety_distance
                if stop_distance <= 0:
                    allowed_move = 0.0
                else:
                    allowed_move = min(allowed_move, stop_distance)

        # 4) Return the tightest restriction (or desired_move if none applied)
        return allowed_move
