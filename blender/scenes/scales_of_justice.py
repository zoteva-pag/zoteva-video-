"""Procedural scales of justice: an imbalanced balance settles level (metaphor: a fair,
considered decision). Gold metal on a deep navy seamless stage, slow camera orbit.

Params: width, height, fps, frames, samples, transparent, settle_frame, orbit_deg,
        metal (hex), background (hex), rim (hex)
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import bpy  # type: ignore  # noqa: E402
import lib  # noqa: E402

P = lib.params({"width": 1920, "height": 1080, "fps": 30, "frames": 120, "samples": 48, "transparent": False,
                "settle_frame": 80, "orbit_deg": 22, "metal": "#D9B779", "background": "#0E1A33", "rim": "#6F8BD6",
                "out": "out"})
sc = lib.reset()
lib.setup_render(sc, P, P["out"])
lib.world(sc, P["background"], 1.1 if sc.render.engine != "CYCLES" else 0.35)

gold = lib.gold("Gold", P["metal"], 0.24)
gold_dark = lib.gold("GoldDark", "#8A6A2C", 0.38)
stage = lib.material("Stage", P["background"], roughness=0.65, specular=0.3)

# seamless curved backdrop (cyclorama): flat floor that bends up into a wall
verts, faces = [(-14, -10, 0), (14, -10, 0)], []
N = 24
for i in range(N + 1):
    a = (i / N) * (math.pi / 2)
    verts += [(-14, 2 + 4 * math.sin(a), 4 - 4 * math.cos(a)), (14, 2 + 4 * math.sin(a), 4 - 4 * math.cos(a))]
for i in range(N + 1):
    faces.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
cyc = lib.mesh_obj("Cyclorama", verts, faces, stage)
lib.smooth(cyc)

# base + pillar
lib.cylinder("Base", 0.9, 0.12, (0, 0, 0.06), mat=gold_dark)
lib.cylinder("Base2", 0.62, 0.1, (0, 0, 0.17), mat=gold)
lib.cylinder("Pillar", 0.07, 2.6, (0, 0, 1.5), mat=gold)
lib.cylinder("Finial", 0.13, 0.12, (0, 0, 2.86), mat=gold_dark)
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.12, location=(0, 0, 3.0))
fin = bpy.context.active_object; fin.data.materials.append(gold); lib.smooth(fin)

# beam pivot
pivot = lib.empty("Pivot", (0, 0, 2.7))
beam = lib.cylinder("Beam", 0.045, 2.6, (0, 0, 0), rot=(0, math.pi / 2, 0), mat=gold)
beam.parent = pivot
for sx in (-1, 1):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.07, location=(sx * 1.3, 0, 0))
    k = bpy.context.active_object; k.data.materials.append(gold_dark); lib.smooth(k); k.parent = pivot

pans = []
for sx in (-1, 1):
    hang = lib.empty(f"Hang{sx}", (sx * 1.3, 0, 0))
    hang.parent = pivot
    holder = lib.empty(f"PanHolder{sx}", (0, 0, 0))
    holder.parent = hang
    for k in range(3):  # three chains
        ang = k * 2 * math.pi / 3
        x, y = 0.36 * math.cos(ang), 0.36 * math.sin(ang)
        L = math.sqrt(x * x + y * y + 1.25 ** 2)
        ch = lib.cylinder(f"Chain{sx}{k}", 0.008, L, (x / 2, y / 2, -1.25 / 2), mat=gold, verts=12)
        dirv = lib.Vector((x, y, -1.25)).normalized()
        ch.rotation_euler = dirv.to_track_quat("Z", "Y").to_euler()
        ch.parent = holder
    # pan = shallow dish (scaled sphere cap)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.46, location=(0, 0, -1.25), segments=64, ring_count=32)
    pan = bpy.context.active_object
    pan.scale = (1, 1, 0.28)
    pan.data.materials.append(gold)
    lib.smooth(pan)
    bis = pan.modifiers.new("cut", "BOOLEAN")
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, -1.25 + 0.5))
    cutter = bpy.context.active_object; cutter.hide_render = True; cutter.display_type = "WIRE"
    bis.object = cutter
    cutter.parent = holder
    pan.parent = holder
    sol = pan.modifiers.new("solid", "SOLIDIFY"); sol.thickness = 0.02
    pans.append(holder)

# animation: tilt -> settle with damped oscillation; pans stay vertical (counter-rotate)
F = P["frames"]; S = P["settle_frame"]
tilt0 = math.radians(14)
for f in range(1, F + 1):
    t = min(1.0, (f - 1) / max(S - 1, 1))
    ang = tilt0 * math.exp(-4.0 * t) * math.cos(2.6 * math.pi * t) if f < S else 0.0
    pivot.rotation_euler = (0, ang, 0)
    pivot.keyframe_insert("rotation_euler", frame=f)
    for h in pans:
        h.rotation_euler = (0, -ang, 0)
        h.keyframe_insert("rotation_euler", frame=f)

# camera orbit
target = lib.empty("Target", (0, 0, 1.55))
rig = lib.empty("Rig", (0, 0, 1.55))
cam = lib.camera(sc, lens=55, dof_target=target, fstop=4.0)
cam.location = (0, -10.5, 2.4)
cam.parent = rig
lib.track_to(cam, target)
for f, deg in ((1, -P["orbit_deg"] / 2), (F, P["orbit_deg"] / 2)):
    rig.rotation_euler = (0, 0, math.radians(deg))
    lib.key(rig, "rotation_euler", f, rig.rotation_euler)
for f, z in ((1, 2.1), (F, 2.7)):
    cam.location.z = z
    lib.key(cam, "location", f, cam.location)

# lights: warm key, cool rim pair, soft top fill
lib.area_light("Key", (-4, -5, 5), (0, 0, 1.8), 900, "#FFE2B8", 3)
lib.area_light("RimL", (-5, 4, 3), (0, 0, 1.8), 700, P["rim"], 2)
lib.area_light("RimR", (5, 4, 3.5), (0, 0, 1.8), 700, P["rim"], 2)
lib.area_light("Top", (0, -1, 7), (0, 0, 0), 300, "#FFFFFF", 5)
spot = lib.area_light("Floor", (0, -3, 0.4), (0, 4, 3), 220, "#203566", 6)  # backdrop glow

lib.finish(sc, P, P["out"])
