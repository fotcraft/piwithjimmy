"""Write print-ready STLs: each printed part turned to its print orientation,
standing on z = 0 and centred on the origin.

    python3 design_enclosure/print_files.py            # out/*.stl -> out/print/

Run readable_enclosure.py first so out/ holds the current model.
The camera window is not printed (laser-cut acrylic), so it is left out.
"""
import os
import struct
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "out")
DST = os.path.join(SRC, "print")

# Rotations (proper, det = +1, so triangle winding stays valid)
ID = np.eye(3)
FLIP_X = np.diag([1.0, -1.0, -1.0])                                      # 180 deg about X: front face down
FLANGE_DOWN = np.array([[1.0, 0.0, 0.0], [0.0, 0.0, -1.0], [0.0, 1.0, 0.0]])  # +90 deg about X: side cap flange (min y) down

PARTS = {
    "front": FLIP_X,          # front shell: front face on the bed
    "back": ID,               # back shell: back face on the bed
    "camera_bezel": ID,       # outer face on the bed
    "cap_scan": ID,           # flange side down (domed top up)
    "cap_repeat": FLANGE_DOWN,
    "cap_vol_up": FLANGE_DOWN,
    "cap_vol_down": FLANGE_DOWN,
    "cap_lang": FLANGE_DOWN,
}

DT = np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])


def read_stl(path):
    data = open(path, "rb").read()
    n = struct.unpack("<I", data[80:84])[0]
    if len(data) != 84 + 50 * n:
        raise ValueError(f"{path}: not a binary STL")
    return np.frombuffer(data, dtype=DT, offset=84, count=n).copy()


def write_stl(path, tris, name):
    header = name.encode()[:80].ljust(80, b" ")
    with open(path, "wb") as f:
        f.write(header)
        f.write(struct.pack("<I", len(tris)))
        f.write(tris.tobytes())


def orient(tris, rot):
    v = tris["v"].reshape(-1, 3).astype(np.float64) @ rot.T
    mn, mx = v.min(0), v.max(0)
    v -= np.array([(mn[0] + mx[0]) / 2, (mn[1] + mx[1]) / 2, mn[2]])
    out = tris.copy()
    out["v"] = v.reshape(-1, 3, 3).astype(np.float32)
    out["n"] = (tris["n"].astype(np.float64) @ rot.T).astype(np.float32)
    return out


def bed_area(tris, tol=0.01):
    p = tris["v"].astype(np.float64)
    on_bed = (np.abs(p[:, :, 2]) < tol).all(axis=1)
    a = 0.5 * np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1)
    return a[on_bed].sum()


def main() -> int:
    os.makedirs(DST, exist_ok=True)
    for name, rot in PARTS.items():
        tris = orient(read_stl(os.path.join(SRC, f"{name}.stl")), rot)
        write_stl(os.path.join(DST, f"{name}.stl"), tris, f"Readable {name} (print orientation, mm)")
        v = tris["v"].reshape(-1, 3)
        size = v.max(0) - v.min(0)
        print(f"{name:13s} {size[0]:6.1f} x {size[1]:5.1f} x {size[2]:5.1f} mm   on bed {bed_area(tris):7.1f} mm2")
    return 0


if __name__ == "__main__":
    sys.exit(main())
