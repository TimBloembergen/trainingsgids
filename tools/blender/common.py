"""Shared helpers for the Blender renders: load the CC0 realistic male body and place a camera."""
import bpy, math, os
from mathutils import Vector
# Human Base Meshes bundle v1.1.0 (CC0, Blender Foundation), see tools/blender/README.md
SRC = os.environ.get("HBM_BLEND", os.path.join(os.path.dirname(os.path.abspath(__file__)), "cache",
                     "human-base-meshes-bundle-v1.1.0", "human_base_meshes_bundle.blend"))

def load_body():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(SRC, link=False) as (src, dst):
        dst.objects = [n for n in src.objects if n.startswith("GEO-body_male_realistic")]
    sc = bpy.context.scene
    for o in dst.objects:
        sc.collection.objects.link(o)
    body = bpy.data.objects["GEO-body_male_realistic"]
    body.location = (0, 0, 0)
    # bake the 'symmetry' shape key (value 1) into the mesh
    kb = body.data.shape_keys.key_blocks["symmetry"]
    for v, k in zip(body.data.vertices, kb.data):
        v.co = k.co.copy()
    body.shape_key_clear()
    # put the rotation into the mesh so object space = world space
    bpy.ops.object.select_all(action="DESELECT")
    body.select_set(True)
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.context.view_layer.update()
    return body

def cam_at(loc, target, ortho=None, lens=50):
    sc = bpy.context.scene
    d = bpy.data.cameras.new("cam")
    if ortho:
        d.type = "ORTHO"; d.ortho_scale = ortho
    d.lens = lens
    c = bpy.data.objects.new("cam", d)
    sc.collection.objects.link(c)
    c.location = loc
    c.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    sc.camera = c
    return c
