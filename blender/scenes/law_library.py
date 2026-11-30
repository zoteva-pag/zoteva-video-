"""Procedural law library: a corridor of shelves holding hundreds of bound volumes
(navy/oxblood leather, gold bands). Camera dollies slowly down the aisle with shallow
depth of field — the 'weight of the archive' establishing shot.

All books are built into ONE mesh (bmesh-free from_pydata) for fast scene build.
Params: width, height, fps, frames, samples, aisle_len, dolly (metres), seed, palette
"""
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import bpy  # type: ignore  # noqa: E402
import lib  # noqa: E402

P = lib.params({"width": 1920, "height": 1080, "fps": 30, "frames": 120, "samples": 40, "aisle_len": 14.0,
                "dolly": 3.2, "seed": 7, "background": "#0B1430", "out": "out",
                "palette": ["#13234A", "#1A2C59", "#203566", "#4A1520", "#2B1A12", "#0F2A3F"]})
sc = lib.reset()
lib.setup_render(sc, P, P["out"])
lib.world(sc, P["background"], 0.22 if sc.render.engine != "CYCLES" else 0.25)
rnd = random.Random(P["seed"])

leathers = [lib.material(f"Leather{i}", c, roughness=0.55, coat=0.2) for i, c in enumerate(P["palette"])]
gold = lib.gold("GoldLeaf", "#D9B779", 0.3)
wood = lib.material("Wood", "#2A1C14", roughness=0.45, coat=0.3)
floor_m = lib.material("Floor", "#14100D", roughness=0.25, coat=0.6)


def add_box(verts, faces, x0, x1, y0, y1, z0, z1):
    b = len(verts)
    verts += [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    faces += [(b, b + 1, b + 2, b + 3), (b + 4, b + 7, b + 6, b + 5), (b, b + 4, b + 5, b + 1),
              (b + 1, b + 5, b + 6, b + 2), (b + 2, b + 6, b + 7, b + 3), (b + 3, b + 7, b + 4, b)]


L = P["aisle_len"]
shelf_levels = [0.35, 1.05, 1.75, 2.45, 3.15]
for side in (-1, 1):
    xface = side * 1.25  # aisle half-width
    # shelving carcass
    sv, sf = [], []
    for z in shelf_levels:
        add_box(sv, sf, min(xface, xface + side * 0.42), max(xface, xface + side * 0.42), -1, L, z - 0.04, z)
    add_box(sv, sf, min(xface + side * 0.42, xface + side * 0.46), max(xface + side * 0.42, xface + side * 0.46), -1, L, 0, 3.9)
    lib.mesh_obj(f"Shelves{side}", sv, sf, wood)
    # books, one mesh per material for speed, gold bands separate
    per_mat = {i: ([], []) for i in range(len(leathers))}
    gv, gf = [], []
    for z in shelf_levels[:-1]:
        y = -0.9
        while y < L - 0.2:
            th = rnd.uniform(0.045, 0.085)
            h = rnd.uniform(0.48, 0.62)
            d = rnd.uniform(0.28, 0.36)
            mi = rnd.randrange(len(leathers))
            x0 = xface + side * 0.02
            x1 = xface + side * (0.02 + d)
            add_box(*per_mat[mi], min(x0, x1), max(x0, x1), y, y + th, z, z + h)
            for band in (0.12, h - 0.12):  # gold bands on the spine face
                xs = xface + side * 0.012
                add_box(gv, gf, min(xs, x0), max(xs, x0), y + 0.004, y + th - 0.004, z + band, z + band + 0.012)
            y += th + rnd.uniform(0.002, 0.01)
            if rnd.random() < 0.025:
                y += rnd.uniform(0.1, 0.3)  # occasional gap = realism
    for mi, (v, f) in per_mat.items():
        if v:
            ob = lib.mesh_obj(f"Books{side}_{mi}", v, f, leathers[mi])
            lib.bevel(ob, 0.004, 2)
    lib.mesh_obj(f"Gold{side}", gv, gf, gold)

fv, ff = [], []
add_box(fv, ff, -4, 4, -3, L + 2, -0.02, 0)
lib.mesh_obj("Floor", fv, ff, floor_m)

# warm pools of light along the aisle + cool fill from the far end
for k in range(5):
    y = 1.0 + k * (L / 5)
    lib.area_light(f"Pool{k}", (0, y, 4.2), (0, y + 0.2, 0), 160, "#FFC98F", 1.2)
lib.area_light("FarFill", (0, L + 1.5, 2), (0, 0, 1.6), 260, "#6F8BD6", 3)
lib.area_light("FrontFill", (0, -3, 2.2), (0, 4, 1.6), 120, "#FFE9CC", 4)

target = lib.empty("Focus", (0, 4.0, 1.6))
cam = lib.camera(sc, lens=32, dof_target=target, fstop=2.0)
F = P["frames"]
for f, (y, z, tz) in ((1, (-1.6, 1.45, 1.6)), (F, (-1.6 + P["dolly"], 1.62, 1.7))):
    cam.location = (0.05, y, z)
    lib.key(cam, "location", f, cam.location)
    target.location = (0, y + 4.5, tz)
    lib.key(target, "location", f, target.location)
lib.track_to(cam, target)
lib.finish(sc, P, P["out"])
