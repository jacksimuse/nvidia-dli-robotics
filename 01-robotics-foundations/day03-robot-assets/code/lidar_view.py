# Lidar View — radar-style display of what carter's lidar sees  (Window > Script Editor 에서 Run)
#   - robot at the centre, heading UP (robot-centred view, like the lidar itself)
#   - one dot per beam, colour = distance (red: close, yellow: mid, green: far)
#   - range rings every 1 m (labelled), nearest obstacle shown as a line + text
#   - range selectable 4 / 6 / 10 / 15 m
# Works while the simulation is playing. Re-running replaces the old window.
import builtins, math
import numpy as np
import omni.kit.app, omni.timeline, omni.ui as ui
from isaacsim.sensors.physx import _range_sensor

LV_LIDAR = "/World/carter/chassis_link/Lidar"
LV_SIZE = 420                 # image size (px)
LV_RANGES = [4.0, 6.0, 10.0, 15.0]
LV_UPDATE_EVERY = 3           # redraw every N app frames (~20 Hz at 60 fps)


class LidarView:
    def __init__(self):
        self.li = _range_sensor.acquire_lidar_sensor_interface()
        self.tl = omni.timeline.get_timeline_interface()
        self.ranges = None            # full 360 scan, filled incrementally (one tick = part of a turn)
        self.res = None
        self.frame = 0
        self.max_range = 6.0
        self._bg_cache = {}
        self._build_ui()
        self._sub = omni.kit.app.get_app().get_update_event_stream().create_subscription_to_pop(self._on_update)

    # ---------- UI ----------
    def _build_ui(self):
        self.win = ui.Window("Lidar View", width=LV_SIZE + 20, height=LV_SIZE + 95)
        self.provider = ui.ByteImageProvider()
        with self.win.frame:
            with ui.VStack(spacing=4):
                with ui.HStack(height=22, spacing=6):
                    ui.Label("Range", width=45)
                    self.combo = ui.ComboBox(1, *[f"{r:g} m" for r in LV_RANGES], width=80)
                    self.combo.model.add_item_changed_fn(self._on_range)
                    self.l_info = ui.Label("")
                ui.ImageWithProvider(self.provider, width=LV_SIZE, height=LV_SIZE)
                self.l_near = ui.Label("", style={"font_size": 18})
        self._draw(np.zeros(0), np.zeros(0))

    def _on_range(self, model, _item):
        self.max_range = LV_RANGES[model.get_item_value_model().as_int]

    # ---------- drawing ----------
    def _background(self):
        key = self.max_range
        if key in self._bg_cache:
            return self._bg_cache[key].copy()
        img = np.zeros((LV_SIZE, LV_SIZE, 4), np.uint8)
        img[..., :3] = (12, 16, 22)
        img[..., 3] = 255
        c = LV_SIZE / 2
        yy, xx = np.mgrid[0:LV_SIZE, 0:LV_SIZE]
        rr = np.hypot(xx - c, yy - c) / (c - 10) * self.max_range     # metres
        ring = np.abs(rr - np.round(rr)) * (c - 10) / self.max_range < 0.6
        img[ring & (rr <= self.max_range + 0.01)] = (40, 70, 55, 255)
        img[(np.abs(xx - c) < 0.6) | (np.abs(yy - c) < 0.6)] = (30, 45, 40, 255)
        img[np.abs(rr - self.max_range) * (c - 10) / self.max_range < 1.0] = (70, 120, 90, 255)
        self._bg_cache[key] = img
        return img.copy()

    def _draw(self, az, rng):
        img = self._background()
        c = LV_SIZE / 2
        s = (c - 10) / self.max_range
        near = None
        if rng.size:
            ok = (rng > 0.41) & (rng < 99.0)
            az, rng = az[ok], rng[ok]
            if rng.size:
                i = int(np.argmin(rng))
                near = (float(rng[i]), float(az[i]))
                vis = rng <= self.max_range
                a, r = az[vis], rng[vis]
                px = (c - r * np.sin(a) * s).astype(int)        # +azimuth (left) -> screen left
                py = (c - r * np.cos(a) * s).astype(int)        # forward -> screen up
                t = np.clip(r / self.max_range, 0, 1)
                col = np.stack([np.where(t < 0.5, 255, (1 - t) * 2 * 255),
                                np.where(t < 0.5, t * 2 * 255, 255),
                                np.full_like(t, 40), np.full_like(t, 255)], 1).astype(np.uint8)
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        x, y = px + dx, py + dy
                        m = (x >= 0) & (x < LV_SIZE) & (y >= 0) & (y < LV_SIZE)
                        img[y[m], x[m]] = col[m]
                if near[0] <= self.max_range:                  # line to the nearest obstacle
                    for k in np.linspace(0, 1, 60):
                        x = int(c - near[0] * k * math.sin(near[1]) * s)
                        y = int(c - near[0] * k * math.cos(near[1]) * s)
                        if 0 <= x < LV_SIZE and 0 <= y < LV_SIZE:
                            img[y, x] = (255, 80, 80, 255)
        # robot: small triangle pointing up
        for row in range(14):
            half = row // 2
            y = int(c - 7 + row)
            img[y, int(c - half):int(c + half + 1)] = (90, 170, 255, 255)
        self.provider.set_data_array(img, [LV_SIZE, LV_SIZE])
        n = int(rng.size)
        self.l_info.text = f"rings: 1 m   points: {n}"
        if near:
            side = "front" if abs(near[1]) < 0.52 else ("left" if near[1] > 0 else "right")
            if abs(near[1]) > 2.6:
                side = "rear"
            self.l_near.text = f"Nearest: {near[0]:.2f} m  ({math.degrees(near[1]):+.0f} deg, {side})"
        else:
            self.l_near.text = "Nearest: -" if self.tl.is_playing() else "Press Play to see lidar data"

    # ---------- data ----------
    def _on_update(self, _e):
        self.frame += 1
        if not self.tl.is_playing():
            if self.frame % 30 == 0:
                self.ranges = None
                self._draw(np.zeros(0), np.zeros(0))
            return
        try:
            depth = self.li.get_linear_depth_data(LV_LIDAR)
            az = self.li.get_azimuth_data(LV_LIDAR)
            if self.ranges is None:
                cols = self.li.get_num_cols(LV_LIDAR)
                self.res = 2 * math.pi / cols
                self.ranges = np.full(cols, np.nan, np.float32)
            if depth is not None and len(az):
                idx = np.round((np.asarray(az) + math.pi) / self.res).astype(int) % len(self.ranges)
                self.ranges[idx] = np.asarray(depth)[:, 0]
        except Exception:
            return
        if self.frame % LV_UPDATE_EVERY == 0 and self.ranges is not None:
            ok = ~np.isnan(self.ranges)
            angles = np.arange(len(self.ranges)) * self.res - math.pi
            self._draw(angles[ok], self.ranges[ok])

    def shutdown(self):
        self._sub = None
        if self.win:
            self.win.destroy()
            self.win = None


if getattr(builtins, "_lidar_view", None):
    builtins._lidar_view.shutdown()
builtins._lidar_view = LidarView()
print("[LidarView] ready - press Play")
