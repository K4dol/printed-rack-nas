#!/usr/bin/env python3
"""Check STL files for open/non-manifold edges, flipped faces and nearly coincident vertices
(what slicers such as Bambu Studio report as "non-manifold edges" / "reversed faces").
Usage:  python3 tools/check_mesh.py stl/tub_rr.stl [more.stl ...]
Prints OK per file, or the problems with their coordinates (print coordinates, mm).
License: MIT (see tools/LICENSE)."""
import re, struct, sys
from collections import defaultdict
from pathlib import Path


def load(path):
    data = Path(path).read_bytes()
    verts, index, tris = [], {}, []

    def vid(p):
        key = tuple(round(c, 4) for c in p)
        i = index.get(key)
        if i is None:
            i = index[key] = len(verts); verts.append(p)
        return i

    if data[:5].lower() == b"solid" and b"facet" in data[:2048].lower():
        nums = re.findall(rb"vertex\s+(\S+)\s+(\S+)\s+(\S+)", data)
        for k in range(0, len(nums) - 2, 3):
            tris.append(tuple(vid(tuple(float(v) for v in nums[k + o])) for o in range(3)))
    else:
        (n,) = struct.unpack("<I", data[80:84])
        for t in range(n):
            off = 84 + 50*t
            tris.append(tuple(vid(struct.unpack("<3f", data[off + 12 + 12*c: off + 24 + 12*c])) for c in range(3)))
    return verts, [t for t in tris if len(set(t)) == 3]


def check(path):
    verts, tris = load(path)
    und, dire = defaultdict(int), defaultdict(int)
    for a, b, c in tris:
        for u, v in ((a, b), (b, c), (c, a)):
            und[(min(u, v), max(u, v))] += 1
            dire[(u, v)] += 1
    # Like most slicers: points closer than 0.005 mm are treated as one point
    near = []
    grid = defaultdict(list); cell = 0.005
    for i, p in enumerate(verts):
        k = tuple(int(c // cell) for c in p)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    for j in grid.get((k[0] + dx, k[1] + dy, k[2] + dz), ()):
                        if sum((p[a] - verts[j][a])**2 for a in range(3)) < cell**2: near.append((j, i))
        grid[k].append(i)
    if near:
        print(f"WARNING {Path(path).name}: {len(near)} vertex pairs closer than {cell} mm (a slicer may merge them)")
        for j, i in near[:10]:
            print(f"        at x={verts[i][0]:8.3f}  y={verts[i][1]:8.3f}  z={verts[i][2]:8.3f}")
    bad = [e for e, n in und.items() if n != 2]
    rev = [e for e, n in dire.items() if n > 1]
    name = Path(path).name
    if not bad and not rev:
        if near:
            return True
        print(f"OK      {name}  ({len(tris)} triangles)")
        return True
    print(f"ERROR   {name}: {len(bad)} non-manifold edges, {len(rev)} duplicated directed edges")
    pts = sorted({tuple(round(c, 2) for c in verts[i]) for e in (bad + rev)[:60] for i in e})
    for p in pts[:20]:
        print(f"        at x={p[0]:8.2f}  y={p[1]:8.2f}  z={p[2]:8.2f}")
    return False


if __name__ == "__main__":
    ok = all([check(p) for p in sys.argv[1:]])
    sys.exit(0 if ok else 1)
