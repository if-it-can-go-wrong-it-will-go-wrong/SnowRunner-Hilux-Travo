import numpy as np


def unit(a):
    return a / np.linalg.norm(a)


def prism(center, dims, frame=np.eye(3)):
    # Every face has separate render vertices. No overlap with collision or exterior surfaces.
    pts = []
    for i in range(3):
        j, k = (i + 1) % 3, (i + 2) % 3
        for s in (-1, 1):
            corners = []
            for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                p = np.zeros(3)
                p[i] = s
                p[j] = u
                p[k] = v * s
                corners.append((p * dims * 0.5) @ frame + center)
            for a, b, c in [(0, 1, 2), (2, 3, 0)]:
                pts.append([corners[a], corners[b], corners[c]])
    return np.asarray(pts)
