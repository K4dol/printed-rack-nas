#!/usr/bin/env python3
"""Build the printable STL files directly from cad/nas_case_gen.py, without OpenSCAD.

It uses the manifold3d library (the same geometry kernel OpenSCAD uses for rendering) and
builds every part exactly as the generated nas_case.scad describes it: union of the solids,
minus the cut-outs, intersected with the part's split region, then turned into its print
orientation and placed on Z=0.

Usage (from the repository root):
    pip install manifold3d numpy
    python3 tools/build_meshes.py                 # all parts -> stl/
    python3 tools/build_meshes.py tub_fl rail_l_1 # only these parts
    python3 tools/build_meshes.py --assembly out.stl   # whole case in assembly position (for renders)

License: MIT (see tools/LICENSE).
"""
import contextlib
import io
import math
import os
import struct
import sys

import numpy as np
import manifold3d as mf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "cad"))
_argv = sys.argv
sys.argv = [_argv[0]]
with contextlib.redirect_stdout(io.StringIO()):
    import nas_case_gen as g  # noqa: E402
sys.argv = _argv

FN = g.FN


def _ccw(pts):
    a = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))
    return pts if a > 0 else list(reversed(pts))


def _cyl(h, r0, r1):
    return mf.Manifold.cylinder(h, r0, r1, FN)


def _extrude(pts, h):
    return mf.CrossSection([_ccw([tuple(p) for p in pts])]).extrude(h)


def prim(p):
    """Same geometry as scad_prim() in nas_case_gen.py (OpenSCAD rotate = x, then y, then z)."""
    k, a = p.kind, p.a
    if k == "box":
        x0, y0, z0, x1, y1, z1 = a
        return mf.Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])
    if k == "cyl":
        ax, u, v, r, t0, t1 = a
        c = _cyl(t1 - t0, r, r)
        if ax == "z":
            return c.translate([u, v, t0])
        if ax == "x":
            return c.rotate([0, 90, 0]).translate([t0, u, v])
        if ax == "y":
            return c.rotate([-90, 0, 0]).translate([u, t0, v])
    if k == "wedge":
        ax, pts, t0, t1 = a
        e = _extrude(pts, t1 - t0)
        if ax == "x":
            return e.rotate([90, 0, 90]).translate([t0, 0, 0])
        if ax == "y":
            return e.rotate([90, 0, 0]).translate([0, t1, 0])
        if ax == "z":
            return e.translate([0, 0, t0])
    if k == "cone":
        cx, cy, z0, z1, r0, r1 = a
        return _cyl(z1 - z0, r0, r1).translate([cx, cy, z0])
    if k == "xcone":
        cy, cz, x0, x1, r0, r1 = a
        return _cyl(x1 - x0, r0, r1).rotate([0, 90, 0]).translate([x0, cy, cz])
    if k == "acyl":
        p0, d, r, L = a
        th = math.degrees(math.atan2(-d[1], d[2]))
        return _cyl(L, r, r).rotate([th, 0, 0]).translate(list(p0))
    raise ValueError(k)


def union(prims):
    ms = [prim(p) for p in prims]
    if not ms:
        return mf.Manifold()
    return mf.Manifold.batch_boolean(ms, mf.OpType.Add)


def clip_region(pt):
    cb = g.clip_boxes(getattr(pt, "clip", None))
    if not cb:
        return None
    ms = []
    for c in cb:
        if c[0] == "yz":
            ms.append(prim(g.poly("x", c[1], g.CLIP_X[0], g.CLIP_X[1])))
        elif c[0] == "xy":
            ms.append(prim(g.poly("z", c[1], c[3][0], c[3][1])))
        elif c[0] == "xz":
            ms.append(prim(g.poly("y", c[1], c[3][0], c[3][1])))
        else:
            x0, x1, y0, y1, z0, z1 = c
            ms.append(mf.Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0]))
    return mf.Manifold.batch_boolean(ms, mf.OpType.Add)


def part_asm(pt):
    body = union(pt.add)
    if pt.sub:
        body = body - union(pt.sub)
    reg = clip_region(pt)
    if reg is not None:
        body = body ^ reg
    return body


def part_print(pt):
    lo, _ = g.transformed_bbox(pt)
    R = g.print_matrix(pt)
    m = np.array([[R[0][0], R[0][1], R[0][2], -lo[0]],
                  [R[1][0], R[1][1], R[1][2], -lo[1]],
                  [R[2][0], R[2][1], R[2][2], -lo[2]]], dtype=float)
    return part_asm(pt).transform(m)


def write_stl(man, path):
    mesh = man.to_mesh()
    v = np.asarray(mesh.vert_properties)[:, :3].astype(np.float32)
    t = np.asarray(mesh.tri_verts)
    with open(path, "wb") as f:
        f.write(b"binary STL - printed-rack-nas".ljust(80, b" "))
        f.write(struct.pack("<I", len(t)))
        a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
        n = np.cross(b - a, c - a)
        ln = np.linalg.norm(n, axis=1, keepdims=True)
        n = np.where(ln > 0, n / np.maximum(ln, 1e-12), 0).astype(np.float32)
        rec = np.zeros(len(t), dtype=[("n", "<f4", 3), ("a", "<f4", 3), ("b", "<f4", 3), ("c", "<f4", 3), ("x", "<u2")])
        rec["n"], rec["a"], rec["b"], rec["c"] = n, a, b, c
        f.write(rec.tobytes())
    return len(t)


def assembly():
    """All parts in assembly position (local connector parts placed via splice_instances)."""
    by = {p.name: p for p in g.PARTS}
    ms = [part_asm(p) for p in g.PARTS if not getattr(p, "local", False)]
    for nm, R, (tx, ty, tz) in g.splice_instances():
        m = np.array([R[0] + [tx], R[1] + [ty], R[2] + [tz]], dtype=float)
        ms.append(part_asm(by[nm]).transform(m))
    return ms


def main(args):
    if args and args[0] == "--assembly":
        out = args[1] if len(args) > 1 else "assembly.stl"
        write_stl(mf.Manifold.batch_boolean(assembly(), mf.OpType.Add), out)
        print("wrote", out)
        return
    names = args or [p.name for p in g.PARTS]
    by = {p.name: p for p in g.PARTS}
    os.makedirs(os.path.join(ROOT, "stl"), exist_ok=True)
    for nm in names:
        pt = by[nm]
        man = part_print(pt)
        bb = man.bounding_box()
        path = os.path.join(ROOT, "stl", f"{nm}.stl")
        n = write_stl(man, path)
        print(f"{nm:14s} x{pt.count}  {bb[3]-bb[0]:6.1f} x {bb[4]-bb[1]:6.1f} x {bb[5]-bb[2]:6.1f} mm  "
              f"bodies={len(man.decompose())}  tris={n}")


if __name__ == "__main__":
    main(sys.argv[1:])
