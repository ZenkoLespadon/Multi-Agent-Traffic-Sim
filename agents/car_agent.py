import random
from agents.agent import Agent
from mapping.osm_map import haversine

class Car(Agent):
    """
    Vehicle walking along directed edges.
    Bans any turn whose heading forms an angle >= 90° with incoming.
    """

    def __init__(self, osm_map, speed_kmh: float = 50):
        self.map       = osm_map
        self.speed_m_s = speed_kmh * 1000 / 3600
        self.pos_m     = 0.0
        self.alive     = True

        # pick a valid starting edge u→v
        valid_us = [u for u, succ in self.map.dir_adj.items() if succ]
        if not valid_us:
            raise ValueError("No directed edges available")
        self.u = random.choice(valid_us)
        self.v = random.choice(list(self.map.dir_adj[self.u]))
        self._update_seg_length()

    def _update_seg_length(self):
        lat_u, lon_u, _ = self.map.nodes[self.u]
        lat_v, lon_v, _ = self.map.nodes[self.v]
        self.seg_length = haversine(lat_u, lon_u, lat_v, lon_v)

    def step(self, dt: float):
        if not self.alive:
            return

        rem = self.pos_m + self.speed_m_s * dt
        # incoming direction vector in lat/lon
        lat_u, lon_u, _ = self.map.nodes[self.u]
        lat_v, lon_v, _ = self.map.nodes[self.v]
        in_dx = lat_v - lat_u
        in_dy = lon_v - lon_u

        while rem >= self.seg_length:
            rem -= self.seg_length

            # at node v, consider all directed successors
            succ = self.map.dir_adj.get(self.v, set()) - {self.u}
            # filter out any that would make an angle >= 90°:
            filt = []
            for w in succ:
                lat_w, lon_w, _ = self.map.nodes[w]
                out_dx = lat_w - lat_v
                out_dy = lon_w - lon_v
                # dot product
                if (in_dx * out_dx + in_dy * out_dy) > 0:
                    filt.append(w)

            if not filt:
                # Aucun itinéraire légal
                self.alive = False
                return

            # pick among allowed
            self.u, self.v = self.v, random.choice(filt)
            # update incoming vec & segment length for next loop
            lat_u, lon_u = lat_v, lon_v
            lat_v, lon_v, _ = self.map.nodes[self.v]
            in_dx = lat_v - lat_u
            in_dy = lon_v - lon_u
            self._update_seg_length()

        self.pos_m = rem

    def get_pos(self) -> tuple[float, float]:
        if self.seg_length <= 0:
            return self.map.nodes[self.u][:2]
        t = self.pos_m / self.seg_length
        lat1, lon1, _ = self.map.nodes[self.u]
        lat2, lon2, _ = self.map.nodes[self.v]
        return ((1-t)*lat1 + t*lat2,
                (1-t)*lon1 + t*lon2)

    def get_heading_vector(self, delta_m: float = None) -> tuple[float, float]:
        lat1, lon1, _ = self.map.nodes[self.u]
        lat2, lon2, _ = self.map.nodes[self.v]
        return (lat2 - lat1, lon2 - lon1)
