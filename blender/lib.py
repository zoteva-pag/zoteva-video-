"""Shared helpers for headless Blender scene builders (Blender 4.0 – 5.x).

Run scenes through scripts/blender_render.py, which calls:
  blender -b --factory-startup -P blender/scenes/<scene>.py -- params.json
Every scene reads a JSON params file, builds the scene procedurally, renders a PNG
sequence (RGBA when transparent) named frame_####.png, and optionally saves the .blend.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import bpy  # type: ignore
from mathutils import Vector  # type: ignore


# ------------------------------------------------------------------ params
def params(defaults: dict) -> dict:
    p = dict(defaults)
    if "--" in sys.argv:
        args = sys.argv[sys.argv.index("--") + 1:]
        if args:
            p.update(json.loads(Path(args[0]).read_text(encoding="utf-8")))
    return p


# ------------------------------------------------------------------ scene
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    return sc


def hex_lin(h: str, a: float = 1.0):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return (*lin, a)


def engine_id(pref: str) -> str:
    items = {e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
    if pref.upper().startswith("EEVEE"):
        for cand in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
            if cand in items:
                return cand
    return "CYCLES"


def setup_render(sc, p: dict, out_dir: str):
    r = sc.render
    r.engine = engine_id(p.get("engine", "CYCLES"))
    r.resolution_x, r.resolution_y = p["width"], p["height"]
    r.resolution_percentage = int(p.get("resolution_percentage", 100))
    r.fps = p.get("fps", 30)
    sc.frame_start, sc.frame_end = 1, int(p["frames"])
    r.film_transparent = bool(p.get("transparent", False))
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGBA" if r.film_transparent else "RGB"
    r.image_settings.color_depth = "8"
    r.filepath = str(Path(out_dir) / "frame_####")
    r.use_motion_blur = bool(p.get("motion_blur", True))
    if r.engine != "CYCLES":
        try:
            sc.eevee.taa_render_samples = int(p.get("eevee_samples", 32))
        except Exception:
            pass
    if r.engine == "CYCLES":
        cy = sc.cycles
        cy.samples = int(p.get("samples", 64))
        cy.use_adaptive_sampling = True
        cy.adaptive_threshold = float(p.get("noise_threshold", 0.02))
        try:
            cy.denoiser = "OPENIMAGEDENOISE"
            has_oidn = getattr(bpy.app.build_options, "openimagedenoise", True)
        except TypeError:
            has_oidn = False
        if has_oidn:
            cy.use_denoising = True
        else:
            # Some distro builds (e.g. Ubuntu apt) ship without OIDN: compensate with more samples
            # and let blender_render.py apply a temporal-safe ffmpeg denoise on the sequence.
            cy.use_denoising = False
            cy.samples = int(cy.samples * float(p.get("no_denoise_sample_mult", 2.5)))
            print("[blender] OpenImageDenoise not in this build -> denoising disabled, samples raised to", cy.samples)
        cy.max_bounces = 6
        cy.caustics_reflective = False
        cy.caustics_refractive = False
        dev = p.get("device", "AUTO")
        if dev in ("AUTO", "GPU"):
            try:
                prefs = bpy.context.preferences.addons["cycles"].preferences
                for backend in ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"):
                    try:
                        prefs.compute_device_type = backend
                        prefs.get_devices()
                        if any(d.type != "CPU" for d in prefs.devices):
                            for d in prefs.devices:
                                d.use = True
                            cy.device = "GPU"
                            print(f"[blender] GPU rendering via {backend}")
                            break
                    except Exception:
                        continue
            except Exception:
                pass
    try:
        sc.view_settings.view_transform = "AgX"
        sc.view_settings.look = p.get("look", "AgX - Medium High Contrast")
    except Exception:
        sc.view_settings.view_transform = "Filmic"
    return r


def world(sc, color="#0E1A33", strength=1.0):
    w = bpy.data.worlds.new("World")
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = hex_lin(color)
    bg.inputs[1].default_value = strength
    return w


# ------------------------------------------------------------------ materials
def _set(bsdf, names, value):
    for n in names if isinstance(names, (list, tuple)) else [names]:
        if n in bsdf.inputs:
            bsdf.inputs[n].default_value = value
            return


def material(name, color="#FFFFFF", metallic=0.0, roughness=0.5, emission=None, emission_strength=0.0, coat=0.0, specular=0.5):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    _set(bsdf, "Base Color", hex_lin(color))
    _set(bsdf, "Metallic", metallic)
    _set(bsdf, "Roughness", roughness)
    _set(bsdf, ["Specular IOR Level", "Specular"], specular)
    _set(bsdf, ["Coat Weight", "Clearcoat"], coat)
    if emission:
        _set(bsdf, ["Emission Color", "Emission"], hex_lin(emission))
        _set(bsdf, "Emission Strength", emission_strength)
    return m


def gold(name="Gold", tint="#D9B779", rough=0.28):
    return material(name, tint, metallic=1.0, roughness=rough)


# ------------------------------------------------------------------ objects
def link(obj):
    bpy.context.scene.collection.objects.link(obj)
    return obj


def mesh_obj(name, verts, faces, mat=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    ob = link(bpy.data.objects.new(name, me))
    if mat:
        ob.data.materials.append(mat)
    return ob


def bevel(ob, width=0.01, segments=3):
    mod = ob.modifiers.new("Bevel", "BEVEL")
    mod.width = width
    mod.segments = segments
    mod.limit_method = "ANGLE"
    return mod


def smooth(ob):
    for poly in ob.data.polygons:
        poly.use_smooth = True


def cylinder(name, r, depth, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, verts=64):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=loc, rotation=rot)
    ob = bpy.context.active_object
    ob.name = name
    if mat:
        ob.data.materials.append(mat)
    smooth(ob)
    return ob


def box(name, size, loc=(0, 0, 0), mat=None, bev=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    ob = bpy.context.active_object
    ob.name = name
    ob.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if mat:
        ob.data.materials.append(mat)
    if bev:
        bevel(ob, bev)
    return ob


def area_light(name, loc, target, power, color="#FFFFFF", size=2.0):
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = power
    ld.color = hex_lin(color)[:3]
    ld.size = size
    ob = link(bpy.data.objects.new(name, ld))
    ob.location = loc
    look_at(ob, target)
    return ob


def look_at(ob, target):
    d = Vector(target) - ob.location
    ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def camera(sc, lens=50, dof_target=None, fstop=2.8, sensor=36):
    cd = bpy.data.cameras.new("Camera")
    cd.lens = lens
    cd.sensor_width = sensor
    ob = link(bpy.data.objects.new("Camera", cd))
    sc.camera = ob
    if dof_target is not None:
        cd.dof.use_dof = True
        cd.dof.focus_object = dof_target
        cd.dof.aperture_fstop = fstop
    return ob


def empty(name, loc=(0, 0, 0)):
    ob = link(bpy.data.objects.new(name, None))
    ob.location = loc
    return ob


def track_to(ob, target):
    c = ob.constraints.new("TRACK_TO")
    c.target = target
    c.track_axis = "TRACK_NEGATIVE_Z"
    c.up_axis = "UP_Y"
    return c


def key(ob, path, frame, value, interp="BEZIER", easing="EASE_IN_OUT"):
    setattr(ob, path, value) if not isinstance(value, (list, tuple)) else setattr(ob, path, value)
    ob.keyframe_insert(data_path=path, frame=frame)
    ad = ob.animation_data
    if ad and ad.action:
        fcs = getattr(ad.action, "fcurves", None)
        if fcs is None:  # Blender 5 layered actions
            try:
                fcs = [fc for layer in ad.action.layers for strip in layer.strips for cb in strip.channelbags for fc in cb.fcurves]
            except Exception:
                fcs = []
        for fc in fcs:
            for kp in fc.keyframe_points:
                kp.interpolation = interp
                kp.easing = easing


def ease(t):
    return t * t * (3 - 2 * t)


def finish(sc, p, out_dir):
    if p.get("save_blend"):
        bpy.ops.wm.save_as_mainfile(filepath=str(Path(out_dir) / "scene.blend"))
    if p.get("still_frame"):
        sc.frame_set(int(p["still_frame"]))
        sc.render.filepath = str(Path(out_dir) / f"still_{int(p['still_frame']):04d}.png")
        bpy.ops.render.render(write_still=True)
        return
    bpy.ops.render.render(animation=True)
