# -*- coding: utf-8 -*-
"""Общие функции для трёх сцен «Алмазы не вечны». Импортируется из
3d_reshetka.py / 3d_udar.py / 3d_pushka.py через sys.path (тот же каталог).
Каждая сцена строится кодом заново — .blend не хранится.
"""
import os
import sys
import argparse
import math

import bpy

INK = (24 / 255.0, 22 / 255.0, 20 / 255.0)
BORDO = (122 / 255.0, 28 / 255.0, 38 / 255.0)
FPS = 25
RES_X = 1920
RES_Y = 1080


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True, help="папка для PNG-кадров")
    p.add_argument("--proba", action="store_true", help="25 пробных кадров вместо полного рендера")
    return p.parse_args(argv)


def srgb_to_linear(c):
    if c <= 0.04045:
        return c / 12.92
    return ((c + 0.055) / 1.055) ** 2.4


def clean_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def setup_render(total_frames, fps=FPS, res_x=RES_X, res_y=RES_Y):
    scn = bpy.context.scene
    scn.frame_start = 1
    scn.frame_end = total_frames
    scn.render.fps = fps
    scn.render.resolution_x = res_x
    scn.render.resolution_y = res_y
    scn.render.resolution_percentage = 100
    scn.render.image_settings.file_format = "PNG"
    scn.render.image_settings.color_mode = "RGB"
    try:
        scn.render.engine = "BLENDER_EEVEE_NEXT"
    except TypeError:
        scn.render.engine = "BLENDER_EEVEE"
    # раннеры GitHub Actions — без GPU, EEVEE считает на CPU (Mesa llvmpipe):
    # экранный raytracing и высокая выборка там непозволительно медленные.
    try:
        scn.eevee.use_raytracing = False
    except AttributeError:
        pass
    try:
        scn.eevee.taa_render_samples = 24
    except AttributeError:
        pass
    scn.view_settings.view_transform = "Standard"
    return scn


def setup_world_ink():
    world = bpy.data.worlds.new("Chernila")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    r, g, b = (srgb_to_linear(c) for c in INK)
    bg.inputs[0].default_value = (r, g, b, 1.0)
    bg.inputs[1].default_value = 0.6
    return world


def add_vignette():
    """Лёгкая виньетка компоузингом: эллипс-маска -> blur -> multiply."""
    scn = bpy.context.scene
    scn.use_nodes = True
    tree = scn.node_tree
    tree.nodes.clear()
    rl = tree.nodes.new("CompositorNodeRLayers")
    comp = tree.nodes.new("CompositorNodeComposite")
    ellipse = tree.nodes.new("CompositorNodeEllipseMask")
    ellipse.x = 0.5
    ellipse.y = 0.5
    ellipse.width = 1.35
    ellipse.height = 1.35
    blur = tree.nodes.new("CompositorNodeBlur")
    blur.size_x = 180
    blur.size_y = 180
    black = tree.nodes.new("CompositorNodeRGB")
    black.outputs[0].default_value = (0.0, 0.0, 0.0, 1.0)
    mix = tree.nodes.new("CompositorNodeMixRGB")
    mix.blend_type = "MULTIPLY"
    tree.links.new(ellipse.outputs[0], blur.inputs[0])
    tree.links.new(rl.outputs["Image"], mix.inputs[1])
    tree.links.new(black.outputs[0], mix.inputs[2])
    tree.links.new(blur.outputs[0], mix.inputs[0])
    tree.links.new(mix.outputs[0], comp.inputs["Image"])


def add_lights():
    key_data = bpy.data.lights.new("KeyWarm", type="AREA")
    key_data.energy = 900
    key_data.color = (1.0, 0.82, 0.6)
    key_data.size = 2.0
    key = bpy.data.objects.new("KeyWarm", key_data)
    bpy.context.collection.objects.link(key)
    key.location = (4.0, -4.5, 5.0)
    key.rotation_euler = (math.radians(55), 0.0, math.radians(42))

    rim_data = bpy.data.lights.new("RimCool", type="AREA")
    rim_data.energy = 450
    rim_data.color = (0.62, 0.74, 1.0)
    rim_data.size = 2.5
    rim = bpy.data.objects.new("RimCool", rim_data)
    bpy.context.collection.objects.link(rim)
    rim.location = (-5.0, 4.0, 3.2)
    rim.rotation_euler = (math.radians(68), 0.0, math.radians(-138))
    return key, rim


def add_camera():
    cam_data = bpy.data.cameras.new("Camera")
    cam_data.lens = 45
    cam = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    return cam


def animate_object_keys(obj, keys, data_path="location"):
    """keys: [(frame, value_tuple), ...] — ключи с ease in/out."""
    for frame, value in keys:
        setattr(obj, data_path, value)
        obj.keyframe_insert(data_path=data_path, frame=frame)
    set_ease(obj)


def set_ease(obj):
    if not obj.animation_data or not obj.animation_data.action:
        return
    for fcurve in obj.animation_data.action.fcurves:
        for kp in fcurve.keyframe_points:
            kp.interpolation = "BEZIER"
            kp.easing = "EASE_IN_OUT"
            kp.handle_left_type = "AUTO_CLAMPED"
            kp.handle_right_type = "AUTO_CLAMPED"


def matte_material(name, color, rough=0.55, metallic=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    r, g, b = (srgb_to_linear(c) for c in color)
    bsdf.inputs["Base Color"].default_value = (r, g, b, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metallic
    return mat


def emissive_material(name, color, strength=3.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    r, g, b = (srgb_to_linear(c) for c in color)
    bsdf.inputs["Base Color"].default_value = (r, g, b, 1.0)
    bsdf.inputs["Emission Color"].default_value = (r, g, b, 1.0)
    bsdf.inputs["Emission Strength"].default_value = strength
    bsdf.inputs["Alpha"].default_value = 0.35
    mat.blend_method = "BLEND"
    return mat


def add_cylinder_between(p1, p2, radius, material=None, name="Bond", vertices=10):
    import mathutils
    v1 = mathutils.Vector(p1)
    v2 = mathutils.Vector(p2)
    direction = v2 - v1
    length = direction.length
    if length < 1e-6:
        length = 1e-6
    mid = (v1 + v2) / 2.0
    bpy.ops.mesh.primitive_cylinder_add(
        radius=radius, depth=length, vertices=vertices, location=mid
    )
    obj = bpy.context.active_object
    obj.name = name
    up = mathutils.Vector((0.0, 0.0, 1.0))
    rot = up.rotation_difference(direction)
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = rot
    if material is not None:
        obj.data.materials.append(material)
    return obj


def add_sphere(location, radius, material=None, name="Sphere", segments=16, rings=8):
    bpy.ops.mesh.primitive_uv_sphere_add(
        radius=radius, location=location, segments=segments, ring_count=rings
    )
    obj = bpy.context.active_object
    obj.name = name
    bpy.ops.object.shade_smooth()
    if material is not None:
        obj.data.materials.append(material)
    return obj


def keyframe_hide(obj, frame, hide):
    obj.hide_render = hide
    obj.keyframe_insert(data_path="hide_render", frame=frame)


def render_out(args, total_frames, proba_count=25):
    scn = bpy.context.scene
    out_dir = args.out
    os.makedirs(out_dir, exist_ok=True)
    if args.proba:
        # проба — дешевле: меньше выборок и половинное разрешение, это не
        # финальный рендер, лист смотрят для оценки мизансцены и движения
        try:
            scn.eevee.taa_render_samples = 12
        except AttributeError:
            pass
        scn.render.resolution_percentage = 50
        step = max(1, total_frames // proba_count)
        frames = [min(1 + i * step, total_frames) for i in range(proba_count)]
        for i, f in enumerate(frames):
            scn.frame_set(f)
            scn.render.filepath = os.path.join(out_dir, "proba_%02d.png" % i)
            bpy.ops.render.render(write_still=True)
    else:
        scn.render.filepath = os.path.join(out_dir, "frame_")
        bpy.ops.render.render(animation=True)
