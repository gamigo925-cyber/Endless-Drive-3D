"""Selectable cars and motorcycles."""
import math
import random
import sys

from direct.gui.OnscreenText import OnscreenText
from direct.showbase.ShowBase import ShowBase
from panda3d.core import Material
from panda3d.core import (
    AmbientLight,
    AntialiasAttrib,
    DirectionalLight,
    Fog,
    Geom,
    GeomNode,
    GeomTriangles,
    GeomVertexData,
    GeomVertexFormat,
    GeomVertexWriter,
    KeyboardButton,
    PerspectiveLens,
    Point3,
    Spotlight,
    TextNode,
    Vec3,
    loadPrcFileData,
)

loadPrcFileData(
    "",
    "window-title Endless Drive 3D\n"
    "win-size 1280 720\n"
    "framebuffer-multisample 1\n"
    "multisamples 4\n"
    "sync-video 1",
)

CHUNK, STEP = 40, 4

# name, kind, top m/s, acceleration, grip, half width
VEHICLES = [
    ("Street Tuner", "tuner", 72, 10.5, 13, .95),
    ("V8 Muscle", "muscle", 80, 12, 10, 1.0),
    ("Night Supercar", "super", 95, 14, 15, 1.02),
    ("Urban SUV", "suv", 62, 8.5, 9, 1.02),
    ("Sport Bike", "sport", 90, 16, 14, .4),
    ("Chopper", "chopper", 65, 10, 9, .45),
]
PAINTS = [(.8, .02, .05), (.03, .25, .9), (1, .45, 0), (.45, .05, .75), (.05, .6, .2),
          (.85, .86, .9), (.03, .03, .04)]
GLOWS = [(0, .9, 1), (1, 0, .8), (.2, 1, .1), (1, .15, 0), (.3, .2, 1)]

SHAPES = {  # body profile (y, z), cabin profile (y, z)
    "tuner": ([(-2.2, .35), (2.1, .3), (2.3, .6), (1.7, .84), (.8, .98), (-1.7, 1.04), (-2.25, .95)],
              [(-1.5, 1), (.85, .96), (0, 1.46), (-.9, 1.47)]),
    "muscle": ([(-2.4, .4), (2.4, .4), (2.45, .95), (.8, 1.08), (-1.6, 1.1), (-2.45, 1.0)],
               [(-1.7, 1.06), (.4, 1.06), (-.15, 1.52), (-1.15, 1.52)]),
    "super": ([(-2.2, .3), (2.25, .22), (2.4, .42), (.9, .82), (-1.6, 1.0), (-2.3, .9)],
              [(-1.6, .95), (1.1, .76), (0, 1.22), (-.6, 1.23)]),
    "suv": ([(-2.3, .5), (2.2, .5), (2.3, 1.0), (1.0, 1.25), (-2.35, 1.3)],
            [(-2.3, 1.27), (1.0, 1.23), (.35, 1.95), (-2.2, 1.98)]),
}


def build(Mesh, make_wheel, parent, index, paint, glow=None):
    name, kind, *_, hw = VEHICLES[index]
    car = parent.attach_new_node(name)
    m, wheels = Mesh(), []
    paint = (*paint, .75)
    dark, chrome = (.05, .05, .06, .75), (.6, .62, .66, .75)
    head, tail = (1, .97, .85, 1), (1, .03, .03, 1)

    def wheel(x, y, radius, width, front):
        pivot = car.attach_new_node("pivot")
        pivot.set_pos(x, y, radius)
        w = make_wheel(pivot)
        w.set_scale(width, radius / .36, radius / .36)
        wheels.append((pivot, w, front))

    if kind in SHAPES:
        body, cabin = SHAPES[kind]
        m.loft([(y, z, hw * (.9 if abs(y) > 2 else 1)) for y, z in body], paint)
        top = max(z for _, z in cabin)
        m.loft([(y, z, hw * (.72 if z > top - .1 else .93)) for y, z in cabin], (.05, .08, .13, .75))
        roof = [y for y, z in cabin if z > top - .1]
        m.box(0, sum(roof) / 2, top + .02, hw * 1.45, max(roof) - min(roof), .06, paint)
        front, back = max(y for y, _ in body), min(y for y, _ in body)
        for s in (-1, 1):
            m.box(s * hw * .6, front - .08, .62, .42, .12, .13, head)
            m.box(s * hw * .58, back - .01, .86, .5, .08, .14, tail)
            m.box(s * hw * 1.08, .65, 1.12, .2, .14, .13, paint)     # mirrors
            m.box(s * hw * .98, 0, .34, .1, 2.2, .18, dark)          # side skirts
            m.box(s * .4, back, .4, .2, .2, .2, chrome)              # exhausts
            wheel(s * hw * .97, 1.45, .38, 1.1, True)
            wheel(s * hw * .97, -1.45, .38, 1.2, False)
        if kind in ("tuner", "super"):                               # rear wing
            m.box(0, back + .25, 1.33, hw * 1.9, .42, .06, paint)
            for s in (-1, 1):
                m.box(s * .6, back + .25, 1.15, .07, .2, .34, dark)
        if kind == "muscle":                                         # hood scoop
            m.box(0, 1.45, 1.1, .6, 1.0, .18, dark)
        tail_y = back
    else:
        low = kind == "chopper"
        fy = 1.15 if low else .8
        wheel(0, fy, .38, .55, True)
        wheel(0, -.8, .4, 1.0 if low else .75, False)
        m.box(0, 0, .5, .34, .8, .36, chrome)                        # engine
        m.loft([(y, z, .2) for y, z in [(-.3, .7), (.55, .72), (.4, 1.05), (-.1, 1.0)]], paint)
        m.box(0, -.55, .78 if low else .92, .26, .7, .14, dark)      # seat
        m.loft([(y, z, .17) for y, z in
                [(.45, .65), (fy + .15, .75), (fy - .1, 1.2), (.4, 1.05)]], dark if low else paint)
        m.box(0, fy - .2, 1.3 if low else 1.12, .8, .06, .06, chrome)  # handlebar
        m.box(0, fy, 1.0, .2, .1, .16, head)
        m.box(0, -1.15, .9, .16, .08, .1, tail)
        m.box(.24, -.7, .45, .14, 1.0, .14, chrome)                  # exhaust
        lean = 0 if low else .3
        suit = (.08, .08, .1)
        m.loft([(y, z, .22) for y, z in [(-.6, .95), (-.25, .95), (-.1 + lean, 1.6),
                                         (-.45 + lean, 1.65)]], suit)
        m.box(0, -.2 + lean, 1.84, .34, .38, .34, paint)             # helmet
        m.box(0, -.0 + lean, 1.85, .3, .04, .13, dark)
        for s in (-1, 1):
            m.box(s * .28, .05 + lean / 2, 1.35, .11, .6, .11, suit)  # arms
            m.box(s * .22, -.2, .92, .15, .6, .17, suit)             # thighs
            m.box(s * .24, .05, .62, .13, .15, .55, suit)            # shins
        tail_y = -1.2
    flame = None
    if glow:                                                         # underglow + nitrous
        neon = (*glow, 1)
        for s in (-1, 1):
            m.box(s * hw * .8, 0, .2, .05, 2.6 if hw > .6 else 1.0, .05, neon)
        f = Mesh()
        for x in ((-.4, .4) if hw > .6 else (.24,)):
            for dy, size, c in ((-.3, .11, (.5, .8, 1, 1)), (-.6, .07, (.1, .3, 1, 1))):
                f.box(x, tail_y + dy, .42, size, .34, size, c)
        flame = f.node(car)
        flame.hide()
    m.node(car)
    material = Material()
    material.set_specular((.8, .8, .85, 1))
    material.set_shininess(70)
    car.set_material(material)
    return car, wheels, flame


def road_x(y):
    return 28 * math.sin(y / 170) + 14 * math.sin(y / 67 + 1.3)


def road_h(y):
    return math.atan(
        28 / 170 * math.cos(y / 170)
        + 14 / 67 * math.cos(y / 67 + 1.3)
    )


class Mesh:
    def __init__(self):
        self.data = GeomVertexData("mesh", GeomVertexFormat.get_v3n3c4(), Geom.UH_static)
        self.vertices = GeomVertexWriter(self.data, "vertex")
        self.normals = GeomVertexWriter(self.data, "normal")
        self.colors = GeomVertexWriter(self.data, "color")
        self.triangles = GeomTriangles(Geom.UH_static)
        self.count = 0

    def face(self, points, color, outward=(0, 0, 1)):
        points = [Vec3(*point) for point in points]
        normal = Vec3(0, 0, 0)
        for a, b in zip(points, points[1:] + points[:1]):
            normal += a.cross(b - a)
        if normal.dot(Vec3(*outward)) < 0:
            points.reverse()
            normal = -normal
        normal.normalize()
        rgba = (*color[:3], color[3] if len(color) > 3 else 1)
        for point in points:
            self.vertices.add_data3(point)
            self.normals.add_data3(normal)
            self.colors.add_data4(*rgba)
        for i in range(1, len(points) - 1):
            self.triangles.add_vertices(self.count, self.count + i, self.count + i + 1)
        self.count += len(points)

    def box(self, x, y, z, sx, sy, sz, color):
        for axis in range(3):
            for sign in (-1, 1):
                points = []
                for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    point = [a, b]
                    point.insert(axis, sign)
                    points.append(
                        (
                            x + point[0] * sx / 2,
                            y + point[1] * sy / 2,
                            z + point[2] * sz / 2,
                        )
                    )
                outward = [0, 0, 0]
                outward[axis] = sign
                self.face(points, color, outward)

    def cone(self, x, y, z, radius, height, color, sides=8):
        for i in range(sides):
            a, b = (math.tau * k / sides for k in (i, i + 1))
            middle = (a + b) / 2
            self.face(
                [
                    (x + radius * math.cos(a), y + radius * math.sin(a), z),
                    (x + radius * math.cos(b), y + radius * math.sin(b), z),
                    (x, y, z + height),
                ],
                color,
                (math.cos(middle), math.sin(middle), 0.4),
            )

    def loft(self, profile, color):
        center_y = sum(point[0] for point in profile) / len(profile)
        center_z = sum(point[1] for point in profile) / len(profile)
        for (y1, z1, w1), (y2, z2, w2) in zip(
            profile, profile[1:] + profile[:1]
        ):
            self.face(
                [(-w1, y1, z1), (w1, y1, z1), (w2, y2, z2), (-w2, y2, z2)],
                color,
                (0, (y1 + y2) / 2 - center_y, (z1 + z2) / 2 - center_z),
            )
        for side in (-1, 1):
            self.face(
                [(side * width, y, z) for y, z, width in profile],
                color,
                (side, 0, 0),
            )

    def node(self, parent):
        geometry = Geom(self.data)
        geometry.add_primitive(self.triangles)
        geometry_node = GeomNode("mesh")
        geometry_node.add_geom(geometry)
        return parent.attach_new_node(geometry_node)


def make_wheel(parent):
    mesh = Mesh()
    for i in range(16):
        a, b = math.tau * i / 16, math.tau * (i + 1) / 16
        p = (0.36 * math.cos(a), 0.36 * math.sin(a))
        q = (0.36 * math.cos(b), 0.36 * math.sin(b))
        mesh.face(
            [(-0.15, *p), (0.15, *p), (0.15, *q), (-0.15, *q)],
            (0.03, 0.03, 0.03),
            (0, p[0] + q[0], p[1] + q[1]),
        )
        for side in (-1, 1):
            mesh.face(
                [(side * 0.15, 0, 0), (side * 0.15, *p), (side * 0.15, *q)],
                (0.05, 0.05, 0.05),
                (side, 0, 0),
            )
            rim = (0.75, 0.76, 0.8) if i % 3 else (0.2, 0.2, 0.22)
            mesh.face(
                [
                    (side * 0.16, 0, 0),
                    (side * 0.16, p[0] * 0.65, p[1] * 0.65),
                    (side * 0.16, q[0] * 0.65, q[1] * 0.65),
                ],
                rim,
                (side, 0, 0),
            )
    return mesh.node(parent)


class Game(ShowBase):
    def __init__(self):
        super().__init__()
        self.disable_mouse()
        self.camLens.set_near_far(0.3, 900)
        self.render.set_antialias(AntialiasAttrib.M_multisample)

        self.sun = DirectionalLight("sun")
        self.sun.set_shadow_caster(True, 2048, 2048)
        self.sun.get_lens().set_film_size(90, 90)
        self.sun.get_lens().set_near_far(1, 250)
        self.sun_np = self.render.attach_new_node(self.sun)
        self.ambient = AmbientLight("ambient")
        self.render.set_light(self.sun_np)
        self.render.set_light(self.render.attach_new_node(self.ambient))
        self.fog = Fog("fog")
        self.fog.set_exp_density(0.0042)
        self.render.set_fog(self.fog)
        self.render.set_shader_auto()

        self.headlight = Spotlight("headlight")
        lens = PerspectiveLens()
        lens.set_fov(55)
        self.headlight.set_lens(lens)
        self.headlight.set_exponent(12)
        self.headlight.set_attenuation((1, 0, 0.0006))

        self.hud = OnscreenText(
            parent=self.a2dTopLeft,
            pos=(0.05, -0.09),
            scale=0.05,
            align=TextNode.A_left,
            fg=(1, 1, 1, 1),
            shadow=(0, 0, 0, 0.8),
            mayChange=True,
        )
        self.speedo = OnscreenText(
            parent=self.a2dBottomRight,
            pos=(-0.08, 0.1),
            scale=0.1,
            align=TextNode.A_right,
            fg=(1, 1, 1, 1),
            shadow=(0, 0, 0, 0.8),
            mayChange=True,
        )
        self.message = OnscreenText(
            parent=self.aspect2d,
            pos=(0, 0.15),
            scale=0.09,
            align=TextNode.A_center,
            fg=(1, 1, 1, 1),
            shadow=(0, 0, 0, 0.8),
            mayChange=True,
        )

        self.vehicle_index = 0
        self.paint_index = 0
        self.glow_index = -1
        self.car = None
        self.wheels = []
        self.flame = None
        self.best = 0
        self.night = False
        self.view = 0
        self.chunks = {}
        self.traffic = []

        self.accept("escape", sys.exit)
        self.accept("r", self.reset)
        self.accept("c", lambda: setattr(self, "view", (self.view + 1) % 3))
        self.accept("n", self.toggle_night)
        self.accept("p", self.change_paint)
        self.accept("g", self.change_glow)
        for index in range(len(VEHICLES)):
            self.accept(str(index + 1), self.select_vehicle, [index])

        self.set_time()
        self.reset()
        self.task_mgr.add(self.update, "update")

    def set_time(self):
        sky = (0.015, 0.02, 0.05) if self.night else (0.56, 0.72, 0.88)
        self.set_background_color(*sky)
        self.fog.set_color(*sky)
        self.sun.set_color(
            (0.12, 0.15, 0.28, 1) if self.night else (1.05, 0.96, 0.82, 1)
        )
        self.ambient.set_color(
            (0.12, 0.13, 0.2, 1) if self.night else (0.42, 0.47, 0.56, 1)
        )
        self.headlight.set_color((2.2, 2.0, 1.6, 1))
        if self.night:
            self.render.set_light(self.headlight_np)
        elif hasattr(self, "headlight_np"):
            self.render.clear_light(self.headlight_np)

    def toggle_night(self):
        self.night = not self.night
        self.set_time()

    def build_player(self):
        if self.car is not None:
            self.car.remove_node()
        glow = GLOWS[self.glow_index] if self.glow_index >= 0 else None
        self.car, self.wheels, self.flame = build(
            Mesh,
            make_wheel,
            self.render,
            self.vehicle_index,
            PAINTS[self.paint_index],
            glow,
        )
        self.headlight_np = self.car.attach_new_node(self.headlight)
        self.headlight_np.set_pos(0, 2.4, 1)
        self.headlight_np.set_p(-4)
        if self.night:
            self.render.set_light(self.headlight_np)

    def select_vehicle(self, index):
        self.vehicle_index = index
        self.paint_index = index % len(PAINTS)
        self.build_player()
        if hasattr(self, "v"):
            self.v = 0
        self.message.setText(f"Selected: {VEHICLES[index][0]}")

    def change_paint(self):
        self.paint_index = (self.paint_index + 1) % len(PAINTS)
        self.build_player()

    def change_glow(self):
        self.glow_index = (self.glow_index + 1) % (len(GLOWS) + 1)
        if self.glow_index == len(GLOWS):
            self.glow_index = -1
        self.build_player()

    def build_chunk(self, index):
        rng = random.Random(index)
        mesh = Mesh()

        def strip(a, b, z, color, y1, y2):
            mesh.face(
                [
                    (road_x(y1) + a, y1, z),
                    (road_x(y1) + b, y1, z),
                    (road_x(y2) + b, y2, z),
                    (road_x(y2) + a, y2, z),
                ],
                color,
            )

        for k in range(CHUNK // STEP):
            y1 = index * CHUNK + k * STEP
            y2 = y1 + STEP
            variation = rng.uniform(-0.02, 0.02)
            for a, b in ((-220, -9.5), (9.5, 220)):
                strip(a, b, -0.03, (0.2 + variation, 0.4 + variation, 0.12), y1, y2)
            for a, b in ((-9.5, -8), (8, 9.5)):
                strip(a, b, -0.01, (0.42, 0.36, 0.26), y1, y2)
            shade = 0.15 + variation / 3
            strip(-8, 8, 0, (shade, shade, shade + 0.01), y1, y2)
            for x in (-7.3, 7.3):
                strip(x - 0.09, x + 0.09, 0.015, (0.9, 0.9, 0.9), y1, y2)
            for x in (-0.22, 0.22):
                strip(x - 0.07, x + 0.07, 0.015, (0.95, 0.7, 0.05), y1, y2)
            if k % 2 == 0:
                for x in (-3.6, 3.6):
                    strip(x - 0.08, x + 0.08, 0.015, (0.9, 0.9, 0.9), y1, y2)
            for side in (-1, 1):
                x = side * 8.7
                mesh.box(road_x(y1) + x, y1, 0.35, 0.12, 0.12, 0.7, (0.35, 0.36, 0.38))
        for _ in range(20):
            y = index * CHUNK + rng.uniform(0, CHUNK)
            x = road_x(y) + rng.choice((-1, 1)) * rng.uniform(12, 70)
            height = rng.uniform(0.7, 1.5)
            mesh.box(x, y, height, 0.4, 0.4, 2 * height, (0.28, 0.17, 0.08))
            green = (0.05, rng.uniform(0.2, 0.34), 0.09)
            for level in range(3):
                mesh.cone(
                    x,
                    y,
                    height * (1.3 + level),
                    height * (1.9 - 0.4 * level),
                    2 * height,
                    green,
                )
        return mesh.node(self.render)

    def place_traffic(self, traffic_car, near, far):
        lanes = {-5.4: (24, -1), -1.8: (28, -1), 1.8: (22, 1), 5.4: (17, 1)}
        for _ in range(20):
            lane = random.choice(list(lanes))
            y = self.y + random.uniform(near, far)
            if all(
                other is traffic_car
                or other["lane"] != lane
                or abs(other["y"] - y) > 28
                for other in self.traffic
            ):
                break
        else:
            y += 300
        traffic_car.update(lane=lane, y=y, v=lanes[lane][0], passed=False)

    def reset(self):
        self.x, self.y = road_x(0) + 1.8, 0.0
        self.h, self.v, self.steer = road_h(0), 0.0, 0.0
        self.score, self.bonus, self.crashed = 0, 0, False
        if self.car is None:
            self.build_player()
        self.message.setText("")
        for traffic_car in self.traffic:
            traffic_car["node"].remove_node()
        self.traffic = []
        for index in range(12):
            vehicle_index = random.randrange(len(VEHICLES))
            node, _wheels, _flame = build(
                Mesh,
                make_wheel,
                self.render,
                vehicle_index,
                random.choice(PAINTS),
            )
            traffic_car = {"node": node}
            self.place_traffic(traffic_car, 45 + index * 18, 480 + index * 24)
            self.traffic.append(traffic_car)

    def down(self, *keys):
        if not self.mouseWatcherNode:
            return False
        return any(self.mouseWatcherNode.is_button_down(key) for key in keys)

    def update_drive(self, dt):
        _, _, max_speed, acceleration, grip, _ = VEHICLES[self.vehicle_index]
        key = KeyboardButton.ascii_key
        gas = self.down(key("w"), KeyboardButton.up())
        brake = self.down(key("s"), KeyboardButton.down(), KeyboardButton.space())
        turn = self.down(key("d"), KeyboardButton.right()) - self.down(
            key("a"), KeyboardButton.left()
        )
        accel = acceleration * max(0, 1 - self.v / max_speed) if gas else 0
        accel -= 0.00065 * self.v**2 + (0.25 if self.v > 0 else 0)
        if brake:
            accel -= 16
        self.v = max(0, self.v + accel * dt)
        target = turn * 0.5 / (1 + self.v / 15)
        self.steer += (target - self.steer) * min(1, 7 * dt)
        yaw = self.v * math.tan(self.steer) / 2.9
        yaw_limit = grip / max(self.v, 1)
        self.h += max(-yaw_limit, min(yaw_limit, yaw)) * dt
        road_heading = road_h(self.y)
        self.h = max(road_heading - 1.1, min(road_heading + 1.1, self.h))
        self.x += math.sin(self.h) * self.v * dt
        self.y += math.cos(self.h) * self.v * dt
        offset = self.x - road_x(self.y)
        if abs(offset) > 7.6:
            self.x = road_x(self.y) + math.copysign(7.6, offset)
            self.h += (road_h(self.y) - self.h) * min(1, 8 * dt)
            self.v *= 1 - 0.7 * dt
        if self.flame is not None:
            if self.down(KeyboardButton.shift()) and self.v < max_speed:
                self.v = min(max_speed, self.v + 24 * dt)
                self.flame.show()
            else:
                self.flame.hide()

    def update_traffic(self, dt):
        lanes = {-5.4: (24, -1), -1.8: (28, -1), 1.8: (22, 1), 5.4: (17, 1)}
        for traffic_car in self.traffic:
            cruise, way = lanes[traffic_car["lane"]]
            traffic_car["v"] += (cruise - traffic_car["v"]) * min(1, 4 * dt)
            traffic_car["y"] += way * traffic_car["v"] * dt
            x = road_x(traffic_car["y"]) + traffic_car["lane"]
            traffic_car["node"].set_pos(x, traffic_car["y"], 0)
            traffic_car["node"].set_h(
                -math.degrees(road_h(traffic_car["y"])) + (0 if way == 1 else 180)
            )
            delta_y, delta_x = traffic_car["y"] - self.y, x - self.x
            if abs(delta_y) < 4.3 and abs(delta_x) < 1.9:
                self.crashed = True
                self.best = max(self.best, self.score)
                self.message.setText(f"CRASH!\nScore {self.score}\nPress R to restart")
            elif delta_y < 0 and not traffic_car["passed"]:
                traffic_car["passed"] = True
                if abs(delta_x) < 3.8 and self.v > 25:
                    self.bonus += 100
            if delta_y < -60 or delta_y > 520:
                self.place_traffic(traffic_car, 220, 500)

    def update(self, task):
        dt = min(self.clock.get_dt(), 1 / 30)
        if not self.crashed:
            self.update_drive(dt)
            self.update_traffic(dt)
            self.score = int(self.y) + self.bonus

        current_chunk = int(self.y // CHUNK)
        wanted = range(current_chunk - 2, current_chunk + 13)
        for index in wanted:
            if index not in self.chunks:
                self.chunks[index] = self.build_chunk(index)
                self.chunks[index].flatten_strong()
        for index in list(self.chunks):
            if index not in wanted:
                self.chunks.pop(index).remove_node()

        self.car.set_pos(self.x, self.y, 0)
        self.car.set_h(-math.degrees(self.h))
        self.car.set_r(self.steer * self.v * 0.35)
        for pivot, wheel, is_front in self.wheels:
            if is_front:
                pivot.set_h(-math.degrees(self.steer) * 1.6)
            if not self.crashed:
                wheel.set_p(wheel.get_p() - math.degrees(self.v * dt / 0.36))

        forward = Vec3(math.sin(self.h), math.cos(self.h), 0)
        position = Point3(self.x, self.y, 0)
        distance, height = [(9.5, 3.6), (0, 1.75), (17, 7)][self.view]
        camera_offset = -forward * distance + Vec3(0, 0, height)
        self.camera.set_pos(position + camera_offset)
        if self.view == 1:
            self.camera.set_pos(position + forward * 0.55 + Vec3(0, 0, height))
        self.camera.look_at(position + forward * 14 + Vec3(0, 0, 1))
        self.camLens.set_fov(72 + self.v * 0.28)

        self.sun_np.set_pos(self.x - 45, self.y - 20, 75)
        self.sun_np.look_at(self.x, self.y + 20, 0)
        kmh = int(self.v * 3.6)
        self.speedo.setText(f"{kmh} km/h")
        self.hud.setText(
            f"{VEHICLES[self.vehicle_index][0]}   (1-6 select)\n"
            f"Distance {self.y / 1000:.2f} km\nScore {self.score}  Best {self.best}\n"
            "W/Up accelerate  S/Down brake  A/D steer\n"
            "P paint  G glow  C camera  N day/night  R restart"
        )
        return task.cont


Game().run()