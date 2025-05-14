import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
import io
from mapping.map_loader import MapLoader

class MapRenderer:
    """
    Build a static map background from MapLoader, compute scale,
    and provide coordinate conversions.
    """
    def __init__(self, data: MapLoader, figsize=(12,10), dpi=100):
        self.data = data
        self.figsize = figsize
        self.dpi = dpi

        self._build_background()
        self._compute_scale()

    def _build_background(self):
        fig, ax = plt.subplots(figsize=self.figsize, dpi=self.dpi)
        ax.set_position([0, 0, 1, 1])

        # routes
        route_segs = []
        for path in self.data.routes:
            seg = [(self.data.nodes[n][1], self.data.nodes[n][0])
                   for n in path if n in self.data.nodes]
            if len(seg) >= 2: route_segs.append(seg)
        ax.add_collection(LineCollection(route_segs, colors='black', linewidths=1.5))

        # sidewalks
        sw_segs = []
        for nds in self.data.sidewalks:
            seg = [(self.data.nodes[n][1], self.data.nodes[n][0])
                   for n in nds if n in self.data.nodes]
            if len(seg) >= 2: sw_segs.append(seg)
        ax.add_collection(LineCollection(sw_segs,
                                         colors='purple',
                                         linewidths=1.5,
                                         linestyles='dashed'))

        # crossings & signalized
        for coords, color in ((self.data.crosswalks, 'deepskyblue'),
                              (self.data.signalized_crosswalks, 'limegreen')):
            segs = [
                [(lon, lat) for lat, lon in seg]
                for seg in coords if isinstance(seg, list) and len(seg) >= 2
            ]
            ax.add_collection(LineCollection(segs, colors=color, linewidths=2))
            pts = [(lon, lat) for item in coords if isinstance(item, tuple) for lat, lon in [item]]
            if pts:
                xs, ys = zip(*pts)
                ax.scatter(xs, ys, s=30, color=color, zorder=5)

        # traffic signals
        ts = [(lon, lat) for lat, lon in self.data.traffic_signals]
        if ts:
            xs, ys = zip(*ts)
            ax.scatter(xs, ys, s=80, color='red', marker='o', zorder=10)

        # give-way signs as red upward triangles
        yield_pts = [(lon, lat) for lat, lon in self.data.yield_signs]
        if yield_pts:
            xs, ys = zip(*yield_pts)
            ax.scatter(xs, ys, s=100, color='red', marker='^', zorder=15)

        ax.axis('off')
        fig.canvas.draw()

        self._width, self._height = fig.canvas.get_width_height()
        self._xlim, self._ylim = ax.get_xlim(), ax.get_ylim()

        buf = io.BytesIO()
        fig.savefig(buf, format='png', dpi=self.dpi)
        plt.close(fig)
        buf.seek(0)
        self._background_png = buf.getvalue()

    def _compute_scale(self):
        lon_min, lon_max = self._xlim
        lat_min, lat_max = self._ylim
        w_m = self.data.haversine(lat_min, lon_min, lat_min, lon_max)
        h_m = self.data.haversine(lat_min, lon_min, lat_max, lon_min)
        self.m_per_px_x = w_m / self._width
        self.m_per_px_y = h_m / self._height
        self.m_per_px   = (self.m_per_px_x + self.m_per_px_y) / 2

    def get_background(self) -> bytes:
        return self._background_png

    def geo_to_pixel(self, lat: float, lon: float) -> tuple[int,int]:
        x0, x1 = self._xlim
        y0, y1 = self._ylim
        px = (lon - x0) / (x1 - x0) * self._width
        py = self._height - (lat - y0) / (y1 - y0) * self._height
        return int(px), int(py)