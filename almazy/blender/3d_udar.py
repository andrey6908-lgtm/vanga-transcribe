# -*- coding: utf-8 -*-
"""Сцена 2 «удар»: снаряд 1 мм бьёт по алмазной плитке 20x20x3 мм. 6 секунд, 25 к/с.
1 единица Blender = 1 мм. Запуск: blender -b --python 3d_udar.py -- --out out/udar [--proba]
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _common as c

random.seed(7)

DURATION_S = 6.0
TOTAL_FRAMES = int(DURATION_S * c.FPS)  # 150
CONTACT = 37      # ~1.5 c
SLOWMO_END = 100  # 4.0 c
CLOSEUP_START = 100

PLATE_TOP = 1.5


def build():
    import bpy

    c.clean_scene()
    c.setup_render(TOTAL_FRAMES)
    c.setup_world_ink()
    c.add_vignette()
    key, rim = c.add_lights()
    # сцена в мм (свет у _common рассчитан на метровый масштаб — иначе пересвет)
    key.data.energy = 12.0
    rim.data.energy = 6.0
    cam = c.add_camera()
    cam.data.lens = 70

    target = bpy.data.objects.new("Target", None)
    target.location = (0, 0, PLATE_TOP)
    bpy.context.collection.objects.link(target)

    mat_plate = c.matte_material("PlateDiamond", (0.05, 0.05, 0.06), rough=0.18, metallic=0.05)
    mat_stand = c.matte_material("Stand", (0.04, 0.035, 0.03), rough=0.6)
    mat_ball = c.matte_material("Ball", (0.72, 0.72, 0.74), rough=0.22, metallic=0.85)
    mat_debris = c.matte_material("Debris", (0.5, 0.5, 0.52), rough=0.4, metallic=0.4)
    mat_impact = c.matte_material("Impact", (0.15, 0.15, 0.15), rough=0.5)

    # подставка
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, -1.2))
    stand = bpy.context.active_object
    stand.name = "Stand"
    stand.scale = (12, 12, 1.2)
    stand.data.materials.append(mat_stand)

    # плитка 20x20x3 мм
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, PLATE_TOP - 1.5))
    plate = bpy.context.active_object
    plate.name = "Plate"
    plate.scale = (10, 10, 1.5)
    plate.data.materials.append(mat_plate)

    # точка удара — отдельный диск поверх плитки, меняет цвет/свечение
    bpy.ops.mesh.primitive_cylinder_add(radius=1.6, depth=0.12, location=(0, 0, PLATE_TOP + 0.06))
    impact = bpy.context.active_object
    impact.name = "ImpactSpot"
    impact.data.materials.append(mat_impact)
    bsdf = mat_impact.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.55, 0.2, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 0.0
    bsdf.inputs["Emission Strength"].keyframe_insert(data_path="default_value", frame=1)
    bsdf.inputs["Emission Strength"].default_value = 0.0
    bsdf.inputs["Emission Strength"].keyframe_insert(data_path="default_value", frame=CONTACT)
    bsdf.inputs["Emission Strength"].default_value = 3.0
    bsdf.inputs["Emission Strength"].keyframe_insert(data_path="default_value", frame=CONTACT + 6)
    bsdf.inputs["Emission Strength"].default_value = 0.0
    bsdf.inputs["Emission Strength"].keyframe_insert(data_path="default_value", frame=CONTACT + 22)
    bsdf.inputs["Base Color"].default_value = (0.05, 0.05, 0.06, 1.0)
    bsdf.inputs["Base Color"].keyframe_insert(data_path="default_value", frame=CONTACT)
    bsdf.inputs["Base Color"].default_value = (0.22, 0.22, 0.23, 1.0)
    bsdf.inputs["Base Color"].keyframe_insert(data_path="default_value", frame=SLOWMO_END)

    # снаряд
    ball = c.add_sphere((-55, 0, PLATE_TOP + 6), 0.5, mat_ball, name="Ball")
    ball.location = (-55, 0, PLATE_TOP + 6)
    ball.keyframe_insert(data_path="location", frame=1)
    ball.location = (-1.2, 0, PLATE_TOP + 0.6)
    ball.keyframe_insert(data_path="location", frame=CONTACT - 2)
    ball.location = (0, 0, PLATE_TOP + 0.35)
    ball.keyframe_insert(data_path="location", frame=CONTACT)
    ball.scale = (1, 1, 1)
    ball.keyframe_insert(data_path="scale", frame=CONTACT)
    ball.scale = (1.8, 1.8, 0.35)
    ball.keyframe_insert(data_path="scale", frame=CONTACT + 8)
    ball.scale = (0.05, 0.05, 0.05)
    ball.keyframe_insert(data_path="scale", frame=CONTACT + 16)
    c.set_ease(ball)
    c.keyframe_hide(ball, CONTACT + 15, False)
    c.keyframe_hide(ball, CONTACT + 16, True)

    # лёгкая кольцевая ударная волна по плитке (3 тора, расширяются и гаснут)
    mat_ring = c.matte_material("Ring", (0.3, 0.3, 0.32), rough=0.3)
    for i in range(3):
        bpy.ops.mesh.primitive_torus_add(
            major_radius=0.3, minor_radius=0.05, location=(0, 0, PLATE_TOP + 0.08)
        )
        ring = bpy.context.active_object
        ring.name = "Ring_%d" % i
        ring.data.materials.append(mat_ring)
        start_f = CONTACT + i * 4
        ring.scale = (0.2, 0.2, 0.2)
        ring.keyframe_insert(data_path="scale", frame=start_f)
        ring.scale = (6.0 + i * 1.5, 6.0 + i * 1.5, 1.0)
        ring.keyframe_insert(data_path="scale", frame=start_f + 16)
        c.set_ease(ring)
        c.keyframe_hide(ring, start_f, False)
        c.keyframe_hide(ring, start_f + 15, False)
        c.keyframe_hide(ring, start_f + 16, True)

    # немного частиц-обломков (не фейерверк — 14 штук)
    for i in range(14):
        ang = random.uniform(0, math.tau)
        speed = random.uniform(1.5, 4.0)
        p = c.add_sphere((0, 0, PLATE_TOP + 0.4), 0.06, mat_debris, name="Debris_%d" % i)
        p.keyframe_insert(data_path="location", frame=CONTACT)
        p.location = (
            math.cos(ang) * speed,
            math.sin(ang) * speed,
            PLATE_TOP + 0.4 + random.uniform(0.3, 1.2),
        )
        p.keyframe_insert(data_path="location", frame=CONTACT + 10)
        p.location = (
            math.cos(ang) * speed * 1.4,
            math.sin(ang) * speed * 1.4,
            PLATE_TOP,
        )
        p.keyframe_insert(data_path="location", frame=CONTACT + 20)
        c.set_ease(p)
        c.keyframe_hide(p, CONTACT - 1, True)
        c.keyframe_hide(p, CONTACT, False)
        c.keyframe_hide(p, CONTACT + 19, False)
        c.keyframe_hide(p, CONTACT + 20, True)

    # камера: 0-1.5c подлёт сбоку (лёгкий долли за снарядом), 1.5-4c сверхмедленно
    # держит кадр близко к точке удара, 4-6c наезд на кратер
    cons = cam.constraints.new(type="TRACK_TO")
    cons.target = target
    cons.track_axis = "TRACK_NEGATIVE_Z"
    cons.up_axis = "UP_Y"

    cam.location = (-20, -14, 10)
    cam.keyframe_insert(data_path="location", frame=1)
    cam.location = (-4, -9, 5)
    cam.keyframe_insert(data_path="location", frame=CONTACT)
    cam.location = (-2, -6, 3.2)
    cam.keyframe_insert(data_path="location", frame=SLOWMO_END)
    cam.location = (0.3, -2.4, 2.0)
    cam.keyframe_insert(data_path="location", frame=TOTAL_FRAMES)
    c.set_ease(cam)
    try:
        bpy.context.scene.render.use_motion_blur = True
    except AttributeError:
        pass

    return TOTAL_FRAMES


def main():
    args = c.parse_args()
    total = build()
    c.render_out(args, total)


if __name__ == "__main__":
    main()
