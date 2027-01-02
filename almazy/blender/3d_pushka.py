# -*- coding: utf-8 -*-
"""Сцена 3 «пушка»: двухступенчатая лёгкогазовая пушка 14 м, в разрезе. 8 секунд, 25 к/с.
1 единица Blender = 1 м. Половина корпуса срезана булевой операцией (cutter, y>0).
Запуск: blender -b --python 3d_pushka.py -- --out out/pushka [--proba]
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _common as c

DURATION_S = 8.0
TOTAL_FRAMES = int(DURATION_S * c.FPS)  # 200
DOLLY_END = 100   # 4.0 c — конец проезда камеры
FLASH_1 = 104     # вспышка в камере сгорания
PISTON_END = 135
GAS_BURST = 150
SHOT_ARRIVE = 185
FLASH_2 = 186


def make_cutter():
    import bpy
    # половина extent (24/2=12) чуть за нулевую плоскость — вырезает y>=0,
    # маленький нахлёст (-0.02) убирает точное совпадение граней в bool
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 11.98, 0))
    cutter = bpy.context.active_object
    cutter.scale = (24, 24, 24)
    cutter.name = "Cutter"
    cutter.hide_render = True
    cutter.hide_viewport = True
    return cutter


def add_tube(x0, x1, outer_r, inner_r, mat, name, cutter):
    import bpy
    length = x1 - x0
    mid = (x0 + x1) / 2.0
    bpy.ops.mesh.primitive_cylinder_add(radius=outer_r, depth=length, location=(mid, 0, 0))
    outer = bpy.context.active_object
    outer.rotation_euler = (0, math.radians(90), 0)
    outer.name = name
    if inner_r > 0:
        bpy.ops.mesh.primitive_cylinder_add(radius=inner_r, depth=length * 1.2, location=(mid, 0, 0))
        inner = bpy.context.active_object
        inner.rotation_euler = (0, math.radians(90), 0)
        inner.hide_render = True
        inner.hide_viewport = True
        mod = outer.modifiers.new("Hollow", type="BOOLEAN")
        mod.operation = "DIFFERENCE"
        mod.object = inner
        mod.solver = "FAST"
    cutmod = outer.modifiers.new("Cut", type="BOOLEAN")
    cutmod.operation = "DIFFERENCE"
    cutmod.object = cutter
    cutmod.solver = "FAST"
    outer.data.materials.append(mat)
    return outer


def add_flange(x, r, mat, name, cutter):
    import bpy
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=0.08, location=(x, 0, 0))
    ring = bpy.context.active_object
    ring.rotation_euler = (0, math.radians(90), 0)
    ring.name = name
    cutmod = ring.modifiers.new("Cut", type="BOOLEAN")
    cutmod.operation = "DIFFERENCE"
    cutmod.object = cutter
    cutmod.solver = "FAST"
    ring.data.materials.append(mat)
    return ring


def build():
    import bpy

    c.clean_scene()
    c.setup_render(TOTAL_FRAMES)
    c.setup_world_ink()
    c.add_vignette()
    c.add_lights()
    cam = c.add_camera()
    cam.data.lens = 50

    target = bpy.data.objects.new("Target", None)
    bpy.context.collection.objects.link(target)

    cutter = make_cutter()

    mat_steel = c.matte_material("Steel", (0.5, 0.5, 0.53), rough=0.35, metallic=0.8)
    mat_brass = c.matte_material("Brass", (0.55, 0.42, 0.18), rough=0.3, metallic=0.85)
    mat_gas = c.emissive_material("Gas", (0.85, 0.75, 0.55), strength=1.5)
    mat_flash = c.emissive_material("Flash", (1.0, 0.6, 0.25), strength=12.0)
    mat_piston = c.matte_material("Piston", (0.4, 0.4, 0.42), rough=0.3, metallic=0.7)
    mat_proj = c.matte_material("Proj", (0.75, 0.75, 0.77), rough=0.2, metallic=0.85)
    mat_window = c.emissive_material("Window", (0.5, 0.65, 0.7), strength=0.4)

    # --- секции вдоль X: камера сгорания -> поршень/труба -> конус -> ствол -> мишенная камера ---
    add_tube(-7.0, -5.5, 0.9, 0.72, mat_steel, "Chamber", cutter)
    add_flange(-5.5, 1.0, mat_brass, "Flange1", cutter)
    add_tube(-5.5, -1.0, 0.6, 0.48, mat_steel, "PumpTube", cutter)
    add_flange(-1.0, 0.62, mat_brass, "Flange2", cutter)

    bpy.ops.mesh.primitive_cone_add(radius1=0.48, radius2=0.1, depth=1.3, location=(-0.35, 0, 0))
    cone = bpy.context.active_object
    cone.rotation_euler = (0, math.radians(90), 0)
    cone.name = "Cone"
    cm = cone.modifiers.new("Cut", type="BOOLEAN")
    cm.operation = "DIFFERENCE"
    cm.object = cutter
    cm.solver = "FAST"
    cone.data.materials.append(mat_steel)

    add_tube(0.3, 5.8, 0.1, 0.075, mat_steel, "Barrel", cutter)
    add_flange(5.8, 0.4, mat_brass, "Flange3", cutter)
    add_tube(5.8, 7.0, 0.38, 0.3, mat_steel, "TargetChamber", cutter)

    # окошки мишенной камеры
    for wz in (0.3, -0.3):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.12, depth=0.42, location=(6.4, 0, wz))
        win = bpy.context.active_object
        win.rotation_euler = (math.radians(90), 0, 0)
        win.data.materials.append(mat_window)

    # мишень-плитка внутри камеры, стоит на опоре
    bpy.ops.mesh.primitive_cube_add(size=1, location=(6.85, 0, -0.18))
    holder = bpy.context.active_object
    holder.scale = (0.03, 0.03, 0.12)
    holder.data.materials.append(mat_steel)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(6.85, 0, 0))
    tplate = bpy.context.active_object
    tplate.scale = (0.015, 0.22, 0.22)
    tplate.data.materials.append(c.matte_material("TPlate", (0.05, 0.05, 0.06), rough=0.2))

    # поршень внутри насосной трубы
    bpy.ops.mesh.primitive_cylinder_add(radius=0.46, depth=0.25, location=(-5.2, 0, 0))
    piston = bpy.context.active_object
    piston.name = "Piston"
    piston.rotation_euler = (0, math.radians(90), 0)
    piston.data.materials.append(mat_piston)
    piston.location = (-5.2, 0, 0)
    piston.keyframe_insert(data_path="location", frame=DOLLY_END)
    piston.location = (-1.3, 0, 0)
    piston.keyframe_insert(data_path="location", frame=PISTON_END)
    c.set_ease(piston)

    # вспышка в камере сгорания
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.5, location=(-6.2, 0, 0))
    flash1 = bpy.context.active_object
    flash1.name = "Flash1"
    flash1.data.materials.append(mat_flash)
    flash1.scale = (0.3, 0.3, 0.3)
    flash1.keyframe_insert(data_path="scale", frame=FLASH_1)
    flash1.scale = (1.3, 1.3, 1.3)
    flash1.keyframe_insert(data_path="scale", frame=FLASH_1 + 4)
    flash1.scale = (0.2, 0.2, 0.2)
    flash1.keyframe_insert(data_path="scale", frame=FLASH_1 + 10)
    c.set_ease(flash1)
    c.keyframe_hide(flash1, FLASH_1 - 1, True)
    c.keyframe_hide(flash1, FLASH_1, False)
    c.keyframe_hide(flash1, FLASH_1 + 9, False)
    c.keyframe_hide(flash1, FLASH_1 + 10, True)

    # газ — полупрозрачный объём, сжимается и прорывается в ствол
    bpy.ops.mesh.primitive_cylinder_add(radius=0.42, depth=3.0, location=(-3.0, 0, 0))
    gas = bpy.context.active_object
    gas.name = "Gas"
    gas.rotation_euler = (0, math.radians(90), 0)
    gas.data.materials.append(mat_gas)
    mat_gas.blend_method = "BLEND"
    gas.scale = (1, 1, 1)
    gas.location = (-3.0, 0, 0)
    gas.keyframe_insert(data_path="location", frame=PISTON_END)
    gas.keyframe_insert(data_path="scale", frame=PISTON_END)
    gas.location = (2.5, 0, 0)
    gas.scale = (0.18, 0.18, 1.3)
    gas.keyframe_insert(data_path="location", frame=GAS_BURST)
    gas.keyframe_insert(data_path="scale", frame=GAS_BURST)
    c.set_ease(gas)
    c.keyframe_hide(gas, GAS_BURST - 1, False)
    c.keyframe_hide(gas, GAS_BURST, True)

    # снаряд — точка, летит через конус, ствол, в мишенную камеру
    proj = c.add_sphere((-0.3, 0, 0), 0.07, mat_proj, name="Projectile")
    proj.location = (-0.3, 0, 0)
    proj.keyframe_insert(data_path="location", frame=GAS_BURST)
    proj.location = (6.85, 0, 0)
    proj.keyframe_insert(data_path="location", frame=SHOT_ARRIVE)
    c.set_ease(proj)
    c.keyframe_hide(proj, GAS_BURST - 1, True)
    c.keyframe_hide(proj, GAS_BURST, False)
    c.keyframe_hide(proj, SHOT_ARRIVE, True)

    # вспышка удара в мишенной камере
    flash2 = c.add_sphere((6.85, 0, 0), 0.4, mat_flash, name="Flash2")
    flash2.scale = (0.2, 0.2, 0.2)
    flash2.keyframe_insert(data_path="scale", frame=FLASH_2)
    flash2.scale = (1.1, 1.1, 1.1)
    flash2.keyframe_insert(data_path="scale", frame=FLASH_2 + 3)
    flash2.scale = (0.15, 0.15, 0.15)
    flash2.keyframe_insert(data_path="scale", frame=FLASH_2 + 9)
    c.set_ease(flash2)
    c.keyframe_hide(flash2, FLASH_2 - 1, True)
    c.keyframe_hide(flash2, FLASH_2, False)
    c.keyframe_hide(flash2, FLASH_2 + 8, False)
    c.keyframe_hide(flash2, FLASH_2 + 9, True)

    # камера: 0-4c долли вдоль всей пушки (сбоку, из разреза), 4-8c отъезд для обзора выстрела
    cons = cam.constraints.new(type="TRACK_TO")
    cons.target = target
    cons.track_axis = "TRACK_NEGATIVE_Z"
    cons.up_axis = "UP_Y"

    target.location = (-6.5, 0, 0)
    target.keyframe_insert(data_path="location", frame=1)
    target.location = (7.0, 0, 0)
    target.keyframe_insert(data_path="location", frame=DOLLY_END)
    target.location = (2.0, 0, 0)
    target.keyframe_insert(data_path="location", frame=TOTAL_FRAMES)
    c.set_ease(target)

    cam.location = (-6.5, 4.5, 1.6)
    cam.keyframe_insert(data_path="location", frame=1)
    cam.location = (7.0, 3.0, 0.9)
    cam.keyframe_insert(data_path="location", frame=DOLLY_END)
    cam.location = (0.5, 9.5, 2.6)
    cam.keyframe_insert(data_path="location", frame=TOTAL_FRAMES)
    c.set_ease(cam)

    return TOTAL_FRAMES


def main():
    args = c.parse_args()
    total = build()
    c.render_out(args, total)


if __name__ == "__main__":
    main()
