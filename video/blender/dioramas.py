import math
import os
import random
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import diorama_kit as K  # noqa: E402
import scene as S  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out", "dioramas")


def oak_floor(name="floor", light="#c9a77c", dark="#a27f55", scale=18.0):
    m = S.MATS.wood(name, S.hex_lin(light), S.hex_lin(dark), scale, rough=0.42, grain_axis="Y", distortion=2.5)
    return m


def floor(size=(12.0, 12.0), m=None):
    S.box("floor", (size[0], size[1], 0.1), (0, 0, -0.05), m or S.floor_material())


def rug(size, at, color, bump=0.35, z=0.0):
    S.box("rug", (size[0], size[1], 0.006), (at[0], at[1], z + 0.003), S.fabric("rug", color, bump=bump), bevel=0.003)


def plant_at(m, at):
    S.plant(m, at)


def sofa_block(m, at, rot=0.0, color=(0.2, 0.22, 0.2, 1)):
    fab = S.fabric("sofa_fabric", color)
    S.sofa({**m, "fabric": fab, "cushion": fab}, at, rot)


def place(ob, rot=0.0, tilt=(0.0, 0.0)):
    ob.rotation_euler = (math.radians(tilt[0]), math.radians(tilt[1]), math.radians(rot))
    return ob


def cloth(name, at, size, color, rot=0.0, lumps=3, seed=0):
    rng = random.Random(seed)
    m = S.fabric(name, S.hex_lin(color), bump=0.4)
    for n in range(lumps):
        dx, dy = rng.uniform(-0.25, 0.25) * size[0], rng.uniform(-0.25, 0.25) * size[1]
        sc = (size[0] * rng.uniform(0.55, 0.8), size[1] * rng.uniform(0.55, 0.8), size[2] * rng.uniform(0.6, 1.4))
        ob = K.ball(f"{name}_{n}", (sc[0] / 2, sc[1] / 2, sc[2] / 2), (at[0] + dx, at[1] + dy, at[2] + sc[2] * 0.35), m)
        place(ob, rot + rng.uniform(-25, 25), (rng.uniform(-4, 4), rng.uniform(-4, 4)))


def flat(name, at, size, color, rot=0.0, tilt=(0.0, 0.0), rough=0.7, bevel=0.6):
    ob = K.box(name, size, (at[0], at[1], at[2] + size[2] / 2), K.mat(name, color, rough=rough), bevel=bevel)
    return place(ob, rot, tilt)


def book(name, at, color, rot=0.0, size=(150, 220, 22), tilt=(0.0, 0.0)):
    flat(f"{name}_cover", at, size, color, rot, tilt, rough=0.6, bevel=1.0)
    flat(f"{name}_pages", (at[0], at[1], at[2] + 2), (size[0] - 6, size[1] - 4, size[2] - 4), "#ece6d6", rot, tilt, rough=0.9, bevel=0.3)


def paper(name, at, rot=0.0, color="#f6f4ef", size=(210, 297)):
    flat(name, at, (size[0], size[1], 0.4), color, rot, rough=0.85, bevel=0.0)


def mug(name, at, color="#e7e2d8", rot=0.0):
    m = K.mat(name, color, rough=0.3)
    K.cyl(f"{name}_body", 40, 95, (at[0], at[1], at[2] + 47.5), m, segs=32, bevel=2)
    place(K.box(f"{name}_handle", (12, 34, 50), (at[0] + 46 * math.cos(math.radians(rot)), at[1] + 46 * math.sin(math.radians(rot)), at[2] + 50), m, bevel=5), rot)
    K.cyl(f"{name}_tea", 36, 2, (at[0], at[1], at[2] + 85), K.mat(f"{name}_tea", "#5a3417", rough=0.1), segs=32)


def shoe(name, at, color, rot=0.0):
    m = K.mat(name, color, rough=0.6)
    place(K.ball(f"{name}_upper", (130, 48, 42), (at[0], at[1], at[2] + 40), m), rot)
    place(K.box(f"{name}_sole", (265, 98, 22), (at[0], at[1], at[2] + 11), K.mat(f"{name}_sole", "#efede8", rough=0.8), bevel=8), rot)


def cushion(name, at, color, rot=0.0, tilt=(0.0, 0.0), size=(420, 420, 140)):
    place(K.box(name, size, (at[0], at[1], at[2] + size[2] / 2), S.fabric(name, S.hex_lin(color), bump=0.3), bevel=55), rot, tilt)


def backpack(name, at, color, rot=0.0, tilt=(0.0, 0.0)):
    m = S.fabric(name, S.hex_lin(color), bump=0.25)
    place(K.box(f"{name}_body", (300, 160, 400), (at[0], at[1], at[2] + 200), m, bevel=60), rot, tilt)
    place(K.box(f"{name}_pocket", (220, 60, 180), (at[0] - 95 * math.sin(math.radians(rot)), at[1] - 95 * math.cos(math.radians(rot)), at[2] + 130), m, bevel=25), rot, tilt)


def garment(name, at, parts, color, rot=0.0, seed=0):
    rng = random.Random(seed)
    m = S.fabric(name, S.hex_lin(color), bump=0.5)
    a = math.radians(rot)
    for n, (dx, dy, w, ln, r) in enumerate(parts):
        dx, dy = dx * 0.75, dy * 0.75
        x, y = at[0] + dx * math.cos(a) - dy * math.sin(a), at[1] + dx * math.sin(a) + dy * math.cos(a)
        ob = K.box(f"{name}_{n}", (w * 0.75, ln * 0.75, 22), (x, y, at[2] + 11 + n * 2), m, bevel=10)
        place(ob, rot + r + rng.uniform(-6, 6), (rng.uniform(-2, 2), rng.uniform(-2, 2)))


def tshirt(name, at, color, rot=0.0, seed=0):
    garment(name, at, ((0, 0, 380, 460, 0), (-230, 150, 170, 140, 35), (230, 150, 170, 140, -35)), color, rot, seed)


def jeans(name, at, color, rot=0.0, seed=0):
    garment(name, at, ((0, 260, 380, 120, 0), (-95, -80, 170, 640, 2), (95, -80, 170, 620, -5)), color, rot, seed)


def wood_blocks(name, at, n, seed):
    rng = random.Random(seed)
    for q in range(n):
        c = rng.choice(("#d6402f", "#2a64c5", "#f2b705", "#3f9a4a", "#e9d6b0"))
        x, y = at[0] + rng.uniform(-200, 200), at[1] + rng.uniform(-160, 160)
        flat(f"{name}_{q}", (x, y, at[2]), (40, 40, 40), c, rng.uniform(0, 90), rough=0.5, bevel=3)


def crayons(name, at, seed):
    rng = random.Random(seed)
    for q in range(7):
        c = rng.choice(("#d6402f", "#2a64c5", "#f2b705", "#3f9a4a", "#7b3fa0", "#f07a1a"))
        ob = K.cyl(f"{name}_{q}", 4.5, 90, (at[0] + rng.uniform(-120, 120), at[1] + rng.uniform(-90, 90), at[2] + 4.5), K.mat(f"{name}_{q}", c, rough=0.6), segs=12)
        place(ob, rng.uniform(0, 180), (90.0, 0.0))


def drawing(name, at, rot, seed):
    paper(f"{name}_sheet", at, rot)
    rng = random.Random(seed)
    for q in range(4):
        c = rng.choice(("#d6402f", "#2a64c5", "#f2b705", "#3f9a4a"))
        a = math.radians(rot)
        dx, dy = rng.uniform(-70, 70), rng.uniform(-110, 110)
        flat(f"{name}_mark_{q}", (at[0] + dx * math.cos(a) - dy * math.sin(a), at[1] + dx * math.sin(a) + dy * math.cos(a), at[2] + 0.4),
             (rng.uniform(20, 90), rng.uniform(6, 50), 0.2), c, rot + rng.uniform(-30, 30), rough=0.9, bevel=0.0)


def laptop(name, at, rot=0.0):
    m = K.mat(name, "#b9bcc1", rough=0.3, metal=0.8)
    place(K.box(f"{name}_base", (320, 220, 14), (at[0], at[1], at[2] + 7), m, bevel=3), rot)
    a = math.radians(rot)
    lid = K.box(f"{name}_lid", (320, 8, 210), (at[0] - 110 * math.sin(a), at[1] + 110 * math.cos(a), at[2] + 120), m, bevel=3)
    place(lid, rot, (-12.0, 0.0))


def toy_car(name, at, color, rot=0.0):
    m = K.mat(name, color, rough=0.3, coat=0.4)
    place(K.box(f"{name}_body", (110, 50, 26), (at[0], at[1], at[2] + 24), m, bevel=8), rot)
    place(K.box(f"{name}_cab", (55, 44, 24), (at[0], at[1], at[2] + 46), m, bevel=8), rot)
    a = math.radians(rot)
    for dx in (-35, 35):
        for dy in (-26, 26):
            w = K.cyl(f"{name}_w_{dx}_{dy}", 12, 8, (at[0] + dx * math.cos(a) - dy * math.sin(a), at[1] + dx * math.sin(a) + dy * math.cos(a), at[2] + 12),
                      K.mat("tyre", "#151515", rough=0.7), segs=20)
            place(w, rot, (90.0, 0.0))


def spares(p, at, seed, decks=3, pylons=3, feet=3):
    rng = random.Random(seed)
    x, y, z = at
    for q in range(decks):
        p.loose("deck", Vector((x + rng.uniform(-0.05, 0.05), y + rng.uniform(-0.05, 0.05), z + 0.003 + q * 0.0031)), rng.uniform(0, 40))
    for q in range(pylons):
        p.loose(rng.choice(("pylon_1", "pylon_2")), Vector((x + rng.uniform(-0.3, 0.3), y + rng.uniform(-0.25, 0.25), z + 0.016)), rng.uniform(0, 180), 90.0)
    for q in range(feet):
        p.loose("foot", Vector((x + rng.uniform(-0.3, 0.3), y + rng.uniform(-0.25, 0.25), z)), rng.uniform(0, 90))


def spiral():
    m = S.room_materials()
    floor(m=oak_floor())
    wall = K.mat("loft_wall", "#e9e4dc", rough=0.9)
    frame = K.mat("loft_frame", "#1b1b1c", rough=0.4)
    K.wall_with_windows("north", "x", 2.6, (-5.0, 5.0), 3.2, 0.2, wall, [(-2.4, -0.4, 0.35, 2.7), (0.4, 2.4, 0.35, 2.7)], frame)
    K.wall_with_windows("west", "y", -3.4, (-4.0, 2.6), 3.2, 0.2, wall, [], frame)
    rug((2.6, 2.4), (0.0, 0.0), (0.62, 0.58, 0.52, 1))
    plant_at(m, (-2.8, 2.1))
    sofa_block(m, (2.5, 1.7), 0.0, (0.30, 0.33, 0.36, 1))
    S.box("bench", (1.6, 0.4, 0.42), (-2.9, -0.6, 0.21), m["oak"], bevel=0.01)
    p = K.Pieces()
    g = K.Grid(p, at=(0.0, 0.0, 0.006), name="spiral")
    g.deck(-4, -3, 0).deck(-3, -3, 0)
    i, j, k = g.run(-2, -3, 0, 0, 5)
    g.deck(i, j, k)
    i, j, k = g.run(3, -2, k, 90, 5)
    g.deck(i, j, k)
    i, j, k = g.run(2, 3, k, 180, 5)
    g.deck(i, j, k)
    i, j, k = g.run(-3, 2, k, 270, 2)
    g.deck(i, j, k)
    i, j, k = g.run(-2, 0, k, 0, 1)
    g.area(-1, 1, -1, 1, k)
    towers = ((-1, -1), (1, -1), (-1, 1), (1, 1))
    for ti, tj in towers:
        g.deck(ti, tj, k + 2)
    g.plan()
    g.build()
    g.battlements(-1, 1, -1, 1, 18, gates={(-1, 0), *towers}, corners=False)
    for ti, tj in towers:
        g.battlements(ti, ti, tj, tj, 20)
    g.battlements(3, 3, -3, -3, 5, sides="es")
    g.battlements(3, 3, 3, 3, 10, sides="en")
    g.battlements(-3, -3, 3, 3, 15, sides="wn")
    g.battlements(-3, -3, 0, 0, 17, sides="ws")
    cloth_m = S.fabric("pennant", S.hex_lin("#b23a2e"), bump=0.1)
    pole = K.cyl("keep_pole", 2.5, 180, (0, 0, 0), K.mat("pole", "#2a2a2a", rough=0.4), segs=12)
    pole.matrix_world = K.Matrix.Translation(g.world(1, 1, 20, dz=90.0))
    flag = K.box("keep_flag", (70, 1.0, 40), (0, 0, 0), cloth_m)
    flag.matrix_world = K.Matrix.Translation(g.world(1, 1, 20, dz=158.0) + Vector((0.036, 0, 0)))
    K.vehicle("dump", g.world(3, -3, 5), 90.0)
    K.vehicle("loader", g.world(-3, 3, 15), 270.0)
    K.vehicle("forklift", g.world(0, 0, 18), 135.0)
    K.vehicle("grabber", g.world(1, 0, 18), 90.0)
    spares(p, (-0.95, -0.45, 0.006), 1)
    mug("mug_floor", (720, -760, 6), rot=200.0)
    book("book_floor", (980, -420, 6), "#7a2e35", rot=32.0)
    cloth("sock_a", (760, -330, 6), (120, 55, 26), "#cfd6de", rot=20.0, lumps=2, seed=1)
    cloth("sock_b", (880, -260, 6), (120, 55, 26), "#cfd6de", rot=-35.0, lumps=2, seed=2)
    drawing("drawing_a", (-300, -780, 6), 15.0, 2)
    crayons("crayons_a", (-120, -840, 6), 3)
    laptop("laptop", (-1150, 650, 6), rot=-20.0)
    cushion("floor_cushion", (1350, 650, 6), "#c9a46a", rot=25.0, tilt=(8.0, 0.0))
    cloth("throw", (1900, 1580, 400), (700, 520, 90), "#8a9a7a", seed=4)
    wood_blocks("blocks_a", (420, -820, 6), 6, 5)
    shoe("shoe_a", (1250, -150, 6), "#2f4a6e", rot=60.0)
    shoe("shoe_b", (1180, 80, 6), "#2f4a6e", rot=95.0)
    K.lights(sky=1.4, sun_dir=(-0.35, 0.8, 0.5), sun_energy=5.0, fill=[((0.0, -1.5, 2.6), (3.0, 2.0), 160.0, (1.0, 0.97, 0.94))])
    K.camera((0.0, -0.05, 0.38), -112.0, 26.0, 3.6, 47.0, 2.2)
    return {"g": g}


def teddy(at, rot=0.0, size=1.0):
    fur = S.fabric("teddy_fur", S.hex_lin("#9a6a3f"), bump=0.6)
    x, y, z = at
    s = size
    c, sn = math.cos(math.radians(rot)), math.sin(math.radians(rot))

    def p(dx, dy, dz):
        return (x + c * dx - sn * dy, y + sn * dx + c * dy, z + dz)
    K.ball("teddy_body", (70 * s, 60 * s, 85 * s), p(0, 0, 85 * s), fur)
    K.ball("teddy_head", (55 * s, 50 * s, 50 * s), p(0, -10 * s, 200 * s), fur)
    K.ball("teddy_snout", (22 * s, 18 * s, 16 * s), p(0, -55 * s, 190 * s), K.mat("teddy_snout", "#d8b48a", rough=0.9))
    for sx in (-1, 1):
        K.ball(f"teddy_ear_{sx}", (18 * s, 8 * s, 18 * s), p(sx * 40 * s, 0, 245 * s), fur)
        K.ball(f"teddy_arm_{sx}", (22 * s, 22 * s, 55 * s), p(sx * 70 * s, -15 * s, 110 * s), fur)
        K.ball(f"teddy_leg_{sx}", (28 * s, 50 * s, 26 * s), p(sx * 40 * s, -55 * s, 26 * s), fur)


def layers():
    m = S.room_materials()
    floor()
    wall = K.mat("den_wall", "#6f7d68", rough=0.92)
    frame = K.mat("den_frame", "#1d1d1d", rough=0.4)
    K.wall_with_windows("north", "x", 1.6, (-4.0, 4.0), 3.0, 0.2, wall, [(1.2, 2.9, 0.45, 2.5)], frame)
    K.wall_with_windows("west", "y", -2.2, (-4.0, 1.6), 3.0, 0.2, wall, [], frame)
    rug((3.0, 2.3), (0.15, 0.0), (0.55, 0.36, 0.26, 1), bump=0.5)
    S.box("console", (1.8, 0.4, 0.5), (-0.6, 1.25, 0.25), m["oak"], bevel=0.01)
    plant_at(m, (-1.85, 1.2))
    sofa_block(m, (2.6, 0.2), 0.0, (0.72, 0.66, 0.56, 1))
    p = K.Pieces()
    g = K.Grid(p, at=(-0.36, -0.32, 0.006), name="layers")
    g.area(0, 2, 0, 2, 2).area(5, 7, 0, 2, 4).area(3, 5, 5, 6, 6)
    g.run(-2, 1, 0, 0, 2)
    g.run(3, 1, 2, 0, 2)
    g.run(5, 3, 4, 90, 2)
    g.run(2, 5, 6, 180, 6, down=True)
    g.run(1, -1, 2, 270, 2, down=True)
    g.plan()
    g.build()
    K.vehicle("dump", g.world(1, 1, 2), 0.0)
    K.vehicle("forklift", g.world(6, 1, 4), 120.0)
    K.vehicle("loader", g.world(4, 5, 6), 180.0)
    K.vehicle("grabber", g.world(1, -3, 0, dz=-3.0), 90.0)
    K.cyl("popcorn_bowl", 80, 80, (760, -640, 46), K.mat("popcorn_bowl", "#d6402f", rough=0.3), r2=120, bevel=3)
    rng = random.Random(41)
    pop = K.mat("popcorn", "#f4e3b5", rough=0.8)
    for q in range(26):
        x, y = rng.uniform(-80, 80), rng.uniform(-80, 80)
        K.ball(f"pop_{q}", (14, 12, 11), (760 + x, -640 + y, 90 + rng.uniform(0, 25)), pop)
    for q in range(7):
        K.ball(f"pop_floor_{q}", (14, 12, 11), (560 + rng.uniform(-200, 200), -560 + rng.uniform(-120, 120), 14), pop)
    flat("tv_remote", (1000, -380, 6), (48, 180, 18), "#1c1c1c", rot=30.0, rough=0.4, bevel=6)
    cushion("den_cushion", (-1050, -560, 6), "#c98a4b", rot=20.0, tilt=(6.0, 0.0))
    cloth("den_sock_a", (300, -720, 6), (120, 55, 26), "#9aa6b2", rot=10.0, lumps=2, seed=42)
    toy_car("den_car", (-560, -760, 6), "#2a64c5", rot=40.0)
    spares(p, (1.2, -0.45, 0.006), 43)
    mug("den_mug", (-300, 1250, 500), "#3f6e8a", rot=160.0)
    paper("den_mail_a", (-900, 1220, 500), rot=12.0)
    paper("den_mail_b", (-860, 1250, 500.5), rot=-8.0, color="#efe3c8", size=(110, 220))
    cloth("den_throw", (2550, 300, 400), (900, 600, 110), "#b9a27a", seed=44)
    S.book_stack("den_books", -1350, 700, 150, random.Random(45))
    drawing("den_drawing", (-720, -650, 6), 25.0, 46)
    crayons("den_crayons", (-560, -560, 6), 47)
    K.lights(sky=1.2, sun_dir=(0.45, 0.8, 0.45), sun_energy=4.5, fill=[((0.0, -1.2, 2.6), (3.0, 2.0), 170.0, (1.0, 0.97, 0.94))])
    K.camera((0.05, 0.05, 0.16), -108.0, 30.0, 3.0, 45.0, 2.4)
    return {"g": g}


def bunks():
    floor(m=oak_floor(light="#d8bd94", dark="#b39468"))
    wall = K.mat("bed_wall", "#a9bfd0", rough=0.92)
    frame = K.mat("bed_frame_win", "#f4f4f4", rough=0.4)
    K.wall_with_windows("north", "x", 1.78, (-3.0, 4.0), 2.7, 0.2, wall, [], frame)
    K.wall_with_windows("east", "y", 2.7, (-3.0, 1.78), 2.7, 0.2, wall, [(-1.2, 0.6, 0.8, 2.3)], frame)
    K.wall_with_windows("west", "y", -1.5, (-3.0, 1.78), 2.7, 0.2, wall, [], frame)
    pine = S.MATS.wood("pine", S.hex_lin("#e6cfa6"), S.hex_lin("#c9ab7c"), 25.0, rough=0.55, grain_axis="Z", distortion=3.0)
    sheet = S.fabric("sheet", (0.92, 0.92, 0.9, 1))
    quilt = S.fabric("quilt", S.hex_lin("#e07b4f"), bump=0.3)
    x0, x1, y0, y1 = -0.3, 1.9, 0.75, 1.65
    low = 0.4
    for x in (x0, x1):
        for y in (y0, y1):
            S.box(f"post_{x}_{y}", (0.07, 0.07, 1.72), (x, y, 0.86), pine, bevel=0.006)
    for zt in (1.2, low):
        for y in (y0, y1):
            S.box(f"rail_{zt}_{y}", (x1 - x0, 0.05, 0.14), ((x0 + x1) / 2, y, zt - 0.07), pine, bevel=0.004)
        for x in (x0, x1):
            S.box(f"end_{zt}_{x}", (0.05, y1 - y0, 0.14), (x, (y0 + y1) / 2, zt - 0.07), pine, bevel=0.004)
        S.box(f"mattress_{zt}", (x1 - x0 - 0.06, y1 - y0 - 0.06, 0.14), ((x0 + x1) / 2, (y0 + y1) / 2, zt - 0.07), sheet, bevel=0.03)
    for x in (x0, x1):
        S.box(f"head_{x}", (0.04, y1 - y0, 0.38), (x, (y0 + y1) / 2, 1.42), pine, bevel=0.005)
        S.box(f"foot_{x}", (0.04, y1 - y0, 0.22), (x, (y0 + y1) / 2, low + 0.14), pine, bevel=0.005)
    for y in (y0, y1):
        for z in (1.3, 1.42):
            S.box(f"guard_{y}_{z}", (x1 - x0, 0.035, 0.05), ((x0 + x1) / 2, y, z), pine, bevel=0.004)
    S.box("quilt_top", (1.5, 0.92, 0.035), (1.1, 1.2, 1.215), quilt, bevel=0.012)
    K.ball("pillow_top", (120, 250, 55), (-120, 1200, 1240), sheet)
    for y in (1.0, 1.4):
        S.box(f"ladder_{y}", (0.05, 0.04, 1.45), (x1 + 0.06, y, 0.725), pine, bevel=0.004)
    for i in range(5):
        S.box(f"rung_{i}", (0.035, 0.42, 0.03), (x1 + 0.06, 1.2, 0.3 + i * 0.24), pine, bevel=0.004)
    teddy((250, 1300, 1200), rot=-10.0, size=0.9)
    cloth("hoodie", (650, 760, 1215), (420, 300, 70), "#6b6f72", seed=11)
    rug((1.6, 1.0), (1.3, -0.35), (0.78, 0.74, 0.66, 1), bump=0.6)
    K.ball("ball", (110, 110, 110), (-900, 450, 110), K.mat("ball", "#d6402f", rough=0.35, coat=0.3))
    p = K.Pieces()
    g = K.Grid(p, at=(0.0, 0.0, 0.0), name="bunk_climb")
    g.deck(-7, 0, 0).deck(-8, 0, 0)
    i, j, k = g.run(-6, 0, 0, 0, 6)
    g.deck(i, j, k)
    i, j, k = g.run(0, 1, k, 90, 4)
    g.plan()
    g.build()
    bed = K.Grid(p, at=(0.0, 0.0, low), name="bottom_bunk")
    bed.area(0, 6, 5, 7, 0)
    bed.clear(1, 7).clear(2, 7)
    bed.area(3, 6, 6, 7, 0).area(3, 6, 6, 7, 2)
    bed.run(1, 7, 0, 0, 2)
    bed.plan()
    bed.build()
    bed.battlements(3, 6, 6, 7, 2, sides="ws", gates={(3, 7)})
    K.vehicle("forklift", bed.world(5, 7, 2), 200.0)
    K.vehicle("dump", bed.world(1, 5, 0), 0.0)
    K.vehicle("grabber", bed.world(5, 5, 0), 180.0)
    quilt2 = S.fabric("quilt_low", S.hex_lin("#4f7fbf"), bump=0.3)
    S.box("quilt_low", (0.72, 0.9, 0.04), (1.47, 1.2, low + 0.02), quilt2, bevel=0.015)
    K.vehicle("loader", g.world(0, 0, 6), 90.0)
    tshirt("tshirt", (650, -420, 0), "#d6402f", rot=20.0, seed=12)
    jeans("jeans", (1350, -200, 6), "#34507a", rot=-70.0, seed=13)
    cloth("sock_1", (320, -650, 0), (120, 55, 26), "#f2f2f2", rot=40.0, lumps=2, seed=14)
    cloth("sock_2", (1150, -820, 6), (120, 55, 26), "#f2f2f2", rot=-30.0, lumps=2, seed=15)
    backpack("schoolbag", (-650, 520, 0), "#2f6e5a", rot=-15.0, tilt=(-12.0, 0.0))
    book("book_1", (-300, -520, 0), "#2a64c5", rot=25.0)
    book("book_2", (-260, -500, 22), "#f2b705", rot=-10.0)
    drawing("drawing_b", (-1000, -450, 0), -20.0, 21)
    crayons("crayons_b", (-820, -620, 0), 22)
    shoe("sneaker_1", (2150, 250, 0), "#e8e8e8", rot=70.0)
    shoe("sneaker_2", (2250, 450, 0), "#e8e8e8", rot=110.0)
    spares(p, (0.45, -0.45, 0.006), 23)
    K.lights(sky=1.2, sun_dir=(0.9, -0.3, 0.45), sun_energy=4.0, fill=[((0.6, -1.4, 2.4), (3.0, 2.0), 170.0, (1.0, 0.97, 0.94)),
                                                                     ((0.8, 0.2, 0.75), (1.6, 0.6), 25.0, (1.0, 0.95, 0.9))])
    book("bunk_book", (500, 1420, 400), "#7a2e35", rot=-30.0)
    cushion("bunk_pillow", (1700, 1200, 400), "#f2f2f2", rot=80.0, size=(500, 300, 110))
    wood_blocks("bunk_blocks", (250, 1420, 400), 4, 31)
    K.camera((0.35, 0.55, 0.4), -115.0, 19.0, 3.0, 30.0, 2.8)
    return {"g": g, "bed": bed}


def lotr():
    m = S.room_materials()
    floor(m=oak_floor(light="#8a6142", dark="#5e3f28"))
    wall = K.mat("dining_wall", "#3f5145", rough=0.92)
    frame = K.mat("dining_frame", "#e9e4dc", rough=0.4)
    K.wall_with_windows("north", "x", 1.7, (-4.0, 4.0), 3.0, 0.2, wall, [(-2.3, -1.1, 0.8, 2.5), (1.1, 2.3, 0.8, 2.5)], frame)
    K.wall_with_windows("west", "y", -3.0, (-4.0, 1.7), 3.0, 0.2, wall, [], frame)
    walnut = m["oak"]
    S.box("table_top", (2.4, 1.15, 0.04), (0.0, 0.0, 0.73), walnut, bevel=0.01)
    for sx in (-1, 1):
        for sy in (-1, 1):
            S.box(f"table_leg_{sx}{sy}", (0.07, 0.07, 0.71), (sx * 1.1, sy * 0.48, 0.355), walnut, bevel=0.006)
    for x in (-0.8, 0.0, 0.8):
        S.box(f"chair_seat_{x}", (0.46, 0.46, 0.05), (x, 0.85, 0.46), walnut, bevel=0.008)
        S.box(f"chair_back_{x}", (0.46, 0.05, 0.5), (x, 1.07, 0.74), walnut, bevel=0.008)
        for sx in (-1, 1):
            for sy in (-1, 1):
                S.box(f"chair_leg_{x}_{sx}{sy}", (0.035, 0.035, 0.44), (x + sx * 0.2, 0.85 + sy * 0.2, 0.22), walnut)
    S.box("sideboard", (1.6, 0.45, 0.8), (-0.4, 1.45, 0.4), walnut, bevel=0.01)
    brass = K.mat("brass", "#b08d57", rough=0.3, metal=1.0)
    for x in (-0.9, -0.75):
        K.cyl(f"candle_holder_{x}", 30, 120, (x / S.MM, 1450, 860), brass, r2=18)
        K.cyl(f"candle_{x}", 11, 180, (x / S.MM, 1450, 1010), K.mat("wax", "#f1e9d8", rough=0.6))
    p = K.Pieces()
    g = K.Grid(p, at=(0.0, 0.08, 0.75), name="minas")
    for x in range(-6, 7):
        for y in range(-2, 3):
            g.deck(x, y, (3, 6, 9)[min(6 - abs(x), 2 - abs(y))])
    for x in (-5, -4, -3, -2):
        g.clear(x, -2)
    g.run(-5, -2, 3, 0, 3)
    g.deck(-2, -2, 6)
    for x in (1, 2, 3, 4):
        g.clear(x, -1)
    g.run(1, -1, 6, 0, 3)
    g.deck(4, -1, 9)
    g.run(4, -3, 0, 180, 3)
    g.deck(1, -3, 3)
    for x in (-1, 0, 1, 2, 3):
        g.clear(x, 0)
    g.run(3, 0, 9, 180, 3)
    g.deck(0, 0, 12).deck(-1, 0, 12).deck(-1, 0, 24)
    g.plan()
    g.build()
    for x in (-6, -4, -1, 3, 5, 6):
        g.put("pylon_1", x * 160.0, -2 * 160.0 - 60.0, K.surf(3))
    for x in range(-6, 7, 2):
        g.put("pylon_1", x * 160.0, 2 * 160.0 + 60.0, K.surf(3))
    for x in (-5, -3, -1, 5):
        g.put("pylon_1", x * 160.0, -160.0 - 60.0, K.surf(6))
    for sx in (-1, 1):
        for sy in (-1, 1):
            g.put("pylon_2", -160.0 + sx * 60.0, sy * 60.0, K.surf(24))
    banner = S.fabric("banner", S.hex_lin("#e9e4dc"), bump=0.1)
    for n, (x, y, k) in enumerate(((-160.0, 0.0, 26), (-6 * 160.0 + 60, 2 * 160.0 + 60, 4), (6 * 160.0 - 60, 2 * 160.0 + 60, 4))):
        pole = K.cyl(f"flag_pole_{n}", 2.0, 120, (0, 0, 0), brass, segs=12)
        pole.matrix_world = g.m0 @ K.Matrix.Translation((x * S.MM, y * S.MM, (K.surf(k) + 60) * S.MM))
        flag = K.box(f"flag_{n}", (60, 1.0, 34), (0, 0, 0), banner)
        flag.matrix_world = g.m0 @ K.Matrix.Translation(((x + 30) * S.MM, y * S.MM, (K.surf(k) + 100) * S.MM))
    o = K.Grid(p, at=(1.75, 0.7, 0.0), name="orthanc")
    for i in range(-1, 3):
        for j in range(-1, 3):
            if i in (0, 1) and j in (0, 1):
                o.deck(i, j, 36)
            else:
                o.deck(i, j, 1)
    o.plan()
    o.build()
    for x, y in ((-80.0, -80.0), (240.0, -80.0), (-80.0, 240.0), (240.0, 240.0)):
        o.put("pylon_2", x + (20.0 if x < 0 else -20.0), y + (20.0 if y < 0 else -20.0), K.surf(36))
    for x, y in ((80.0 - 20.0, 80.0 - 20.0), (80.0 + 20.0, 80.0 + 20.0)):
        o.put("pylon_2", x, y, K.surf(36))
    K.vehicle("dump", g.world(-4, 0, 9), 0.0)
    K.vehicle("forklift", g.world(-1, -1, 6), 0.0)
    cloth("cardigan", (800, 1060, 760), (480, 160, 260), "#8b5a3c", seed=51)
    for nm, (x, y, z, c, sz) in {"mail_1": (-700, 1420, 800, "#f6f4ef", (210, 297)), "mail_2": (-660, 1440, 800.5, "#e9dcc0", (110, 220)),
                                  "mail_3": (-620, 1400, 801, "#f6f4ef", (110, 220))}.items():
        paper(nm, (x, y, z), rot=x / 40.0, color=c, size=sz)
    K.cyl("fruit_bowl_sb", 80, 70, (-150, 1450, 835), K.mat("fruit_bowl_sb", "#e7e2d8", rough=0.3), r2=140, bevel=3)
    rng = random.Random(52)
    for q in range(9):
        K.ball(f"sb_fruit_{q}", (36, 36, 36), (-150 + rng.uniform(-70, 70), 1450 + rng.uniform(-70, 70), 885 + rng.uniform(0, 20)),
               K.mat(f"sb_fruit_{q}", rng.choice(("#f07a1a", "#c4281c", "#8bbf3a")), rough=0.35, coat=0.3))
    mug("table_mug", (1130, -480, 750), "#e7e2d8", rot=250.0)
    plate_of("crumb_plate", (-1110, -470, 750), r=80.0)
    flat("keys", (-500, 1500, 800), (60, 30, 6), "#b08d57", rot=30.0, rough=0.3)
    box_c = K.mat("cardboard", "#c8a174", rough=0.85)
    bx, by = 1500, -250
    for nm, size, off in (("kitbox_floor", (420, 320, 4), (0, 0, 2)), ("kitbox_a", (420, 4, 180), (0, -160, 90)), ("kitbox_b", (420, 4, 180), (0, 160, 90)),
                          ("kitbox_c", (4, 320, 180), (-210, 0, 90)), ("kitbox_d", (4, 320, 180), (210, 0, 90)), ("kitbox_flap", (420, 4, 160), (0, -240, 175))):
        ob = K.box(nm, size, (bx + off[0], by + off[1], off[2]), box_c, bevel=1)
        if nm == "kitbox_flap":
            place(ob, 0.0, (-55.0, 0.0))
    spares(p, (1.45, -0.6, 0.0), 53, decks=4, pylons=2, feet=0)
    spares(p, (0.9, -0.75, 0.0), 54, decks=0, pylons=4, feet=4)
    paper("instructions_a", (-700, -700, 0), rot=-20.0)
    paper("instructions_b", (-450, -760, 0.5), rot=15.0)
    backpack("dining_bag", (-1350, -420, 0), "#7a2e35", rot=30.0, tilt=(-10.0, 0.0))
    K.lights(sky=0.7, sun_dir=(-0.5, 0.85, 0.22), sun_energy=4.0, sun_color=(1.0, 0.78, 0.55),
             fill=[((0.0, -1.0, 2.6), (3.0, 2.0), 110.0, (1.0, 0.93, 0.85))])
    K.camera((0.3, 0.1, 1.0), -97.0, 17.0, 3.8, 35.0, 3.2)
    return {"g": g, "o": o}


def plate_of(name, at, r=110.0):
    K.cyl(name, r, 10, (at[0], at[1], at[2] + 5), K.mat("china", "#f4f2ee", rough=0.25), r2=r * 0.8, bevel=2)


def fronts(name, x0, x1, y_face, z0, z1, n, m, handle, facing=-1, drawers=False, up=False):
    w = (x1 - x0) / n
    y = y_face + facing * 0.009
    if drawers:
        h = (z1 - z0) / n
        for q in range(n):
            zc = z0 + (q + 0.5) * h
            S.box(f"{name}_{q}", (x1 - x0 - 0.006, 0.018, h - 0.006), ((x0 + x1) / 2, y, zc), m, bevel=0.002)
            S.box(f"{name}_pull_{q}", (min(0.3, (x1 - x0) * 0.5), 0.02, 0.012), ((x0 + x1) / 2, y + facing * 0.018, zc + h * 0.3), handle, bevel=0.004)
        return
    for q in range(n):
        xc = x0 + (q + 0.5) * w
        S.box(f"{name}_{q}", (w - 0.006, 0.018, z1 - z0), (xc, y, (z0 + z1) / 2), m, bevel=0.002)
        hx = xc + (w / 2 - 0.05) * (1 if q % 2 == 0 else -1)
        hz = z0 + 0.12 if up else z1 - 0.15
        S.box(f"{name}_pull_{q}", (0.012, 0.02, 0.16), (hx, y + facing * 0.018, hz), handle, bevel=0.004)


def kitchen():
    floor(m=K.mat("stone_floor", "#d4d0ca", rough=0.5))
    wall = K.mat("kitchen_wall", "#f3f1ec", rough=0.92)
    frame = K.mat("kitchen_frame", "#1e1e1e", rough=0.4)
    K.wall_with_windows("north", "x", 2.1, (-4.0, 4.0), 2.8, 0.2, wall, [(-0.75, 0.75, 1.1, 2.2)], frame)
    K.wall_with_windows("west", "y", -2.6, (-4.0, 2.1), 2.8, 0.2, wall, [], frame)
    cab = K.mat("cabinet", "#eceae4", rough=0.45)
    wood = S.MATS.wood("island_wood", S.hex_lin("#6b4a30"), S.hex_lin("#4a3120"), 30.0, rough=0.45, grain_axis="Z", distortion=2.0)
    top_m = K.mat("black_quartz", "#141415", rough=0.22, coat=0.3)
    handle = K.mat("handle", "#1a1a1a", rough=0.3, metal=0.8)
    steel = K.mat("steel", "#c9ccd0", rough=0.25, metal=1.0)
    S.box("back_run", (4.2, 0.6, 0.86), (0.0, 1.7, 0.43), cab, bevel=0.004)
    S.box("back_top", (4.24, 0.66, 0.04), (0.0, 1.68, 0.9), top_m, bevel=0.004)
    fronts("back_doors", -2.1, -0.4, 1.4, 0.1, 0.84, 3, cab, handle)
    fronts("back_sink", -0.4, 0.4, 1.4, 0.1, 0.84, 2, cab, handle)
    fronts("back_drawers", 0.4, 0.95, 1.4, 0.1, 0.84, 3, cab, handle, drawers=True)
    fronts("back_oven", 0.95, 1.55, 1.4, 0.1, 0.84, 1, K.mat("oven_glass", "#1c1d1f", rough=0.15, coat=0.5), steel, drawers=True)
    fronts("back_doors_r", 1.55, 2.1, 1.4, 0.1, 0.84, 1, cab, handle)
    S.box("plinth", (4.2, 0.55, 0.1), (0.0, 1.72, 0.05), K.mat("plinth", "#2a2a2a", rough=0.6))
    S.box("splash", (4.2, 0.02, 0.58), (0.0, 2.0, 1.21), K.mat("splash", "#f6f4ef", rough=0.15, coat=0.4))
    for q in range(1, 8):
        S.box(f"grout_{q}", (4.2, 0.022, 0.003), (0.0, 2.0, 0.92 + q * 0.072), K.mat("grout", "#d9d5cc", rough=0.9))
    S.box("sink", (0.6, 0.4, 0.02), (0.0, 1.65, 0.915), K.mat("sink", "#2b2b2c", rough=0.3, metal=0.5))
    K.cyl("tap", 12, 300, (0, 1910, 1070), steel, segs=16)
    S.box("tap_spout", (0.03, 0.2, 0.025), (0.0, 1.82, 1.21), steel, bevel=0.008)
    S.box("hob", (0.6, 0.5, 0.008), (1.25, 1.68, 0.924), K.mat("hob", "#0d0d0e", rough=0.1, coat=0.8))
    S.box("hood", (0.62, 0.48, 0.12), (1.25, 1.8, 1.62), steel, bevel=0.004)
    S.box("hood_chimney", (0.28, 0.25, 1.1), (1.25, 1.88, 2.23), steel, bevel=0.004)
    for x0, x1 in ((-2.1, -0.85), (1.65, 2.1)):
        S.box(f"upper_{x0}", (x1 - x0, 0.34, 0.75), ((x0 + x1) / 2, 1.85, 1.86), cab, bevel=0.004)
        fronts(f"upper_doors_{x0}", x0, x1, 1.68, 1.49, 2.23, max(1, round((x1 - x0) / 0.42)), cab, handle, up=True)
    S.box("fridge", (0.9, 0.7, 2.0), (2.6, 1.6, 1.0), steel, bevel=0.01)
    S.box("fridge_gap", (0.004, 0.02, 1.9), (2.6, 1.25, 1.0), K.mat("gap", "#3a3a3a"))
    for x in (2.56, 2.64):
        S.box(f"fridge_handle_{x}", (0.02, 0.03, 0.6), (x, 1.22, 1.15), handle, bevel=0.005)
    S.box("pantry", (0.55, 0.62, 2.3), (3.33, 1.7, 1.15), cab, bevel=0.004)
    fronts("pantry_doors", 3.06, 3.6, 1.39, 0.1, 2.25, 1, cab, handle)
    S.box("island_body", (1.86, 0.9, 0.84), (0.0, 0.0, 0.42), wood, bevel=0.004)
    S.box("island_top", (1.92, 0.96, 0.04), (0.0, 0.0, 0.86), top_m, bevel=0.004)
    fronts("island_front", -0.93, 0.93, -0.45, 0.06, 0.82, 4, wood, handle, facing=-1)
    shade = K.mat("pendant_kitchen", "#1d1d1d", rough=0.4)
    bulb = S.MATS.emissive("bulb_kitchen", (1.0, 0.85, 0.65, 1), 15.0)
    for x in (-0.6, 0.0, 0.6):
        K.cyl(f"pendant_{x}", 110, 160, (x / S.MM, 0, 1900), shade, r2=40)
        K.cyl(f"cord_{x}", 3, 800, (x / S.MM, 0, 2380), shade)
        K.ball(f"bulb_{x}", (35, 35, 35), (x / S.MM, 0, 1830), bulb)
    p = K.Pieces()
    sx, sy = -0.88, -0.4
    g = K.Grid(p, at=(sx, sy, 0.0), name="kitchen")
    g.area(-4, -1, -3, -1, 0)
    i, j, k = g.run(0, -1, 0, 0, 12)
    g.deck(i, j, k)
    i, j, k = g.run(12, 0, k, 90, 6)
    g.deck(i, j, k)
    i, j, k = g.run(11, 6, k, 180, 4)
    g.deck(i, j, k)
    g.plan()
    g.build()
    c = K.Grid(p, at=(sx, sy, 0.88), name="counter")
    c.area(6, 8, 4, 5, 0)
    c.build()
    zt = 880.0
    plate_of("pancake_plate", (-600, -150, zt))
    gold = K.mat("pancake", "#d89a4a", rough=0.6)
    for n in range(6):
        K.cyl(f"pancake_{n}", 62 - n % 2 * 3, 9, (-600, -150, zt + 16 + n * 9), gold, r2=60, bevel=3)
    S.box("butter", (0.02, 0.02, 0.012), (-0.6, -0.15, (zt + 16 + 6 * 9) / 1000.0), K.mat("butter", "#f6e7a1", rough=0.4))
    K.cyl("bowl", 70, 70, (-300, 170, zt + 35), K.mat("bowl", "#f4f2ee", rough=0.25), r2=120, bevel=3)
    rng = random.Random(4)
    for n in range(14):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(0, 70)
        col = rng.choice(("#f07a1a", "#c4281c", "#8bbf3a", "#f6c915"))
        K.ball(f"fruit_{n}", (34, 34, 34), (-300 + r * math.cos(a), 170 + r * math.sin(a), zt + 80 + rng.uniform(0, 25)), K.mat(f"fruit_{n}", col, rough=0.35, coat=0.3))
    S.box("board", (0.34, 0.22, 0.02), (-0.7, 0.22, (zt + 10) / 1000.0), S.MATS.wood("board", S.hex_lin("#b98a57"), S.hex_lin("#93683c"), 30.0), bevel=0.004)
    crois = K.mat("croissant", "#c27a35", rough=0.55)
    for n, (x, y) in enumerate(((-780, 190), (-700, 250), (-620, 200), (-740, 270))):
        K.ball(f"croissant_{n}", (55, 24, 20), (x, y, zt + 38), crois, rot=(0, 0, rng.uniform(-0.6, 0.6)))
    juice = K.mat("juice", "#f6a32a", rough=0.12, coat=1.0)
    for n, x in enumerate((-80, 0, 80)):
        K.cyl(f"juice_{n}", 30, 105, (x, 300, zt + 52), juice, segs=32, bevel=2)
    K.cyl("coffee_pot", 60, 170, (650, 250, zt + 85), K.mat("pot", "#2a2a2a", rough=0.3, metal=0.6), r2=50)
    for n, (x, y) in enumerate(((760, 60), (830, 140))):
        K.cyl(f"mug_{n}", 40, 90, (x, y, zt + 45), K.mat("mug", "#e7e2d8", rough=0.3), segs=32)
    K.ball("bread", (120, 60, 45), (-150, -250, zt + 40), K.mat("bread", "#b87532", rough=0.7))
    K.vehicle("forklift", c.world(7, 4, 0), 270.0)
    zb = 920.0
    for nm, at, size, col, rot in (("cereal", (-1500, 1650), (200, 70, 300), "#e8b43a", 10.0), ("cereal_2", (-1250, 1700), (190, 65, 280), "#c4281c", -6.0),
                                    ("milk", (-1050, 1600), (70, 70, 200), "#f4f4f4", 0.0), ("toaster", (1850, 1700), (280, 160, 180), "#c9ccd0", 0.0),
                                    ("bread_bag", (-1850, 1650), (300, 130, 110), "#e9d6b0", 20.0)):
        flat(nm, (at[0], at[1], zb), size, col, rot, rough=0.5, bevel=4)
    K.cyl("kettle", 80, 200, (600, 1680, zb + 100), K.mat("kettle", "#2a2a2a", rough=0.25, metal=0.8), r2=60)
    for q in range(4):
        plate_of(f"rack_plate_{q}", (-650 + q * 30, 1700, zb + 20 + q * 12), r=100.0)
    flat("towel_k", (1250, 1365, 560), (260, 10, 300), "#c84a3a", rough=0.95, bevel=3)
    rng = random.Random(61)
    cereal_m = K.mat("cereal_bits", "#e0a43a", rough=0.7)
    for q in range(14):
        K.ball(f"cereal_bit_{q}", (9, 9, 5), (-420 + rng.uniform(-120, 160), -300 + rng.uniform(-90, 90), zt + 5), cereal_m)
    for q in range(8):
        K.ball(f"cereal_floor_{q}", (9, 9, 5), (-500 + rng.uniform(-300, 300), -900 + rng.uniform(-200, 200), 5), cereal_m)
    flat("phone", (-420, -360, zt), (75, 150, 8), "#111111", rot=25.0, rough=0.2, bevel=3)
    paper("newspaper", (550, -250, zt), rot=-15.0, color="#e9e6df", size=(300, 420))
    shoe("kid_shoe_a", (1350, -950, 0), "#d6402f", rot=40.0)
    shoe("kid_shoe_b", (1550, -800, 0), "#d6402f", rot=95.0)
    backpack("kitchen_bag", (-1250, -250, 0), "#2a64c5", rot=80.0, tilt=(-10.0, 0.0))
    toy_car("kitchen_car", (300, -1100, 0), "#f2b705", rot=-30.0)
    K.cyl("pet_bowl", 110, 60, (-1300, 700, 30), K.mat("pet_bowl", "#7aa6c2", rough=0.3), r2=90)
    for q, (x, z, col) in enumerate(((2400, 1300, "#f2b705"), (2650, 1150, "#2a64c5"), (2500, 900, "#d6402f"))):
        ob = K.box(f"fridge_art_{q}", (180, 2, 230), (x, 1246, z), K.mat(f"fridge_art_{q}", col, rough=0.9))
        place(ob, 0.0, (0.0, q * 4.0 - 4.0))
    spares(p, (0.9, -0.85, 0.0), 62, decks=2, pylons=3, feet=2)
    K.vehicle("dump", g.world(12, -1, 12), 90.0)
    K.vehicle("loader", g.world(12, 6, 18), 180.0)
    K.lights(sky=1.3, sun_dir=(-0.2, 0.9, 0.5), sun_energy=4.5, fill=[((0.4, -1.3, 2.5), (3.0, 2.0), 170.0, (1.0, 0.97, 0.94))])
    K.camera((0.3, 0.0, 0.5), -55.0, 26.0, 3.8, 35.0, 2.8)
    return {"g": g, "c": c}


SCENES = {"spiral": spiral, "layers": layers, "bunks": bunks, "lotr": lotr, "kitchen": kitchen}


def parse():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    opts = {"scene": "spiral", "engine": "CYCLES", "pct": 100, "samples": 256, "out": "", "save": ""}
    for i in range(0, len(argv), 2):
        opts[argv[i].lstrip("-")] = argv[i + 1]
    opts["out"] = opts["out"] or os.path.join(OUT, f"{opts['scene']}.png")
    return opts


def main():
    opts = parse()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    random.seed(11)
    SCENES[opts["scene"]]()
    K.render(opts)


if __name__ == "__main__":
    main()
