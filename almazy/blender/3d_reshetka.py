# -*- coding: utf-8 -*-
"""Сцена 1 «решётка»: алмаз -> ударная волна -> графит. 8 секунд, 25 к/с.
Строит сцену кодом (тетраэдрическая ячейка, размноженная 4x4x4), .blend не хранится.
Запуск: blender -b --python 3d_reshetka.py -- --out out/reshetka [--proba]
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _common as c

DURATION_S = 8.0
TOTAL_FRAMES = int(DURATION_S * c.FPS)  # 200
SHOCK_START = 75   # 3.0 c
SHOCK_END = 100    # 4.0 c (фронт проходит решётку)
PULLBACK_START = 150  # 6.0 c

GRID = 4
SPACING = 0.95
TETRA_R = 0.22
ATOM_R = 0.065
BOND_R = 0.016


def tetra_offsets():
    r = TETRA_R
    return [
        (r, r, r),
        (r, -r, -r),
        (-r, r, -r),
        (-r, -r, r),
    ]


def cell_centers():
    half = (GRID - 1) / 2.0
    out = []
    for ix in range(GRID):
        for iy in range(GRID):
            for iz in range(GRID):
                cx = (ix - half) * SPACING
                cy = (iy - half) * SPACING
                cz = (iz - half) * SPACING
                out.append((ix, iy, iz, cx, cy, cz))
    return out


def graphite_target(ix, iy, iz, cx, cy, j):
    half = (GRID - 1) / 2.0
    layer_z = (iz - half) * SPACING * 1.8
    slip_x = (iz - half) * 0.22
    ring_r = 0.34
    ang = math.radians(j * 90 + 45)
    gx = cx + slip_x + ring_r * math.cos(ang)
    gy = cy + ring_r * math.sin(ang)
    return (gx, gy, layer_z)


def build():
    import bpy

    c.clean_scene()
    c.setup_render(TOTAL_FRAMES)
    c.setup_world_ink()
    c.add_vignette()
    c.add_lights()
    cam = c.add_camera()
    target = bpy.data.objects.new("Target", None)
    bpy.context.collection.objects.link(target)

    lattice = bpy.data.objects.new("Lattice", None)
    bpy.context.collection.objects.link(lattice)

    mat_atom = c.matte_material("AtomDark", (0.18, 0.18, 0.2), rough=0.35, metallic=0.1)
    mat_bond = c.matte_material("BondDark", (0.12, 0.12, 0.13), rough=0.5)
    mat_bond_g = c.matte_material("BondGraphite", (0.08, 0.08, 0.09), rough=0.6)
    mat_shock = c.emissive_material("Shock", c.BORDO, strength=5.0)

    cells = cell_centers()
    x_vals = [cell[3] for cell in cells]
    xmin, xmax = min(x_vals), max(x_vals)

    for (ix, iy, iz, cx, cy, cz) in cells:
        pts = [(cx + dx, cy + dy, cz + dz) for dx, dy, dz in tetra_offsets()]
        break_t = (cx - xmin) / max(1e-6, (xmax - xmin))
        break_frame = int(SHOCK_START + break_t * (SHOCK_END - SHOCK_START))
        rearr_frame = break_frame + 14

        atom_objs = []
        for j, p in enumerate(pts):
            a = c.add_sphere(p, ATOM_R, mat_atom, name="Atom_%d_%d_%d_%d" % (ix, iy, iz, j))
            a.parent = lattice
            gp = graphite_target(ix, iy, iz, cx, cy, j)
            a.keyframe_insert(data_path="location", frame=1)
            a.location = gp
            a.keyframe_insert(data_path="location", frame=rearr_frame)
            a.location = p
            a.keyframe_insert(data_path="location", frame=break_frame)
            a.location = gp
            a.keyframe_insert(data_path="location", frame=rearr_frame)
            c.set_ease(a)
            atom_objs.append((a, p, gp))

        # тетраэдрические связи (все 6 пар) — рвутся на break_frame
        pairs = [(0, 1), (0, 2), (0, 3), (1, 2), (1, 3), (2, 3)]
        for i0, i1 in pairs:
            bond = c.add_cylinder_between(pts[i0], pts[i1], BOND_R, mat_bond, name="Bond_%d_%d_%d" % (ix, iy, iz))
            bond.parent = lattice
            c.keyframe_hide(bond, 1, False)
            c.keyframe_hide(bond, break_frame - 1, False)
            c.keyframe_hide(bond, break_frame, True)

        # графитовые связи (кольцо 4 рёбер) — появляются на rearr_frame
        gpts = [graphite_target(ix, iy, iz, cx, cy, j) for j in range(4)]
        ring_pairs = [(0, 1), (1, 2), (2, 3), (3, 0)]
        for i0, i1 in ring_pairs:
            gb = c.add_cylinder_between(gpts[i0], gpts[i1], BOND_R, mat_bond_g, name="GBond_%d_%d_%d" % (ix, iy, iz))
            gb.parent = lattice
            c.keyframe_hide(gb, 1, True)
            c.keyframe_hide(gb, rearr_frame - 1, True)
            c.keyframe_hide(gb, rearr_frame, False)

    # дыхание решётки (0-3 c)
    lattice.scale = (1.0, 1.0, 1.0)
    lattice.keyframe_insert(data_path="scale", frame=1)
    lattice.scale = (1.025, 1.025, 1.025)
    lattice.keyframe_insert(data_path="scale", frame=25)
    lattice.scale = (0.99, 0.99, 0.99)
    lattice.keyframe_insert(data_path="scale", frame=50)
    lattice.scale = (1.0, 1.0, 1.0)
    lattice.keyframe_insert(data_path="scale", frame=SHOCK_START)
    c.set_ease(lattice)

    # ударная волна — сплюснутая сфера, едет вдоль X
    shock = c.add_sphere((xmin - 0.6, 0, 0), 0.05, mat_shock, name="Shockwave")
    shock.scale = (0.08, 3.2, 3.2)
    shock.data.materials[0].blend_method = "BLEND"
    shock.location = (xmin - 0.6, 0, 0)
    shock.keyframe_insert(data_path="location", frame=SHOCK_START)
    shock.location = (xmax + 0.6, 0, 0)
    shock.keyframe_insert(data_path="location", frame=SHOCK_END)
    c.set_ease(shock)
    c.keyframe_hide(shock, 1, True)
    c.keyframe_hide(shock, SHOCK_START - 1, True)
    c.keyframe_hide(shock, SHOCK_START, False)
    c.keyframe_hide(shock, SHOCK_END - 1, False)
    c.keyframe_hide(shock, SHOCK_END, True)

    # камера: 0-3c медленный облёт, 3.5-6c продолжение, 6-8c отъезд
    cons = cam.constraints.new(type="TRACK_TO")
    cons.target = target
    cons.track_axis = "TRACK_NEGATIVE_Z"
    cons.up_axis = "UP_Y"

    cam.location = (1.8, -6.2, 0.9)
    cam.keyframe_insert(data_path="location", frame=1)
    cam.location = (-1.6, -5.9, 1.2)
    cam.keyframe_insert(data_path="location", frame=SHOCK_START)
    cam.location = (-0.6, -6.4, 1.3)
    cam.keyframe_insert(data_path="location", frame=PULLBACK_START)
    cam.location = (0.0, -11.5, 2.4)
    cam.keyframe_insert(data_path="location", frame=TOTAL_FRAMES)
    c.set_ease(cam)

    return TOTAL_FRAMES


def main():
    args = c.parse_args()
    total = build()
    c.render_out(args, total)


if __name__ == "__main__":
    main()
