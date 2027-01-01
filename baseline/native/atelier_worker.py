"""Blender background entry point. Input consists exclusively of data."""

import json
import math
import sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector, Quaternion, Matrix
from mathutils.geometry import interpolate_bezier


def petals(rows):
    # Piecewise cubic Hermite controls in position and radius/twist space.
    blocks = []
    for group in (rows[:, :3], rows[:, 3:]):
        pts = [Vector(v) for v in group]
        curve = []
        for i, (a, b) in enumerate(zip(pts, pts[1:])):
            u = (b - pts[max(i - 1, 0)]) / 6
            v = (pts[min(i + 2, len(pts) - 1)] - a) / 6
            if not blocks:
                u.z = v.z = (b.z - a.z) / 3
            curve.extend(interpolate_bezier(a, a + u, b - v, b, 3)[:-1])
        blocks.append(curve + [pts[-1]])
    return [list(a) + list(b) for a, b in zip(*blocks)]


def contours(balls, blend):
    # Signed distances to spheres with polynomial smooth union.
    def field(points):
        d = None
        for x, y, z, r in balls:
            v = np.linalg.norm(points - [x, y, z], axis=-1) - r
            if d is None:
                d = v
            else:
                h = np.maximum(blend - np.abs(d - v), 0)
                d = np.minimum(d, v) - h * h / (4 * blend)
        return d

    bottom = min(balls[:, 2] - balls[:, 3])
    top = max(balls[:, 2] + balls[:, 3])
    span = top - bottom
    theta = np.arange(32) * math.tau / 32
    dirs = np.stack((np.cos(theta), np.sin(theta), np.zeros_like(theta)), axis=-1)
    boundary = (
        np.ptp(balls[:, :3], axis=0).sum() + 2 * max(balls[:, 3]) + blend * len(balls)
    )
    loops = []
    for t in np.linspace(0.075, math.pi - 0.075, 15):
        z = bottom + span * (1 - math.cos(t)) * 0.5
        weights = np.maximum(balls[:, 3] ** 2 - (z - balls[:, 2]) ** 2, 0)
        if not weights.any():
            raise ValueError("Field sections must connect")
        origin = np.r_[np.average(balls[:, :2], axis=0, weights=weights), z]
        lo = np.zeros((32, 1))
        hi = lo + boundary
        inside = (
            field(
                origin + dirs[:, None, :] * np.linspace(0, boundary, 161)[None, :, None]
            )
            <= 0
        )
        if not inside[:, 0].all() or np.any(inside[:, 1:] & ~inside[:, :-1]):
            raise ValueError("Split non radial fields into overlapping features")
        for _ in range(25):
            mid = (lo + hi) / 2
            mask = field(origin + dirs * mid)[:, None] <= 0
            lo, hi = np.where(mask, mid, lo), np.where(mask, hi, mid)
        loops.append((origin + dirs * lo).tolist())
    return loops


def render(job):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.device = "CPU"
    s.cycles.samples = 12
    s.cycles.use_denoising = sys.platform == "win32"
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = (
        1000,
        800,
        100,
    )
    s.render.image_settings.file_format = "PNG"
    s.render.image_settings.color_mode = "RGB"
    s.world = bpy.data.worlds.new("Softbox")
    s.world.color = (0.14, 0.18, 0.21)
    arrays = np.load("scene%d.npz" % job["index"], allow_pickle=False)
    clouds = [arrays["arr_%d" % i].reshape(-1, 3) for i in range(len(job["names"]))]
    bounds = np.vstack(clouds)
    centre = (bounds.min(0) + bounds.max(0)) / 2
    unit = 3.2 / max(np.ptp(bounds, axis=0))

    def material(name, color):
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        shader = mat.node_tree.nodes.get("Principled BSDF")
        shader.inputs["Base Color"].default_value = (*color, 1)
        shader.inputs["Roughness"].default_value = 0.37
        return mat

    for name, color, cloud in zip(job["names"], job["colors"], clouds):
        v, idx = np.unique((cloud - centre) * unit, axis=0, return_inverse=True)
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(v.tolist(), [], idx.reshape(-1, 3).tolist())
        mesh.update()
        obj = bpy.data.objects.new(name, mesh)
        s.collection.objects.link(obj)
        mesh.materials.append(
            material(
                name, [(int(color[i : i + 2], 16) / 255) ** 2.2 for i in (1, 3, 5)]
            )
        )
    eye = Vector(job["eye"]).normalized()
    camera = bpy.data.cameras.new("Product")
    camera.type = "ORTHO"
    cam = bpy.data.objects.new("Camera", camera)
    s.collection.objects.link(cam)
    s.camera = cam
    cam.location = eye * 10
    # Match the CAD camera, including both poles where a tracking quaternion
    # can pick the opposite roll and flip the presentation upside down.
    right = Vector((0, 0, 1)).cross(eye)
    if right.length < 0.01:
        right = Vector((1, 0, 0))
    up = eye.cross(right).normalized()
    basis = Matrix((up.cross(eye), up, eye)).transposed()
    q = basis.to_quaternion() @ Quaternion(
        (0, 0, 1), -math.radians(job["roll"])
    )
    cam.rotation_euler = q.to_euler()
    coords = ((bounds - centre) * unit) @ np.asarray(q.to_matrix())
    camera.ortho_scale = float(
        max(2 * np.max(abs(coords[:, 0])), 2.5 * np.max(abs(coords[:, 1]))) * 1.17
    )
    for pos, power in [((-3, -4, 6), 760), ((5, 2, 4), 500), ((-2, 4, 3), 420)]:
        light = bpy.data.lights.new("Softbox", "AREA")
        light.energy = power
        light.size = 5
        lamp = bpy.data.objects.new("Softbox", light)
        s.collection.objects.link(lamp)
        lamp.location = pos
        lamp.rotation_euler = (-Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    s.render.filepath = str(Path("Studio.png").absolute())
    bpy.ops.render.render(write_still=True)
    return dict(
        parts=len(clouds), triangles=len(bounds) // 3, version=bpy.app.version_string
    )


if __name__ == "__main__":
    task = json.loads(Path("task.json").read_text())
    if task["kind"] == "render":
        result = render(task)
    elif task["kind"] == "petal":
        result = dict(sections=petals(np.array(task["rows"])))
    else:
        result = dict(sections=contours(np.array(task["rows"]), task["blend"]))
    Path("result.json").write_text(json.dumps(result, allow_nan=False))
