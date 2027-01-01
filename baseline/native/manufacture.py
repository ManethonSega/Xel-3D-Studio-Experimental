"""Generate and validate the print meshes, plates and checked STEP exchange."""

from pathlib import Path
import struct
import zipfile
import numpy as np
from mechanics import require


def mesh_of(obj):
    obj.exportStl("mesh.stl", 0.035, 0.16, relative=False)
    t = (
        np.fromfile(
            "mesh.stl", dtype=[("n", "<3f4"), ("f", "<9f4"), ("a", "<u2")], offset=84
        )["f"]
        .reshape(-1, 3, 3)
        .astype(float)
    )
    require(0 < len(t) <= 800000 and np.isfinite(t).all(), "Mesh exceeds local limits")
    return t


def printable(name, t, vise, *, write=True):
    # Rotate to keep the threads vertical. Preserve assembled coordinates in STEP.
    t = t.copy()
    if vise and (
        name.endswith("Jaw") or name.endswith("Stop") or name in ("Screw", "Wheel")
    ):
        sign = 1 if name == "RightJaw" else -1
        t = t[:, :, [2, 1, 0]] * np.array([sign, 1, -sign])
    if vise and name.endswith("Stop"):
        t = t[:, :, [1, 0, 2]] * np.array([-1, 1, 1])
    lo = t.min((0, 1))
    hi = t.max((0, 1))
    mid = (hi + lo) / 2
    mid[2] = lo[2]
    t = (t - mid).astype("<f4")
    normals = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    keep = np.linalg.norm(normals, axis=1) > 1.0e-10
    t = t[keep]
    normals = normals[keep]
    v, f = np.unique(t.reshape(-1, 3), axis=0, return_inverse=True)
    f = f.reshape(-1, 3)
    edges = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]).astype(np.int64)
    keys = np.sort(edges[:, 0] * len(v) + edges[:, 1])
    require(
        len(t) > 0
        and np.all(np.diff(keys) > 0)
        and np.array_equal(keys, np.sort(edges[:, 1] * len(v) + edges[:, 0])),
        "Non-manifold print mesh for " + name,
    )
    vol = float(np.sum(t[:, 0].astype(float) * np.cross(t[:, 1], t[:, 2])) / 6)
    require(vol > 0, "Reversed mesh for " + name)
    rec = np.zeros(len(t), dtype=[("n", "<3f4"), ("f", "<9f4"), ("a", "<u2")])
    rec["f"] = t.reshape(-1, 9)
    rec["n"] = normals / np.linalg.norm(normals, axis=1)[:, None]
    if write:
        Path("STL", name + ".stl").write_bytes(
            bytes(80) + struct.pack("<I", len(t)) + rec.tobytes()
        )
    return v, f, vol


def plates(meshes, bed, nested=False):
    # Shelf packing of already oriented, verified meshes, 5 mm border and spacing.
    x, y, z = bed
    if nested:
        return nest(meshes, x, y, z)
    rows = []
    layout = []
    for name in sorted(meshes, key=lambda n: -np.ptp(meshes[n][0][:, 1])):
        v = meshes[name][0]
        w, d, h = map(float, np.ptp(v, axis=0))
        require(
            w <= x - 10 + 0.00001 and d <= y - 10 + 0.00001 and h <= z + 0.00001,
            f"{name} needs {w:.2f} x {d:.2f} x {h:.2f} mm plus bed margins",
        )
        for p, (left, top, bottom) in enumerate(rows + [(5.0, 5.0, 5.0)]):
            if left + w > x - 5 + 0.00001:
                left, top = 5.0, bottom + 5.0
            if top + d > y - 5 + 0.00001:
                continue
            if p == len(layout):
                rows.append(None)
                layout.append([])
            rows[p] = (left + w + 5, top, max(bottom, top + d))
            layout[p].append((name, left + w / 2, top + d / 2))
            break
    for i, parts in enumerate(layout):
        write_plate("Plates/Plate-%02d.3mf" % (i + 1), parts, meshes)
    return layout


def nest(meshes, x, y, z):
    # Reuse available rectangles behind shorter objects in previous rows.
    layout = []
    boxes = []
    dims = {k: np.ptp(m[0], axis=0).astype(float).tolist() for k, m in meshes.items()}
    for name in sorted(meshes, key=lambda k: -dims[k][1]):
        w, d, h = dims[name]
        require(w <= x - 10 and d <= y - 10 and h <= z, "Bed too small for " + name)
        for group, rects in enumerate(boxes + [[]]):
            poss = [
                (b, a)
                for b in sorted({5.0} | {r[3] + 5 for r in rects})
                for a in sorted({5.0} | {r[2] + 5 for r in rects})
                if b + d <= y - 5
                and a + w <= x - 5
                and all(
                    a + w + 5 <= l + 0.000001
                    or a >= r + 4.999999
                    or b + d + 5 <= t + 0.000001
                    or b >= f + 4.999999
                    for l, t, r, f in rects
                )
            ]
            if poss:
                b, a = min(poss)
                if group == len(layout):
                    layout.append([])
                    boxes.append([])
                layout[group].append((name, a + w / 2, b + d / 2))
                boxes[group].append((a, b, a + w, b + d))
                break
    for i, parts in enumerate(layout):
        write_plate("Plates/Plate-%02d.3mf" % (i + 1), parts, meshes)
    return layout


def write_plate(path, parts, meshes):
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(
            "[Content_Types].xml",
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>',
        )
        z.writestr(
            "_rels/.rels",
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>',
        )
        xml = [
            '<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"><resources>'
        ]
        its = []
        for i, (name, x, y) in enumerate(parts, 1):
            v, f, _ = meshes[name]
            xml.append(f'<object id="{i}" type="model" name="{name}"><mesh><vertices>')
            xml.extend('<vertex x="%.9g" y="%.9g" z="%.9g"/>' % tuple(q) for q in v)
            xml.append("</vertices><triangles>")
            xml.extend(
                '<triangle v1="%d" v2="%d" v3="%d"/>' % tuple(q)
                for q in f.reshape(-1, 3)
            )
            xml.append("</triangles></mesh></object>")
            its.append(
                f'<item objectid="{i}" transform="1 0 0 0 1 0 0 0 1 {x} {y} 0"/>'
            )
        z.writestr(
            "3D/3dmodel.model",
            "".join(xml) + "</resources><build>" + "".join(its) + "</build></model>",
        )
