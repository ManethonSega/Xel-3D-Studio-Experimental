"""Private, bounded, disposable mesh stream. All positions are in assembly mm."""
import json
import os
from pathlib import Path
import time
import uuid

root = Path(os.environ["XEL_FEED"]) if os.environ.get("XEL_FEED") else None


def emit(label, mesh=None, **info):
    if not root:
        return
    if mesh is not None:
        import numpy as np
        tri = np.asarray(mesh, dtype="<f4")
        if (tri.ndim == 3 and tri.shape[1:] == (3, 3) and 0 < tri.nbytes <= 4 << 20
                and np.isfinite(tri).all()
                and sum(p.stat().st_size for p in root.glob("*.bin")) + tri.nbytes <= 24 << 20):
            info["frame"] = uuid.uuid4().hex
            (root / (info["frame"] + ".bin")).write_bytes(tri.tobytes())
        else:
            label += " (preview size limit)"
    with (root / "events").open("ab") as log:
        log.write((json.dumps(dict(label=label, **info)) + "\n").encode())
    flag = root / "paused"
    while (root / "pause").exists() and not (root / "gate").exists():
        if not flag.exists():
            flag.touch()
        time.sleep(0.15)
    flag.unlink(missing_ok=True)
    if (root / "gate/cancel").exists():
        raise ValueError("Build cancelled")


def shape(label, solid, **info):
    if not root:
        return
    import numpy as np
    # Open CASCADE caches tessellations. Never change the manufacturing shape.
    try:
        pts, tris = solid.copy().tessellate(0.12, 0.26)
        mesh = np.array([v.toTuple() for v in pts])[np.asarray(tris)]
    except Exception:
        mesh = None
    emit(label, mesh, **info)
