import math
import os
import random
import sys

import bpy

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
    i, j, k = g.run(-2, 0, k, 0, 2)
    g.deck(i, j, k)
    g.plan()
    g.build()
    K.vehicle("dump", g.world(3, -3, 5), 90.0)
    K.vehicle("loader", g.world(-3, 3, 15), 270.0)
    K.vehicle("forklift", g.world(0, 0, 19), 200.0)
    K.lights(sky=1.4, sun_dir=(-0.35, 0.8, 0.5), sun_energy=5.0, fill=[((0.0, -1.5, 2.6), (3.0, 2.0), 160.0, (1.0, 0.97, 0.94))])
    K.camera((0.0, -0.05, 0.3), -112.0, 27.0, 3.3, 47.0, 2.2)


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


def duck(at, size=1.0, rot=0.0):
    y_ = K.mat("duck", "#f6c915", rough=0.25, coat=0.4)
    x, y, z = at
    s = size
    c, sn = math.cos(math.radians(rot)), math.sin(math.radians(rot))

    def p(dx, dy, dz):
        return (x + c * dx - sn * dy, y + sn * dx + c * dy, z + dz)
    K.ball("duck_body", (70 * s, 50 * s, 40 * s), p(0, 0, 40 * s), y_)
    K.ball("duck_tail", (25 * s, 20 * s, 20 * s), p(-60 * s, 0, 60 * s), y_)
    K.ball("duck_head", (32 * s, 32 * s, 32 * s), p(35 * s, 0, 100 * s), y_)
    K.ball("duck_beak", (22 * s, 14 * s, 6 * s), p(68 * s, 0, 96 * s), K.mat("beak", "#f07a1a", rough=0.3, coat=0.3))
    for sy in (-1, 1):
        K.ball(f"duck_eye_{sy}", (5 * s, 5 * s, 6 * s), p(52 * s, sy * 18 * s, 110 * s), K.mat("eye", "#111111", rough=0.2))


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
    K.lights(sky=1.2, sun_dir=(0.45, 0.8, 0.45), sun_energy=4.5, fill=[((0.0, -1.2, 2.6), (3.0, 2.0), 170.0, (1.0, 0.97, 0.94))])
    K.camera((0.05, 0.05, 0.16), -108.0, 30.0, 3.0, 45.0, 2.4)


def bunks():
    floor(m=oak_floor(light="#d8bd94", dark="#b39468"))
    wall = K.mat("bed_wall", "#a9bfd0", rough=0.92)
    frame = K.mat("bed_frame_win", "#f4f4f4", rough=0.4)
    K.wall_with_windows("north", "x", 1.78, (-3.0, 4.0), 2.7, 0.2, wall, [], frame)
    K.wall_with_windows("east", "y", 2.7, (-3.0, 1.78), 2.7, 0.2, wall, [(-1.2, 0.6, 0.8, 2.3)], frame)
    K.wall_with_windows("west", "y", -1.3, (-3.0, 1.78), 2.7, 0.2, wall, [], frame)
    pine = S.MATS.wood("pine", S.hex_lin("#e6cfa6"), S.hex_lin("#c9ab7c"), 25.0, rough=0.55, grain_axis="Z", distortion=3.0)
    sheet = S.fabric("sheet", (0.92, 0.92, 0.9, 1))
    quilt = S.fabric("quilt", S.hex_lin("#e07b4f"), bump=0.3)
    quilt2 = S.fabric("quilt2", S.hex_lin("#4f7fbf"), bump=0.3)
    x0, x1, y0, y1 = -0.3, 1.9, 0.75, 1.65
    for x in (x0, x1):
        for y in (y0, y1):
            S.box(f"post_{x}_{y}", (0.07, 0.07, 1.72), (x, y, 0.86), pine, bevel=0.006)
    for zt, mz in ((1.2, 1.13), (0.36, 0.29)):
        for y in (y0, y1):
            S.box(f"rail_{zt}_{y}", (x1 - x0, 0.05, 0.14), ((x0 + x1) / 2, y, zt - 0.07), pine, bevel=0.004)
        for x in (x0, x1):
            S.box(f"end_{zt}_{x}", (0.05, y1 - y0, 0.14), (x, (y0 + y1) / 2, zt - 0.07), pine, bevel=0.004)
        S.box(f"mattress_{zt}", (x1 - x0 - 0.06, y1 - y0 - 0.06, 0.14), ((x0 + x1) / 2, (y0 + y1) / 2, mz), sheet, bevel=0.03)
    for x in (x0, x1):
        S.box(f"head_{x}", (0.04, y1 - y0, 0.38), (x, (y0 + y1) / 2, 1.42), pine, bevel=0.005)
        S.box(f"foot_{x}", (0.04, y1 - y0, 0.3), (x, (y0 + y1) / 2, 0.55), pine, bevel=0.005)
    for a, b in ((x0, 0.5), (1.1, x1)):
        for z in (1.3, 1.42):
            S.box(f"guard_{a}_{z}", (b - a, 0.035, 0.05), ((a + b) / 2, y0, z), pine, bevel=0.004)
    for z in (1.3, 1.42):
        S.box(f"guard_back_{z}", (x1 - x0, 0.035, 0.05), ((x0 + x1) / 2, y1, z), pine, bevel=0.004)
    S.box("quilt_top", (0.72, 0.92, 0.035), (1.5, 1.2, 1.215), quilt, bevel=0.012)
    S.box("quilt_low", (1.3, 0.92, 0.035), (1.15, 1.2, 0.375), quilt2, bevel=0.012)
    for z in (1.24, 0.4):
        K.ball(f"pillow_{z}", (120, 250, 55), (-0.12 / S.MM, 1.2 / S.MM, z / S.MM), sheet)
    for y in (1.0, 1.4):
        S.box(f"ladder_{y}", (0.05, 0.04, 1.45), (x1 + 0.06, y, 0.725), pine, bevel=0.004)
    for i in range(5):
        S.box(f"rung_{i}", (0.035, 0.42, 0.03), (x1 + 0.06, 1.2, 0.3 + i * 0.24), pine, bevel=0.004)
    teddy((0.3 / S.MM, 1.25 / S.MM, 0.36 / S.MM), rot=-10.0, size=0.9)
    rug((1.8, 1.2), (1.8, -0.6), (0.78, 0.74, 0.66, 1), bump=0.6)
    K.ball("ball", (110, 110, 110), (2.3 / S.MM, -0.9 / S.MM, 110), K.mat("ball", "#d6402f", rough=0.35, coat=0.3))
    p = K.Pieces()
    g = K.Grid(p, at=(0.0, 0.0, 0.0), name="bunk_climb")
    g.deck(-1, 0, 0).deck(-2, 0, 0)
    k = 0
    for row in range(5):
        h = 0 if row % 2 == 0 else 180
        start = 0 if h == 0 else 5
        i, j, k = g.run(start, row, k, h, 6)
        g.deck(i, j, k)
        if row < 4:
            g.deck(i, j + 1, k)
    g.plan()
    g.build()
    top = K.Grid(p, at=(0.0, 0.0, 1.2), name="bunk_top")
    top.area(4, 6, 5, 6, 0)
    top.build()
    K.vehicle("forklift", top.world(5, 6, 0), 0.0)
    K.vehicle("dump", g.world(6, 2, 18), 90.0)
    K.vehicle("loader", g.world(-2, 0, 0), 0.0)
    K.lights(sky=1.2, sun_dir=(0.9, -0.3, 0.45), sun_energy=4.0, fill=[((0.6, -1.4, 2.4), (3.0, 2.0), 170.0, (1.0, 0.97, 0.94))])
    K.camera((0.62, 0.55, 0.66), -64.0, 17.0, 3.7, 32.0, 2.8)


def lego():
    floor(m=oak_floor(light="#d4b48a", dark="#ae8c62"))
    wall = K.mat("play_wall", "#efe6d2", rough=0.92)
    frame = K.mat("play_frame", "#ffffff", rough=0.4)
    K.wall_with_windows("north", "x", 1.5, (-4.0, 4.0), 2.8, 0.2, wall, [(1.6, 3.2, 0.6, 2.4)], frame)
    K.wall_with_windows("west", "y", -2.0, (-4.0, 1.5), 2.8, 0.2, wall, [], frame)
    shelf = K.mat("shelf", "#f7f7f5", rough=0.6)
    S.box("shelf_unit", (1.4, 0.35, 1.1), (-0.6, 1.2, 0.55), shelf, bevel=0.006)
    for n, (x, c) in enumerate(((-1.05, "#d6402f"), (-0.6, "#2a64c5"), (-0.15, "#f2b705"))):
        S.box(f"bin_{n}", (0.36, 0.3, 0.26), (x, 1.15, 0.2), K.mat(f"bin_{n}", c, rough=0.4), bevel=0.02)
        S.box(f"bin_top_{n}", (0.36, 0.3, 0.26), (x, 1.15, 0.72), K.mat(f"bin_top_{n}", c, rough=0.4), bevel=0.02)
    rug((2.8, 2.0), (0.2, -0.1), (0.36, 0.52, 0.64, 1), bump=0.45)
    p = K.Pieces()
    g = K.Grid(p, at=(-0.35, -0.25, 0.006), name="lego")
    g.area(0, 5, 0, 3, 3)
    g.run(-3, 1, 0, 0, 3)
    g.plan()
    g.build()
    toys = K.Toys()
    m0 = K.Matrix.Translation(g.world(0, 0, 3))
    grey, green, road = "#a0a5a9", "#4b9f4a", "#3c3f44"
    for i in range(6):
        for j in range(4):
            c = road if j == 1 else (green if (i, j) in ((1, 0), (4, 0)) else grey)
            toys.plate(m0, i * 160.0, j * 160.0, 0.0, 20, 20, c, studs=c != road)
            if j == 1:
                for d in range(3):
                    toys.plate(m0, i * 160.0 - 50.0 + d * 50.0, 160.0, 3.2, 3, 1, "#f4f4f4", studs=False)
    blds = (((0, 0), 10, 8, 6, "#c4281c", "#79c1e8", "#3c3f44"), ((2, 0), 8, 8, 5, "#f2cd37", "#79c1e8", "#c4281c"),
            ((3, 0), 12, 10, 8, "#f4f4f4", "#79c1e8", "#2a64c5"), ((5, 0), 10, 10, 7, "#2a64c5", "#79c1e8", "#f4f4f4"),
            ((0, 2), 12, 12, 24, "#dcc58f", "#79c1e8", "#6b5a3e"), ((1, 2), 10, 10, 18, "#f4f4f4", "#79c1e8", "#a0a5a9"),
            ((2, 2), 14, 12, 30, "#8a9096", "#9fd3ef", "#3c3f44"), ((3, 2), 10, 10, 14, "#c4281c", "#79c1e8", "#3c3f44"),
            ((4, 2), 12, 12, 22, "#1f3a6e", "#9fd3ef", "#a0a5a9"), ((5, 2), 10, 10, 10, "#f2cd37", "#79c1e8", "#3c3f44"),
            ((0, 3), 12, 12, 16, "#f4f4f4", "#79c1e8", "#c4281c"), ((1, 3), 10, 12, 26, "#dcc58f", "#79c1e8", "#3c3f44"),
            ((2, 3), 12, 12, 20, "#4b9f4a", "#79c1e8", "#f4f4f4"), ((3, 3), 16, 14, 34, "#a0a5a9", "#9fd3ef", "#3c3f44"),
            ((4, 3), 10, 10, 12, "#e07b4f", "#79c1e8", "#3c3f44"), ((5, 3), 12, 12, 28, "#f4f4f4", "#9fd3ef", "#2a64c5"))
    for n, ((i, j), nx, ny, ly, wall_c, glass_c, roof_c) in enumerate(blds):
        toys.building(m0, i * 160.0, j * 160.0, 3.2, nx, ny, ly, wall_c, glass_c, roof_c, seed=n)
    for n, (x, y) in enumerate(((120, -30), (180, 40), (630, -40), (690, 30), (140, 60))):
        toys.brick(m0, x, y, 3.2, 1, 1, "#6b4a2b", plates=9)
        K.ball(f"tree_{n}", (22, 22, 26), (0, 0, 0), toys.plastic("#2e7d32"))
        bpy.data.objects[f"tree_{n}"].matrix_world = m0 @ K.Matrix.Translation(((x) * S.MM, y * S.MM, 48 * S.MM))
    for n, (x, c) in enumerate(((200.0, "#c4281c"), (470.0, "#2a64c5"), (760.0, "#f2cd37"))):
        y = 160.0 + (-35.0 if n % 2 else 35.0)
        toys.brick(m0, x, y, 6.4, 4, 2, c, plates=1)
        toys.brick(m0, x - 4, y, 9.6, 2, 2, "#9fd3ef", plates=3, clear=True)
        for dx in (-11, 11):
            for dy in (-9, 9):
                K.cyl(f"wheel_{n}_{dx}_{dy}", 5.5, 4, (0, 0, 0), toys.plastic("#151515"), segs=20)
                w = bpy.data.objects[f"wheel_{n}_{dx}_{dy}"]
                w.matrix_world = m0 @ K.Matrix.Translation(((x + dx) * S.MM, (y + dy) * S.MM, 9.5 * S.MM)) @ K.Matrix.Rotation(math.pi / 2, 4, "X")
    K.vehicle("dump", g.world(0, 1, 3, dz=3.2), 0.0)
    K.vehicle("forklift", g.world(4, 1, 3, dz=3.2), 180.0)
    K.vehicle("loader", g.world(-4, 1, 0, dz=-3.0), 0.0)
    K.lights(sky=1.2, sun_dir=(0.4, 0.85, 0.5), sun_energy=4.5, fill=[((0.0, -1.3, 2.4), (3.0, 2.0), 170.0, (1.0, 0.97, 0.94))])
    K.camera((-0.02, -0.04, 0.24), -124.0, 20.0, 2.45, 45.0, 2.4)


def duplo():
    floor(m=S.floor_material())
    wall = K.mat("nursery_wall", "#f3dcd2", rough=0.92)
    frame = K.mat("nursery_frame", "#ffffff", rough=0.4)
    K.wall_with_windows("north", "x", 1.4, (-4.0, 4.0), 2.7, 0.2, wall, [(-1.6, -0.2, 0.7, 2.3)], frame)
    K.wall_with_windows("west", "y", -2.0, (-4.0, 1.4), 2.7, 0.2, wall, [], frame)
    rug((3.2, 2.4), (0.15, -0.1), (0.86, 0.84, 0.78, 1), bump=0.8)
    p = K.Pieces()
    g = K.Grid(p, at=(-0.45, -0.3, 0.006), name="airport")
    g.area(0, 6, 0, 4, 2)
    g.run(-2, 2, 0, 0, 2)
    g.plan()
    g.build()
    toys = K.Toys()
    m0 = K.Matrix.Translation(g.world(0, 0, 2))
    for i in range(7):
        for j in range(5):
            if j <= 1:
                toys.plate(m0, i * 160.0, j * 160.0, 0.0, 10, 10, "#7d8186", pitch=16.0, studs=False)
            else:
                toys.plate(m0, i * 160.0, j * 160.0, 0.0, 10, 10, "#b9bdc1" if j == 2 else "#5aa84c", pitch=16.0)
    for d in range(9):
        toys.plate(m0, 40.0 + d * 120.0, 80.0, 6.4, 4, 1, "#f4f4f4", pitch=16.0, studs=False)
    for d in range(4):
        toys.plate(m0, -40.0, 20.0 + d * 40.0, 6.4, 1, 2, "#f4f4f4", pitch=16.0, studs=False)
    toys.building(m0, 2 * 160.0, 3.5 * 160.0, 6.4, 16, 8, 4, "#f4f4f4", "#79c1e8", "#e3342f", pitch=16.0, seed=3)
    z = 6.4
    for L in range(6):
        toys.brick(m0, 5 * 160.0, 3.5 * 160.0, z + L * 19.2, 4, 4, "#f2cd37" if L % 2 else "#f4f4f4", pitch=16.0)
    z += 6 * 19.2
    for L in range(2):
        toys.brick(m0, 5 * 160.0, 3.5 * 160.0, z + L * 19.2, 4, 4, "#9fd3ef", pitch=16.0, clear=True)
    toys.brick(m0, 5 * 160.0, 3.5 * 160.0, z + 2 * 19.2, 6, 6, "#e3342f", plates=1, pitch=16.0)
    toys.building(m0, 0.2 * 160.0, 3.5 * 160.0, 6.4, 8, 10, 5, "#2a64c5", "#f2cd37", "#f4f4f4", pitch=16.0, seed=5)
    white, red, blue = toys.plastic("#f4f4f4"), toys.plastic("#e3342f"), toys.plastic("#2a64c5")
    px, py, pz = 3.2 * 160.0, 80.0, 6.4
    parts = []
    parts.append(K.ball("plane_body", (150, 34, 34), (0, 0, 62), white))
    parts.append(K.ball("plane_nose", (30, 30, 30), (135, 0, 62), red))
    parts.append(K.ball("plane_window", (40, 30, 16), (95, 0, 86), toys.plastic("#79c1e8", clear=True)))
    parts.append(K.box("plane_wing", (60, 300, 12), (10, 0, 52), red, bevel=4))
    parts.append(K.box("plane_fin", (50, 8, 70), (-125, 0, 110), blue, bevel=3))
    parts.append(K.box("plane_tail", (36, 120, 8), (-125, 0, 78), red, bevel=3))
    for n, (wx, wy) in enumerate(((95, 0), (-20, 40), (-20, -40))):
        w = K.cyl(f"plane_wheel_{n}", 14, 12, (wx, wy, 14), toys.plastic("#151515"), segs=24)
        w.rotation_euler.x = math.pi / 2
        parts.append(w)
        parts.append(K.box(f"plane_strut_{n}", (8, 8, 24), (wx, wy, 32), white))
    root = S.empty("plane_root")
    root.rotation_mode = "XYZ"
    for o in parts:
        o.parent = root
    root.matrix_world = m0 @ K.Matrix.Translation((px * S.MM, py * S.MM, pz * S.MM)) @ K.rotz(-12.0)
    toys.brick(m0, 1.5 * 160.0, 2 * 160.0, 6.4, 4, 2, "#e3342f", pitch=16.0)
    K.cyl("fuel_tank", 22, 70, (0, 0, 0), white, segs=32)
    tank = bpy.data.objects["fuel_tank"]
    tank.matrix_world = m0 @ K.Matrix.Translation((1.5 * 160.0 * S.MM - 0.008, 2 * 160.0 * S.MM, (6.4 + 19.2 + 22) * S.MM)) @ K.Matrix.Rotation(math.pi / 2, 4, "Y")
    toys.brick(m0, 1.5 * 160.0 + 40, 2 * 160.0, 6.4 + 19.2, 1, 2, "#79c1e8", pitch=16.0)
    duck((0.78 / S.MM, -0.52 / S.MM, 0.006 / S.MM), size=2.0, rot=150.0)
    teddy((-0.75 / S.MM, 0.6 / S.MM, 0.006 / S.MM), rot=-35.0, size=1.6)
    for n, (x, y, z, c) in enumerate(((-0.7, -0.65, 0.0, "#d6402f"), (-0.62, -0.62, 0.0, "#2a64c5"), (-0.66, -0.64, 0.06, "#f2b705"))):
        S.box(f"block_{n}", (0.06, 0.06, 0.06), (x, y, z + 0.036), S.MATS.wood(f"block_{n}", S.hex_lin(c), S.hex_lin(c), 40.0, rough=0.5), bevel=0.004)
    K.ball("beach_ball", (120, 120, 120), (1.35 / S.MM, 0.75 / S.MM, 126), K.mat("bball", "#2a9fd6", rough=0.3, coat=0.4))
    K.vehicle("dump", g.world(-3, 2, 0, dz=-3.0), 0.0)
    K.vehicle("forklift", g.world(3, 2, 2, dz=6.4), 0.0)
    K.lights(sky=1.25, sun_dir=(-0.3, 0.85, 0.5), sun_energy=4.5, fill=[((0.0, -1.3, 2.4), (3.0, 2.0), 170.0, (1.0, 0.97, 0.94))])
    K.camera((0.02, 0.02, 0.12), -100.0, 24.0, 2.05, 42.0, 2.2)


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
    cloth = S.fabric("banner", S.hex_lin("#e9e4dc"), bump=0.1)
    for n, (x, y, k) in enumerate(((-160.0, 0.0, 26), (-6 * 160.0 + 60, 2 * 160.0 + 60, 4), (6 * 160.0 - 60, 2 * 160.0 + 60, 4))):
        pole = K.cyl(f"flag_pole_{n}", 2.0, 120, (0, 0, 0), brass, segs=12)
        pole.matrix_world = g.m0 @ K.Matrix.Translation((x * S.MM, y * S.MM, (K.surf(k) + 60) * S.MM))
        flag = K.box(f"flag_{n}", (60, 1.0, 34), (0, 0, 0), cloth)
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
    K.lights(sky=0.7, sun_dir=(-0.5, 0.85, 0.22), sun_energy=4.0, sun_color=(1.0, 0.78, 0.55),
             fill=[((0.0, -1.0, 2.6), (3.0, 2.0), 110.0, (1.0, 0.93, 0.85))])
    K.camera((0.3, 0.1, 1.0), -97.0, 17.0, 3.8, 35.0, 3.2)


def plate_of(name, at, r=110.0):
    K.cyl(name, r, 10, (at[0], at[1], at[2] + 5), K.mat("china", "#f4f2ee", rough=0.25), r2=r * 0.8, bevel=2)


def kitchen():
    stone = K.mat("tile_floor", "#cfcac2", rough=0.55)
    floor(m=stone)
    wall = K.mat("kitchen_wall", "#f1efea", rough=0.92)
    frame = K.mat("kitchen_frame", "#2a2a2a", rough=0.4)
    K.wall_with_windows("north", "x", 2.1, (-4.0, 4.0), 2.8, 0.2, wall, [(-0.9, 0.9, 1.05, 2.3)], frame)
    K.wall_with_windows("west", "y", -2.6, (-4.0, 2.1), 2.8, 0.2, wall, [], frame)
    cab = K.mat("cabinet", "#5c6f62", rough=0.5)
    top_m = K.mat("quartz", "#f2f0eb", rough=0.18, coat=0.2)
    S.box("back_run", (4.2, 0.62, 0.88), (0.0, 1.69, 0.44), cab, bevel=0.006)
    S.box("back_top", (4.24, 0.66, 0.04), (0.0, 1.68, 0.9), top_m, bevel=0.004)
    for x in (-1.6, 1.6):
        S.box(f"upper_{x}", (1.2, 0.36, 0.75), (x, 1.85, 1.85), cab, bevel=0.006)
    S.box("fridge", (0.9, 0.7, 2.0), (2.6, 1.6, 1.0), K.mat("steel_fridge", "#c9ccd0", rough=0.25, metal=1.0), bevel=0.01)
    S.box("island_body", (1.86, 0.9, 0.84), (0.0, 0.0, 0.42), cab, bevel=0.006)
    S.box("island_top", (1.92, 0.96, 0.04), (0.0, 0.0, 0.86), top_m, bevel=0.004)
    shade = K.mat("pendant_kitchen", "#1d1d1d", rough=0.4)
    bulb = S.MATS.emissive("bulb_kitchen", (1.0, 0.85, 0.65, 1), 15.0)
    for x in (-0.6, 0.0, 0.6):
        K.cyl(f"pendant_{x}", 110, 160, (x / S.MM, 0, 1900), shade, r2=40)
        K.cyl(f"cord_{x}", 3, 800, (x / S.MM, 0, 2380), shade)
        K.ball(f"bulb_{x}", (35, 35, 35), (x / S.MM, 0, 1830), bulb)
    p = K.Pieces()
    sx, sy = -0.88, -0.4
    g = K.Grid(p, at=(sx, sy, 0.0), name="kitchen")
    g.deck(-1, -1, 0).deck(-2, -1, 0)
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
    K.cyl("bowl", 120, 70, (-300, 170, zt + 35), K.mat("bowl", "#f4f2ee", rough=0.25), r2=70, bevel=3)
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
    K.vehicle("dump", g.world(12, -1, 12), 90.0)
    K.vehicle("loader", g.world(12, 6, 18), 180.0)
    K.lights(sky=1.3, sun_dir=(-0.2, 0.9, 0.5), sun_energy=4.5, fill=[((0.4, -1.3, 2.5), (3.0, 2.0), 170.0, (1.0, 0.97, 0.94))])
    K.camera((0.3, 0.0, 0.5), -55.0, 26.0, 3.8, 35.0, 2.8)


SCENES = {"spiral": spiral, "layers": layers, "bunks": bunks, "lego": lego, "duplo": duplo, "lotr": lotr, "kitchen": kitchen}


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
