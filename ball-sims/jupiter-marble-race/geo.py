"""Meshes for the Jupiter set, as lowpoly-gl parts with smooth normals: the orbit track, the planet, the face
marbles, the finish arch and the moons. Also the track's centre line, its frames and arc length (the race and the
cameras use the same curve)."""
import math
import numpy as np


def hexrgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], float) ** 2.2   # linear


# --- grid -> triangle soup ----------------------------------------------------------------------------------------
def grid_part(P, C=None, UV=None, wrap_u=False, wrap_v=False):
    """P: (nu, nv, 3) grid of points. Returns a lowpoly-gl part dict with smooth normals."""
    P = np.asarray(P, float); nu, nv = P.shape[:2]
    du = np.roll(P, -1, 0) - np.roll(P, 1, 0) if wrap_u else np.gradient(P, axis=0)
    dv = np.roll(P, -1, 1) - np.roll(P, 1, 1) if wrap_v else np.gradient(P, axis=1)
    N = np.cross(du, dv); ln = np.linalg.norm(N, axis=2, keepdims=True)
    N = N / np.maximum(ln, 1e-12)
    if C is None:
        C = np.ones((nu, nv, 3))
    C = np.broadcast_to(np.asarray(C, float), (nu, nv, 3))
    if UV is None:
        UV = np.zeros((nu, nv, 2))
    iu = np.arange(nu if wrap_u else nu - 1); iv = np.arange(nv if wrap_v else nv - 1)
    a_u, a_v = np.meshgrid(iu, iv, indexing="ij")
    b_u, b_v = (a_u + 1) % nu, (a_v + 1) % nv
    quads = [(a_u, a_v), (b_u, a_v), (b_u, b_v), (a_u, b_v)]
    tri = [quads[0], quads[1], quads[2], quads[0], quads[2], quads[3]]
    def take(A):
        return np.stack([A[u, v] for u, v in tri], 2).reshape(-1, A.shape[-1])
    pos, nrm, col, uv = take(P), take(N), take(C), take(UV)
    # one triangle order per quad: (a,b,c),(a,c,d) -> reshape so the 6 vertices of a quad are consecutive
    return dict(pos=pos.astype("f4"), nrm=nrm.astype("f4"), uv=uv.astype("f4"), col=col.astype("f4"))


def join(*parts):
    return {k: np.concatenate([p[k] for p in parts]) for k in ("pos", "nrm", "uv", "col")}


def sphere(r=1.0, nu=64, nv=32):
    """UV sphere, Z up; u = 0.5 faces local +X (the marble's 'front'), v = 0 at the bottom."""
    u = np.linspace(0, 1, nu + 1); v = np.linspace(0, 1, nv + 1)
    U, V = np.meshgrid(u, v, indexing="ij")
    ph = (U - 0.5) * 2 * math.pi; th = (V - 0.5) * math.pi
    P = r * np.stack([np.cos(th) * np.cos(ph), np.cos(th) * np.sin(ph), np.sin(th)], -1)
    part = grid_part(P, UV=np.stack([U, V], -1))
    part["nrm"] = (part["pos"] / np.linalg.norm(part["pos"], axis=1, keepdims=True)).astype("f4")
    return part


# --- the orbit track ----------------------------------------------------------------------------------------------
class Track:
    """A closed ribbon around the planet. s is arc length; frame(s) gives T (forward), B (right), N (road normal)."""

    def __init__(self, S, n=6000):
        th = np.linspace(0, 2 * math.pi, n, endpoint=False)
        r = S.TRACK_R + 1.3 * np.sin(3 * th + 0.4) + 0.4 * np.sin(7 * th)
        z = 2.6 * np.sin(2 * th) + 0.8 * np.sin(5 * th + 1.0)
        P = np.stack([r * np.cos(th), r * np.sin(th), z], 1)
        seg = np.linalg.norm(np.roll(P, -1, 0) - P, axis=1)
        self.s = np.concatenate([[0], np.cumsum(seg)])[:-1]
        self.L = float(seg.sum())
        self.P = P
        T = np.roll(P, -1, 0) - np.roll(P, 1, 0); T /= np.linalg.norm(T, axis=1, keepdims=True)
        # bank gently into the turns: tilt the up vector toward the centre of curvature
        K = np.roll(T, -1, 0) - np.roll(T, 1, 0)
        K -= (K * T).sum(1, keepdims=True) * T
        up = np.array([0, 0, 1.0]) + 0.9 * K / np.maximum(np.linalg.norm(K, axis=1, keepdims=True), 1e-9) * \
            np.clip(np.linalg.norm(K, axis=1, keepdims=True) * 40, 0, 0.35)
        B = np.cross(T, up); B /= np.linalg.norm(B, axis=1, keepdims=True)
        N = np.cross(B, T)
        for A in (B, N):                                   # smooth the frame so the road doesn't twitch
            for _ in range(40):
                A[:] = 0.25 * np.roll(A, 1, 0) + 0.5 * A + 0.25 * np.roll(A, -1, 0)
        B /= np.linalg.norm(B, axis=1, keepdims=True)
        N = np.cross(B, T); N /= np.linalg.norm(N, axis=1, keepdims=True)
        self.T, self.B, self.N = T, B, N

    def _i(self, s):
        s = np.mod(np.asarray(s, float), self.L)
        i = np.searchsorted(self.s, s, side="right") - 1
        j = (i + 1) % len(self.s)
        s1 = np.where(j == 0, self.L, self.s[j])
        f = (s - self.s[i]) / np.maximum(s1 - self.s[i], 1e-9)
        return i, j, f[..., None]

    def point(self, s):
        i, j, f = self._i(s)
        return self.P[i] * (1 - f) + self.P[j] * f

    def frame(self, s):
        i, j, f = self._i(s)
        out = []
        for A in (self.T, self.B, self.N):
            a = A[i] * (1 - f) + A[j] * f
            out.append(a / np.linalg.norm(a, axis=-1, keepdims=True))
        return out

    def at(self, s, lane=0.0, lift=0.0):
        T, B, N = self.frame(s)
        return self.point(s) + B * np.asarray(lane, float)[..., None] + N * np.asarray(lift, float)[..., None]

    # meshes
    def parts(self, S):
        n = 2400
        ss = np.linspace(0, self.L, n, endpoint=False)
        C, (T, B, N) = self.point(ss), self.frame(ss)
        w = S.TRACK_W / 2
        # cross-section (b, n): lip, wall top, wall foot, road ..., wall foot, wall top, lip
        prof = [(-w - 0.10, S.WALL_H), (-w - 0.03, S.WALL_H * 0.55), (-w, 0.0)]
        prof += [(-w + 2 * w * k / 10, 0.0) for k in range(1, 10)]
        prof += [(w, 0.0), (w + 0.03, S.WALL_H * 0.55), (w + 0.10, S.WALL_H)]
        b = np.array([p[0] for p in prof]); h = np.array([p[1] for p in prof])
        G = C[:, None] + B[:, None] * b[None, :, None] + N[:, None] * h[None, :, None]
        road, wall = hexrgb(S.COL_ROAD), hexrgb(S.COL_WALL)
        col = np.where((np.abs(b) < w - 1e-6)[None, :, None], road, wall)
        col = np.broadcast_to(col, G.shape).copy()
        surf = grid_part(G, col, wrap_u=True)
        # a thin underside so the ribbon has a back when seen from below
        under = grid_part(G[:, ::-1] - N[:, None] * 0.03, np.broadcast_to(hexrgb("#3A2E33"), G.shape), wrap_u=True)
        # centre dashes
        dashes = []
        for s0 in np.arange(0, self.L - S.DASH_LEN, S.DASH_EVERY):
            sq = np.linspace(s0, s0 + S.DASH_LEN, 4)
            c, (_, bb, nn) = self.point(sq), self.frame(sq)
            Q = np.stack([c - bb * S.DASH_W / 2 + nn * 0.004, c + bb * S.DASH_W / 2 + nn * 0.004], 1)
            dashes.append(grid_part(Q, np.broadcast_to(hexrgb(S.COL_DASH), Q.shape)))
        return {"track": join(surf, under), "dashes": join(*dashes)}

    def arch(self, S, s=0.0, tube=0.075):
        """Finish arch: a half torus standing across the road at s."""
        c, (T, B, N) = self.point(s), self.frame(s)
        R = S.TRACK_W / 2 + 0.12
        a = np.linspace(0, math.pi, 64); k = np.linspace(0, 2 * math.pi, 20)
        A, K = np.meshgrid(a, k, indexing="ij")
        ring = c + R * (np.cos(A)[..., None] * B + np.sin(A)[..., None] * N)
        rad = np.cos(A)[..., None] * B + np.sin(A)[..., None] * N
        P = ring + tube * (np.cos(K)[..., None] * rad + np.sin(K)[..., None] * T)
        return grid_part(P, np.broadcast_to(hexrgb(S.COL_ARCH), P.shape), wrap_v=True)


def rot(axis, ang):
    axis = np.asarray(axis, float); axis = axis / np.linalg.norm(axis)
    x, y, z = axis; c, s = math.cos(ang), math.sin(ang); C = 1 - c
    return np.array([[c + x * x * C, x * y * C - z * s, x * z * C + y * s],
                     [y * x * C + z * s, c + y * y * C, y * z * C - x * s],
                     [z * x * C - y * s, z * y * C + x * s, c + z * z * C]])


def marble_matrix(track, s, lane, r, spin_offset=0.0):
    """4x4 model matrix of a rolling marble: the face (local +X) starts facing forward and rolls with distance."""
    T, B, N = track.frame(s)
    p = track.point(s) + B * lane + N * r
    F = np.stack([T, -B, N], 1)                       # local x -> T, y -> left, z -> N
    R = rot(-B, s / r + spin_offset) @ F
    M = np.eye(4); M[:3, :3] = R * r; M[:3, 3] = p
    return M
