"""Xel component studies. Length mm, force N, stress and stiffness N/mm²."""

import base64, json, math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import live
import numpy as np
from scipy.sparse.linalg import eigsh, splu, LinearOperator
from scipy.sparse.csgraph import connected_components
from skfem import MeshHex, Basis, ElementVector, ElementHex1, BilinearForm, asm
from skfem.helpers import ddot, sym_grad
from skfem.models.elasticity import linear_stress, lame_parameters


def check(ok, message):
    if not ok:
        raise ValueError(message)


def encode(x, dtype="<f4"):
    return base64.b64encode(np.asarray(x, dtype=dtype).tobytes()).decode()


def shape(spec):
    import cadquery as cq

    src = cq.importers.importStep("input.step").solids().vals()
    chosen = []
    for part in src:
        box = part.BoundingBox()
        if "center" not in spec or np.linalg.norm(np.array(box.center.toTuple()) - spec["center"]) < 0.2:
            if "volume" not in spec or math.isclose(part.Volume(), spec["volume"], rel_tol=1e-5):
                chosen.append(part)
    check(len(chosen) == 1 and chosen[0].isValid(), "Select one unambiguous checked solid")
    part = chosen[0]
    live.shape("Study component", part)
    b = part.BoundingBox()
    lo = np.array([b.xmin, b.ymin, b.zmin])
    hi = np.array([b.xmax, b.ymax, b.zmax])
    check((hi - lo).min() > 0.05 and (hi - lo).max() < 10000, "Unsupported part size")
    return lo, hi, part.toVtkPolyData(tolerance=0.035, angularTolerance=0.15), part.Volume()


def grid(bounds, counts):
    lo, hi, poly, vol = bounds
    spacing = (hi - lo) / counts
    mesh = MeshHex.init_tensor(*[np.linspace(a, b, n + 1) for a, b, n in zip(lo, hi, counts)])
    if poly is not None:
        from vtkmodules.vtkImagingStencil import vtkPolyDataToImageStencil, vtkImageStencilToImage
        from vtkmodules.util.numpy_support import vtk_to_numpy

        st = vtkPolyDataToImageStencil()
        st.SetInputData(poly)
        st.SetOutputOrigin(*(lo + spacing / 2))
        st.SetOutputSpacing(*spacing)
        st.SetOutputWholeExtent(0, int(counts[0] - 1), 0, int(counts[1] - 1), 0, int(counts[2] - 1))
        conv = vtkImageStencilToImage()
        conv.SetInputConnection(st.GetOutputPort())
        conv.SetInsideValue(1)
        conv.SetOutsideValue(0)
        conv.Update()
        vox = vtk_to_numpy(conv.GetOutput().GetPointData().GetScalars()).reshape(tuple(counts), order="F")
        ids = np.floor((mesh.p[:, mesh.t].mean(1).T - lo) / spacing).astype(int)
        keep = vox[tuple(ids.T)] > 0
        check(keep.sum() >= 12, "Too few material cells")
        mesh = mesh.remove_elements(np.flatnonzero(~keep))
    error = abs(mesh.nelements * spacing.prod() / vol - 1)
    check(error < 0.18, "Mesh misses too much solid volume. Simplify the geometry")
    from scipy.sparse import coo_matrix

    pair = mesh.f2t[:, mesh.f2t[1] >= 0]
    graph = coo_matrix((np.ones(pair.shape[1]), pair), shape=(mesh.nelements,) * 2)
    check(connected_components(graph, directed=False)[0] == 1, "Disconnected voxel regions")
    return mesh, spacing, float(error)


def regions(mesh, spacing, case, q):
    faces = mesh.boundary_facets()
    verts = mesh.facets[:, faces].T
    p = mesh.p.T[verts]
    c = p.mean(1)
    x, y, z = c.T
    normal = np.cross(p[:, 1] - p[:, 0], p[:, 3] - p[:, 0])
    area = np.linalg.norm(normal, axis=1)

    def side(label):
        k = "XYZ".index(label[1])
        edge = mesh.p[k].min() if label[0] == "-" else mesh.p[k].max()
        return (abs(c[:, k] - edge) < 1.0e-5) & (abs(normal[:, k]) > 0)

    if case == "jaw":
        fixed = side("-Z")
        load = (abs(x - 17) < 1e-5) & (abs(normal[:, 0]) > 0) & (z >= 36) & (abs(y) > 6)
        direction = "+X"
        support = "Guide sole clamped. Screw, pad and rail contact omitted"
        patch = "Pad lands above Z 36 mm, outward"
    elif case == "roof":
        axle = q.get("axleHeight", 13)
        fixed = (
            (np.hypot(abs(x) - 27, z - axle) < 5.5) & (z > axle) & (abs(y) < 11) & (abs(normal[:, 2]) > 0)
        )
        check(np.any(fixed & (x < 0)) and np.any(fixed & (x > 0)), "Missing axle seats")
        load = side("+Z") & (abs(x) < 10)
        direction = "-Z"
        support = "Upper lands of both axle bores clamped. Wheel and axle compliance omitted"
        patch = "Centre of roof, |X| under 10 mm"
    else:
        fixed = side(q["fixed"])
        load = side(q["loaded"])
        direction = q["direction"]
        support = q["fixed"] + " extreme plane clamped"
        patch = q["loaded"] + " extreme plane, distributed traction"
    check(fixed.any() and load.any(), "Load or support misses the mesh")
    check(not np.intersect1d(verts[fixed], verts[load]).size, "Load and support overlap")
    sign = 1 if direction[0] == "+" else -1
    force = np.eye(3)["XYZ".index(direction[1])] * sign * q["newtons"]
    nodal = np.zeros(mesh.nvertices)
    np.add.at(nodal, verts[load], area[load, None] / (4 * area[load].sum()))
    return (
        dict(
            support=support,
            patch=patch,
            direction=direction,
            force=force.tolist(),
            fixedArea=float(area[fixed].sum()),
            loadArea=float(area[load].sum()),
            fixedCenter=np.average(c[fixed], 0, weights=area[fixed]).tolist(),
            supportCenters=[
                np.average(c[region], 0, weights=area[region]).tolist()
                for region in ([fixed & (x < 0), fixed & (x > 0)] if case == "roof" else [fixed])
            ],
            loadCenter=np.average(c[load], 0, weights=area[load]).tolist(),
        ),
        np.unique(verts[fixed]),
        (nodal[:, None] * force).ravel(),
        faces,
    )


def solve(bounds, n, case, q, view=False):
    if case == "jaw":
        lo = bounds[0].copy()
        h = 24 / n[0]
        extra = max(0, math.ceil((17 - lo[0] - 1e-5) / h))
        lo[0] = 17 - extra * h
        bounds = (lo, bounds[1], bounds[2], bounds[3])
        n[0] += extra
    mesh, h, err = grid(bounds, n)
    out, clamped, F, faces = regions(mesh, h, case, q)
    base = Basis(mesh, ElementVector(ElementHex1()), intorder=2)
    normal = "XYZ".index(q["layers"])
    weights = np.ones(3)
    weights[normal] = q["ratio"] ** 0.25
    A = (weights[:, None] * weights[None, :])[:, :, None, None]
    material = linear_stress(*lame_parameters(q["E"], q["nu"]))
    # Congruent stiffness scaling preserves elastic symmetry. The specified axis
    # has E_normal/E_inplane = ratio and transverse shear scales with sqrt(ratio).
    centers = mesh.p[:, mesh.t].mean(1)
    soft = (abs(centers[0] - 60) < 2) if case == "joined" else np.zeros(mesh.nelements, dtype=bool)
    seam = np.where(soft, q.get("seamRatio", 1.0), 1.0)[:, None]

    def stress(u):
        return A * material(A * sym_grad(u)) * seam

    @BilinearForm
    def elasticity(u, v, w):
        return ddot(stress(u), sym_grad(v))

    K = asm(elasticity, base).tocsr()
    fixed = base.nodal_dofs[:, clamped].ravel()
    free = np.setdiff1d(np.arange(base.N), fixed)
    kr = K[free][:, free].tocsc()
    lu = splu(kr, permc_spec="MMD_AT_PLUS_A")
    U = np.zeros(base.N)
    U[free] = lu.solve(F[free])
    R = K @ U - F
    residual = np.linalg.norm(R[free]) / q["newtons"]
    reaction = R.reshape(-1, 3).sum(0)
    check(
        residual < 1e-6 and np.linalg.norm(reaction + out["force"]) < 1e-5 * q["newtons"],
        "Equilibrium check failed",
    )
    S = stress(base.interpolate(U))

    @BilinearForm
    def geometric(u, v, w):
        return np.einsum("ij...,jk...,ik...->...", u.grad, S, v.grad, optimize=True)

    G = asm(geometric, base).tocsr()[free][:, free]
    inv = LinearOperator(kr.shape, matvec=lu.solve)
    mode = None
    # Largest positive eigenvalue of -G phi = mu K phi gives 1/lambda.
    # Avoid looking for a positive eigenpair under purely tensile prestress.
    principal = np.linalg.eigvalsh(S.transpose(2, 3, 0, 1))
    if principal.min() < -max(1.0e-9, abs(principal).max() * 1.0e-7):
        eig, V = eigsh(
            -G,
            k=1,
            M=kr,
            Minv=inv,
            which="LA",
            tol=1e-7,
            maxiter=300,
            v0=np.random.default_rng(42).standard_normal(len(free)),
        )
        if eig[0] > 1.0e-11:
            factor = 1 / float(eig[0])
            kphi = kr @ V[:, 0]
            gphi = G @ V[:, 0]
            eigenResidual = np.linalg.norm(kphi + factor * gphi) / np.linalg.norm(kphi)
            check(eigenResidual < 1e-4, "Unresolved buckling mode")
            mode = np.zeros(base.N)
            mode[free] = V[:, 0]
            mode = mode.reshape(-1, 3)
            mode /= np.linalg.norm(mode, axis=1).max()
            out.update(factor=factor, criticalN=factor * q["newtons"], eigenResidual=float(eigenResidual))
    if mode is None:
        out.update(factor=None, criticalN=None)
    dev = S - np.einsum("ii...->...", S) * np.eye(3)[:, :, None, None] / 3
    vm = np.sqrt(1.5 * np.square(dev).sum((0, 1))).max(1)
    vm95 = float(np.percentile(vm, 95))
    d = U.reshape(-1, 3)
    mag = np.linalg.norm(d, axis=1)
    out.update(
        elements=int(mesh.nelements),
        dofs=int(base.N),
        spacing=h.tolist(),
        volumeError=err,
        peak=float(vm.max()),
        p95=vm95,
        layerTension=float(max(0, S[normal, normal].max())),
        displacement=float(mag.max()),
        loadDisplacement=float(F @ U / q["newtons"]),
        peakLocation=centers[:, vm.argmax()].tolist(),
        reaction=reaction.tolist(),
        residual=float(residual),
    )
    if case == "beam":
        # Probe the interior section away from the clamped end. Compare Sxx
        # at a real integration point, not von Mises at a different location.
        x, y, z = base.global_coordinates()
        probe = np.unravel_index(((x - 50) ** 2 + (y - 5) ** 2 + (z - 8) ** 2).argmin(), x.shape)
        out["probe"] = dict(x=float(x[probe]), z=float(z[probe]), sigmaXX=float(S[0, 0][probe]))
    if soft.any():
        out["seamPeak"] = float(vm[soft].max())
    if view:
        quads = mesh.facets[:, faces].T
        triangles = quads[:, [[0, 1, 2], [0, 2, 3]]].reshape(-1, 3)
        visibleStress = np.repeat(vm[mesh.f2t[0, faces]], 2)
        field = dict(
            vertices=encode(mesh.p.T),
            faces=encode(triangles, "<u4"),
            disp=encode(d),
            stress=encode(visibleStress),
            travel=encode(mag[triangles].mean(1)),
            mode=encode(mode) if mode is not None else None,
            amplitude=encode(np.linalg.norm(mode, axis=1)[triangles].mean(1)) if mode is not None else None,
        )
        Path("field.json").write_text(json.dumps(field))
    return out


def study(q):
    case = q.get("case", "solid")
    check(case in ("solid", "jaw", "roof", "beam", "column", "panel", "joined"), "Unknown study")
    for key, lo, hi in [
        ("newtons", 0.001, 1e6),
        ("E", 1, 5e5),
        ("nu", 0, 0.49),
        ("ratio", 0.05, 1),
        ("allowable", 0.01, 5000),
        ("layerLimit", 0.01, 5000),
    ]:
        check(type(q[key]) in (int, float) and lo <= q[key] <= hi, "Invalid " + key)
    check(
        q["layers"] in ("X", "Y", "Z") and q["material"] in ("PLA", "PETG", "ABS", "Custom"),
        "Specify material and layer normal",
    )
    for k in ("fixed", "loaded", "direction"):
        check(q[k] in ("+X", "-X", "+Y", "-Y", "+Z", "-Z"), "Invalid axis")
    if case in ("beam", "column", "panel", "joined"):
        panel = case in ("panel", "joined")
        dims = np.array([120.0, 40.0, 6.0] if panel else [100.0, 10.0, 8.0])
        bounds = (np.zeros(3), dims, None, dims.prod())
        sizes = ([30, 6, 3], [60, 8, 4]) if not panel else ([30, 8, 3], [60, 10, 4])
        q.update(fixed="-X", loaded="+X", direction="-X" if case == "column" else "-Z")
        if case == "joined":
            if "seamRatio" not in q:
                return dict(
                    status="inconclusive",
                    reason="Specify seamRatio for a bonded layer. No connector stiffness assumed.",
                    assumptions=q,
                )
            check(
                type(q["seamRatio"]) in (int, float) and 0.001 <= q["seamRatio"] <= 1,
                "Invalid seam stiffness",
            )
            # Keep both boundaries of the 4 mm seam on element faces.
            sizes = ([60, 6, 2], [60, 10, 4])
        if case == "panel":
            sizes = ([60, 6, 2], [60, 10, 4])
    else:
        bounds = shape(q)
        lengths = bounds[1] - bounds[0]
        if case == "jaw":
            # Use the same bore and pad grid for all web sizes.
            lengths[0] = 24
        sizes = []
        targets = (820, 2600, 5200) if case in ("jaw", "roof") else (820, 2600)
        for target in targets:
            count = np.maximum(3, np.round(lengths * (target / lengths.prod()) ** (1 / 3))).astype(int)
            check(
                count.prod() <= (6000 if case in ("jaw", "roof") else 4200) and max(count) <= 100,
                "Aspect ratio exceeds the local mesh limit",
            )
            sizes.append(count)
    if case == "roof" and q.get("axleHeight") == 15:
        sizes = ([33, 9, 9], [48, 12, 12], [50, 14, 13])
    if case in ("jaw", "roof"):
        q.update(
            fixed="sole" if case == "jaw" else "two upper axle seats",
            loaded="pad lands" if case == "jaw" else "roof centre",
            direction="+X" if case == "jaw" else "-Z",
        )
    levels = []
    for i, count in enumerate(sizes):
        live.emit("Solving mesh " + str(i + 1) + " of " + str(len(sizes)))
        levels.append(solve(bounds, np.array(count), case, q, i == len(sizes) - 1))
    live.emit("Comparing mesh results")
    coarse, final = levels[-2:]
    delta = {
        k: abs(coarse[k] - final[k]) / max(abs(final[k]), 1e-12)
        if None not in (coarse[k], final[k])
        else None
        for k in ("displacement", "p95", "peak", "factor")
    }
    limits = [
        "Linear elastic component estimate. No contact, nonlinear collapse, fatigue or print defects."
    ]
    if q.get("splitPresent"):
        limits.append("Intact original only. Split parts, seams and fasteners are not simulated.")
    if case in ("jaw", "roof", "joined") or q.get("assembly"):
        limits.append(
            "Connection strength inconclusive. No verified thread, bearing, seam or fastener capacity."
        )
    if any(v is None or v > 0.15 for v in delta.values()):
        limits.append(
            "Mesh sensitivity exceeds 15% or the positive mode is unresolved. Treat magnitudes as inconclusive."
        )
    if final["displacement"] > 0.05 * min(bounds[1] - bounds[0]):
        limits.append("Large deflection. Linear results may be invalid.")
    if final["peak"] > q["allowable"] or final["layerTension"] > q["layerLimit"]:
        limits.append("Assumed stress threshold exceeded.")
    ratio = min(
        q["allowable"] / max(final["peak"], 1e-12), q["layerLimit"] / max(final["layerTension"], 1e-12)
    )
    if final["factor"] is not None and final["factor"] > ratio:
        limits.append(
            "A stress threshold precedes ideal buckling. The eigenvalue is not a usable capacity."
        )
    if final["factor"] is not None and final["factor"] <= 1:
        limits.append("Applied load reaches the ideal linear instability.")
    return dict(
        status="screening",
        assumptions=q,
        initial=levels[0] if len(levels) > 2 else None,
        coarse=coarse,
        fine=final,
        relativeChange=delta,
        limits=limits,
        strength="inconclusive",
        stressThresholdMultiplier=ratio,
        connections=[
            dict(item=k, status="inconclusive", reason=v)
            for k, v in {
                "jaw": [
                    ("Spindle threads", "No thread bearing or stripping law"),
                    ("Pad dovetail", "No contact or friction law"),
                    ("Guide", "Ideal clamp only"),
                ],
                "roof": [
                    ("Axle bearings", "Ideal seats, no bearing or axle stiffness"),
                    ("Wheel retention", "Kinematic capture only"),
                ],
                "joined": [("Panel seam", "Equivalent bonded band, no separation or fastener model")],
            }.get(case, [("Joint or fastener", "No preload or contact law")] if q.get("assembly") else [])
        ],
        solver="scikit-fem 12.0.2 / SciPy 1.17.0 · Hex8 · full integration",
        units="N, mm, MPa. Mode normalized to unit peak, not displacement.",
    )


if __name__ == "__main__":
    try:
        result = study(json.load(sys.stdin))
        print(json.dumps(result, allow_nan=False))
    except Exception as e:
        print(json.dumps(dict(status="rejected", reason=str(e)[:320])))
