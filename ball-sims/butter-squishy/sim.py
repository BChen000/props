"""The butter squishy simulation: an XPBD soft body (edge + tet-volume constraints, plastic edges) for the
creamy filling, and the wax coat as Voronoi shards. An intact shard follows the surface and stiffens the
skin under it. When the skin under it bends past its limit it cracks: it turns rigid and rides the surface
(tilted a little, so the crack shows), then pops off as a free rigid body (XPBD, point contacts) that slides
down the butter and lands on the board, where it falls asleep and becomes part of a heightfield the next
shards land on. Fingers are kinematic capsules from choreo.py.
Run:  python3 sim.py   -> build/sim.npz   (~5-10 min on 2 cores)"""
import os, sys, time, math, json
import numpy as np
import numba as nb
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import settings as C
import geom as G
import importlib
CH = importlib.import_module(C.CHOREO)

G_ACC = 9.81
G_SOFT = 1.2
HF_CELL = 0.0008
HF_X0, HF_Y0 = -0.20, -0.16
HF_NX, HF_NY = 500, 400
HASH_CELL = 0.004
HASH_O = np.array([-0.16, -0.12, -0.02])
HASH_D = np.array([80, 60, 40])


# ---------------- soft body ----------------
@nb.njit(cache=True, fastmath=True)
def seg_closest(p, a, b):
    ab0, ab1, ab2 = b[0] - a[0], b[1] - a[1], b[2] - a[2]
    L2 = ab0 * ab0 + ab1 * ab1 + ab2 * ab2
    t = ((p[0] - a[0]) * ab0 + (p[1] - a[1]) * ab1 + (p[2] - a[2]) * ab2) / max(L2, 1e-18)
    t = min(1.0, max(0.0, t))
    return t


@nb.njit(cache=True, fastmath=True)
def soft_substep(x, v, xo, w, E, L0, ecomp, T, V0, vcomp, caps_a, caps_b, dt, damp, gmu, fmu, coat_t, contact):
    N = x.shape[0]
    fd = math.exp(-damp * dt)
    for i in range(N):
        xo[i, 0] = x[i, 0]; xo[i, 1] = x[i, 1]; xo[i, 2] = x[i, 2]
        if w[i] > 0:
            v[i, 2] -= G_SOFT * dt
            v[i, 0] *= fd; v[i, 1] *= fd; v[i, 2] *= fd
            x[i, 0] += v[i, 0] * dt; x[i, 1] += v[i, 1] * dt; x[i, 2] += v[i, 2] * dt
    idt2 = 1.0 / (dt * dt)
    for e in range(E.shape[0]):
        i = E[e, 0]; j = E[e, 1]
        d0 = x[i, 0] - x[j, 0]; d1 = x[i, 1] - x[j, 1]; d2 = x[i, 2] - x[j, 2]
        L = math.sqrt(d0 * d0 + d1 * d1 + d2 * d2)
        if L < 1e-12:
            continue
        Cc = L - L0[e]
        den = w[i] + w[j] + ecomp[e] * idt2
        dl = -Cc / den
        d0 /= L; d1 /= L; d2 /= L
        x[i, 0] += w[i] * d0 * dl; x[i, 1] += w[i] * d1 * dl; x[i, 2] += w[i] * d2 * dl
        x[j, 0] -= w[j] * d0 * dl; x[j, 1] -= w[j] * d1 * dl; x[j, 2] -= w[j] * d2 * dl
    g = np.zeros((4, 3))
    for t in range(T.shape[0]):
        i0 = T[t, 0]; i1 = T[t, 1]; i2 = T[t, 2]; i3 = T[t, 3]
        a0 = x[i1, 0] - x[i0, 0]; a1 = x[i1, 1] - x[i0, 1]; a2 = x[i1, 2] - x[i0, 2]
        b0 = x[i2, 0] - x[i0, 0]; b1 = x[i2, 1] - x[i0, 1]; b2 = x[i2, 2] - x[i0, 2]
        c0 = x[i3, 0] - x[i0, 0]; c1 = x[i3, 1] - x[i0, 1]; c2 = x[i3, 2] - x[i0, 2]
        vol = (a0 * (b1 * c2 - b2 * c1) - a1 * (b0 * c2 - b2 * c0) + a2 * (b0 * c1 - b1 * c0)) / 6.0
        # d vol / d x3 = (x1-x0) x (x2-x0) / 6 ; d/dx1 = (x2-x0) x (x3-x0) / 6 ; d/dx2 = (x3-x0) x (x1-x0) / 6
        g[1, 0] = (b1 * c2 - b2 * c1) / 6; g[1, 1] = (b2 * c0 - b0 * c2) / 6; g[1, 2] = (b0 * c1 - b1 * c0) / 6
        g[2, 0] = (c1 * a2 - c2 * a1) / 6; g[2, 1] = (c2 * a0 - c0 * a2) / 6; g[2, 2] = (c0 * a1 - c1 * a0) / 6
        g[3, 0] = (a1 * b2 - a2 * b1) / 6; g[3, 1] = (a2 * b0 - a0 * b2) / 6; g[3, 2] = (a0 * b1 - a1 * b0) / 6
        for k in range(3):
            g[0, k] = -(g[1, k] + g[2, k] + g[3, k])
        den = vcomp * idt2
        ids = (i0, i1, i2, i3)
        for m in range(4):
            den += w[ids[m]] * (g[m, 0] ** 2 + g[m, 1] ** 2 + g[m, 2] ** 2)
        dl = -(vol - V0[t]) / den
        for m in range(4):
            q = ids[m]
            x[q, 0] += w[q] * g[m, 0] * dl; x[q, 1] += w[q] * g[m, 1] * dl; x[q, 2] += w[q] * g[m, 2] * dl
    K = caps_a.shape[0]
    p = np.zeros(3)
    for i in range(N):
        if x[i, 2] < 0.0:
            pen = -x[i, 2]
            x[i, 2] = 0.0
            dx = x[i, 0] - xo[i, 0]; dy = x[i, 1] - xo[i, 1]
            dn = math.sqrt(dx * dx + dy * dy)
            if dn < gmu * pen * 8.0:
                x[i, 0] = xo[i, 0]; x[i, 1] = xo[i, 1]
            else:
                x[i, 0] -= dx * 0.5; x[i, 1] -= dy * 0.5
        for k in range(K):
            if caps_b[k, 6] <= 0:
                continue
            r = caps_b[k, 6] + coat_t
            p[0] = x[i, 0]; p[1] = x[i, 1]; p[2] = x[i, 2]
            tb = seg_closest(p, caps_b[k, 0:3], caps_b[k, 3:6])
            q0 = caps_b[k, 0] + (caps_b[k, 3] - caps_b[k, 0]) * tb
            q1 = caps_b[k, 1] + (caps_b[k, 4] - caps_b[k, 1]) * tb
            q2 = caps_b[k, 2] + (caps_b[k, 5] - caps_b[k, 2]) * tb
            d0 = p[0] - q0; d1 = p[1] - q1; d2 = p[2] - q2
            dd = math.sqrt(d0 * d0 + d1 * d1 + d2 * d2)
            if dd < r and dd > 1e-9:
                n0 = d0 / dd; n1 = d1 / dd; n2 = d2 / dd
                push = min(r - dd, 0.0015)
                x[i, 0] += n0 * push; x[i, 1] += n1 * push; x[i, 2] += n2 * push
                contact[k] += push
                m0 = q0 - (caps_a[k, 0] + (caps_a[k, 3] - caps_a[k, 0]) * tb)
                m1 = q1 - (caps_a[k, 1] + (caps_a[k, 4] - caps_a[k, 1]) * tb)
                m2 = q2 - (caps_a[k, 2] + (caps_a[k, 5] - caps_a[k, 2]) * tb)
                r0 = x[i, 0] - xo[i, 0] - m0; r1 = x[i, 1] - xo[i, 1] - m1; r2 = x[i, 2] - xo[i, 2] - m2
                rn = r0 * n0 + r1 * n1 + r2 * n2
                t0 = r0 - rn * n0; t1 = r1 - rn * n1; t2 = r2 - rn * n2
                x[i, 0] -= t0 * fmu; x[i, 1] -= t1 * fmu; x[i, 2] -= t2 * fmu
    vmax = 0.6
    for i in range(N):
        if w[i] > 0:
            v[i, 0] = min(vmax, max(-vmax, (x[i, 0] - xo[i, 0]) / dt))
            v[i, 1] = min(vmax, max(-vmax, (x[i, 1] - xo[i, 1]) / dt))
            v[i, 2] = min(vmax, max(-vmax, (x[i, 2] - xo[i, 2]) / dt))


@nb.njit(cache=True, fastmath=True)
def plastic_edges(x, E, L0, ylim, L0o, rec):
    flow = 0.0
    for e in range(E.shape[0]):
        i = E[e, 0]; j = E[e, 1]
        d0 = x[i, 0] - x[j, 0]; d1 = x[i, 1] - x[j, 1]; d2 = x[i, 2] - x[j, 2]
        L = math.sqrt(d0 * d0 + d1 * d1 + d2 * d2)
        eps = L / L0[e] - 1.0
        y = ylim[e]
        if eps > y:
            n = L / (1.0 + y)
            flow += n - L0[e]
            L0[e] = n
        elif eps < -y:
            n = L / (1.0 - y)
            flow += L0[e] - n
            L0[e] = n
        L0[e] += (L0o[e] - L0[e]) * rec
    return flow


# ---------------- spatial hash of the butter surface ----------------
@nb.njit(cache=True)
def build_hash(P, origin, cell, dims):
    n = P.shape[0]
    nc = dims[0] * dims[1] * dims[2]
    key = np.empty(n, np.int64)
    cnt = np.zeros(nc + 1, np.int64)
    for i in range(n):
        ix = min(dims[0] - 1, max(0, int((P[i, 0] - origin[0]) / cell)))
        iy = min(dims[1] - 1, max(0, int((P[i, 1] - origin[1]) / cell)))
        iz = min(dims[2] - 1, max(0, int((P[i, 2] - origin[2]) / cell)))
        k = (ix * dims[1] + iy) * dims[2] + iz
        key[i] = k
        cnt[k + 1] += 1
    for k in range(nc):
        cnt[k + 1] += cnt[k]
    fill = cnt[:-1].copy()
    items = np.empty(n, np.int64)
    for i in range(n):
        items[fill[key[i]]] = i
        fill[key[i]] += 1
    return cnt, items


@nb.njit(cache=True, fastmath=True)
def nearest_surface(p, P, cnt, items, origin, cell, dims, rmax):
    ix = int((p[0] - origin[0]) / cell); iy = int((p[1] - origin[1]) / cell); iz = int((p[2] - origin[2]) / cell)
    best = -1
    bd = rmax * rmax
    for a in range(ix - 1, ix + 2):
        if a < 0 or a >= dims[0]:
            continue
        for b in range(iy - 1, iy + 2):
            if b < 0 or b >= dims[1]:
                continue
            for c in range(iz - 1, iz + 2):
                if c < 0 or c >= dims[2]:
                    continue
                k = (a * dims[1] + b) * dims[2] + c
                for m in range(cnt[k], cnt[k + 1]):
                    j = items[m]
                    d0 = p[0] - P[j, 0]; d1 = p[1] - P[j, 1]; d2 = p[2] - P[j, 2]
                    dd = d0 * d0 + d1 * d1 + d2 * d2
                    if dd < bd:
                        bd = dd
                        best = j
    return best


# ---------------- rigid shards ----------------
@nb.njit(cache=True, fastmath=True)
def qmul(a, b):
    return np.array([a[0] * b[0] - a[1] * b[1] - a[2] * b[2] - a[3] * b[3],
                     a[0] * b[1] + a[1] * b[0] + a[2] * b[3] - a[3] * b[2],
                     a[0] * b[2] - a[1] * b[3] + a[2] * b[0] + a[3] * b[1],
                     a[0] * b[3] + a[1] * b[2] - a[2] * b[1] + a[3] * b[0]])


@nb.njit(cache=True, fastmath=True)
def qmat(q):
    w, x, y, z = q[0], q[1], q[2], q[3]
    R = np.empty((3, 3))
    R[0, 0] = 1 - 2 * (y * y + z * z); R[0, 1] = 2 * (x * y - z * w); R[0, 2] = 2 * (x * z + y * w)
    R[1, 0] = 2 * (x * y + z * w); R[1, 1] = 1 - 2 * (x * x + z * z); R[1, 2] = 2 * (y * z - x * w)
    R[2, 0] = 2 * (x * z - y * w); R[2, 1] = 2 * (y * z + x * w); R[2, 2] = 1 - 2 * (x * x + y * y)
    return R


@nb.njit(cache=True, fastmath=True)
def hf_height(H, px, py):
    fx = (px - HF_X0) / HF_CELL; fy = (py - HF_Y0) / HF_CELL
    ix = int(math.floor(fx)); iy = int(math.floor(fy))
    if ix < 0 or iy < 0 or ix >= HF_NX - 1 or iy >= HF_NY - 1:
        return 0.0
    ax = fx - ix; ay = fy - iy
    return (H[ix, iy] * (1 - ax) * (1 - ay) + H[ix + 1, iy] * ax * (1 - ay) + H[ix, iy + 1] * (1 - ax) * ay + H[ix + 1, iy + 1] * ax * ay)


@nb.njit(cache=True, fastmath=True)
def apply_corr(xs, q, inv_m, invI, r, dvec, mag):
    # generalized inverse mass along dvec at lever r; apply positional impulse of size mag (already / w)
    R = qmat(q)
    # world inverse inertia
    rn0 = r[1] * dvec[2] - r[2] * dvec[1]; rn1 = r[2] * dvec[0] - r[0] * dvec[2]; rn2 = r[0] * dvec[1] - r[1] * dvec[0]
    # body coords of rn
    b0 = R[0, 0] * rn0 + R[1, 0] * rn1 + R[2, 0] * rn2
    b1 = R[0, 1] * rn0 + R[1, 1] * rn1 + R[2, 1] * rn2
    b2 = R[0, 2] * rn0 + R[1, 2] * rn1 + R[2, 2] * rn2
    wgen = inv_m + b0 * b0 * invI[0] + b1 * b1 * invI[1] + b2 * b2 * invI[2]
    lam = mag / wgen
    xs[0] += dvec[0] * lam * inv_m; xs[1] += dvec[1] * lam * inv_m; xs[2] += dvec[2] * lam * inv_m
    # angular: dtheta = I^-1 (r x P)
    o0 = b0 * invI[0] * lam; o1 = b1 * invI[1] * lam; o2 = b2 * invI[2] * lam
    ow0 = R[0, 0] * o0 + R[0, 1] * o1 + R[0, 2] * o2
    ow1 = R[1, 0] * o0 + R[1, 1] * o1 + R[1, 2] * o2
    ow2 = R[2, 0] * o0 + R[2, 1] * o1 + R[2, 2] * o2
    dq = qmul(np.array([0.0, ow0, ow1, ow2]), q)
    for k in range(4):
        q[k] += 0.5 * dq[k]
    nq = math.sqrt(q[0] ** 2 + q[1] ** 2 + q[2] ** 2 + q[3] ** 2)
    for k in range(4):
        q[k] /= nq


@nb.njit(cache=True, fastmath=True)
def rigid_substep(state, X, Q, V, Om, inv_m, invI, CP, ncp, H, SP, SN, SV, soff, cnt, items, origin, cell, dims,
                  caps_a, caps_b, dt, mu, contact_flag, impact):
    S = X.shape[0]
    p = np.zeros(3)
    r = np.zeros(3)
    n = np.zeros(3)
    for s in range(S):
        if state[s] != 2:
            continue
        xo = X[s].copy(); qo = Q[s].copy()
        V[s, 2] -= G_ACC * dt
        fd = math.exp(-1.5 * dt)
        for k in range(3):
            V[s, k] *= fd
            Om[s, k] *= math.exp(-3.0 * dt)
            X[s, k] += V[s, k] * dt
        dq = qmul(np.array([0.0, Om[s, 0], Om[s, 1], Om[s, 2]]), Q[s])
        for k in range(4):
            Q[s, k] += 0.5 * dt * dq[k]
        nq = math.sqrt(Q[s, 0] ** 2 + Q[s, 1] ** 2 + Q[s, 2] ** 2 + Q[s, 3] ** 2)
        for k in range(4):
            Q[s, k] /= nq
        Ro = qmat(qo)
        for c in range(ncp[s]):
            R = qmat(Q[s])
            for k in range(3):
                r[k] = R[k, 0] * CP[s, c, 0] + R[k, 1] * CP[s, c, 1] + R[k, 2] * CP[s, c, 2]
                p[k] = X[s, k] + r[k]
            pen = 0.0
            # ground + heightfield of sleeping shards
            hz = hf_height(H, p[0], p[1])
            if p[2] < hz:
                pen = hz - p[2]
                n[0] = 0.0; n[1] = 0.0; n[2] = 1.0
                mv0 = 0.0; mv1 = 0.0; mv2 = 0.0
                if contact_flag[s] == 0:
                    sp_ = -V[s, 2]
                    if sp_ > impact[s]:
                        impact[s] = sp_
                contact_flag[s] = 1
            else:
                j = nearest_surface(p, SP, cnt, items, origin, cell, dims, 0.005)
                if j >= 0:
                    sd = (p[0] - SP[j, 0]) * SN[j, 0] + (p[1] - SP[j, 1]) * SN[j, 1] + (p[2] - SP[j, 2]) * SN[j, 2] - soff[j]
                    if sd < 0.0:
                        pen = -sd
                        n[0] = SN[j, 0]; n[1] = SN[j, 1]; n[2] = SN[j, 2]
                        mv0 = SV[j, 0] * dt; mv1 = SV[j, 1] * dt; mv2 = SV[j, 2] * dt
                        if contact_flag[s] == 0:
                            contact_flag[s] = 2
                if pen == 0.0:
                    for k in range(caps_b.shape[0]):
                        rr = caps_b[k, 6]
                        if rr <= 0:
                            continue
                        tb = seg_closest(p, caps_b[k, 0:3], caps_b[k, 3:6])
                        q0 = caps_b[k, 0] + (caps_b[k, 3] - caps_b[k, 0]) * tb
                        q1 = caps_b[k, 1] + (caps_b[k, 4] - caps_b[k, 1]) * tb
                        q2 = caps_b[k, 2] + (caps_b[k, 5] - caps_b[k, 2]) * tb
                        d0 = p[0] - q0; d1 = p[1] - q1; d2 = p[2] - q2
                        dd = math.sqrt(d0 * d0 + d1 * d1 + d2 * d2)
                        if dd < rr and dd > 1e-9:
                            pen = rr - dd
                            n[0] = d0 / dd; n[1] = d1 / dd; n[2] = d2 / dd
                            mv0 = q0 - (caps_a[k, 0] + (caps_a[k, 3] - caps_a[k, 0]) * tb)
                            mv1 = q1 - (caps_a[k, 1] + (caps_a[k, 4] - caps_a[k, 1]) * tb)
                            mv2 = q2 - (caps_a[k, 2] + (caps_a[k, 5] - caps_a[k, 2]) * tb)
                            break
            if pen <= 0.0:
                continue
            apply_corr(X[s], Q[s], inv_m[s], invI[s], r, n, pen)
            # static friction against the obstacle's motion
            R = qmat(Q[s])
            pn0 = X[s, 0] + R[0, 0] * CP[s, c, 0] + R[0, 1] * CP[s, c, 1] + R[0, 2] * CP[s, c, 2]
            pn1 = X[s, 1] + R[1, 0] * CP[s, c, 0] + R[1, 1] * CP[s, c, 1] + R[1, 2] * CP[s, c, 2]
            pn2 = X[s, 2] + R[2, 0] * CP[s, c, 0] + R[2, 1] * CP[s, c, 1] + R[2, 2] * CP[s, c, 2]
            po0 = xo[0] + Ro[0, 0] * CP[s, c, 0] + Ro[0, 1] * CP[s, c, 1] + Ro[0, 2] * CP[s, c, 2]
            po1 = xo[1] + Ro[1, 0] * CP[s, c, 0] + Ro[1, 1] * CP[s, c, 1] + Ro[1, 2] * CP[s, c, 2]
            po2 = xo[2] + Ro[2, 0] * CP[s, c, 0] + Ro[2, 1] * CP[s, c, 1] + Ro[2, 2] * CP[s, c, 2]
            d0 = pn0 - po0 - mv0; d1 = pn1 - po1 - mv1; d2 = pn2 - po2 - mv2
            dn = d0 * n[0] + d1 * n[1] + d2 * n[2]
            t0 = d0 - dn * n[0]; t1 = d1 - dn * n[1]; t2 = d2 - dn * n[2]
            tl = math.sqrt(t0 * t0 + t1 * t1 + t2 * t2)
            if tl > 1e-12:
                for k in range(3):
                    r[k] = R[k, 0] * CP[s, c, 0] + R[k, 1] * CP[s, c, 1] + R[k, 2] * CP[s, c, 2]
                tv = np.array([-t0 / tl, -t1 / tl, -t2 / tl])
                corr = tl if tl < mu * pen * 4.0 else tl * 0.35
                apply_corr(X[s], Q[s], inv_m[s], invI[s], r, tv, corr)
        for k in range(3):
            V[s, k] = (X[s, k] - xo[k]) / dt
        dqq = qmul(Q[s], np.array([qo[0], -qo[1], -qo[2], -qo[3]]))
        sg = 1.0 if dqq[0] >= 0 else -1.0
        for k in range(3):
            Om[s, k] = 2.0 * dqq[k + 1] * sg / dt
        # plates slide and drop; contact pushes must not turn into launches
        vh = math.sqrt(V[s, 0] ** 2 + V[s, 1] ** 2)
        if vh > 0.10:
            V[s, 0] *= 0.10 / vh; V[s, 1] *= 0.10 / vh
        if V[s, 2] > 0.06:
            V[s, 2] = 0.06
        wm = math.sqrt(Om[s, 0] ** 2 + Om[s, 1] ** 2 + Om[s, 2] ** 2)
        if wm > 4.0:
            for k in range(3):
                Om[s, k] *= 4.0 / wm


# ---------------- helpers (numpy) ----------------
def unique_edges(T):
    e = np.concatenate([T[:, [0, 1]], T[:, [0, 2]], T[:, [0, 3]], T[:, [1, 2]], T[:, [1, 3]], T[:, [2, 3]]])
    e = np.sort(e, 1)
    return np.unique(e, axis=0)


def kabsch(A, B):
    """R, ca, cb with B ~ R (A - ca) + cb."""
    ca = A.mean(0); cb = B.mean(0)
    Hm = (A - ca).T @ (B - cb)
    U, S, Vt = np.linalg.svd(Hm)
    d = np.sign(np.linalg.det(Vt.T @ U.T))
    D = np.diag([1, 1, d])
    R = Vt.T @ D @ U.T
    return R, ca, cb


def mat2quat(R):
    t = np.trace(R)
    if t > 0:
        s = math.sqrt(t + 1.0) * 2
        q = [0.25 * s, (R[2, 1] - R[1, 2]) / s, (R[0, 2] - R[2, 0]) / s, (R[1, 0] - R[0, 1]) / s]
    elif R[0, 0] > R[1, 1] and R[0, 0] > R[2, 2]:
        s = math.sqrt(1.0 + R[0, 0] - R[1, 1] - R[2, 2]) * 2
        q = [(R[2, 1] - R[1, 2]) / s, 0.25 * s, (R[0, 1] + R[1, 0]) / s, (R[0, 2] + R[2, 0]) / s]
    elif R[1, 1] > R[2, 2]:
        s = math.sqrt(1.0 + R[1, 1] - R[0, 0] - R[2, 2]) * 2
        q = [(R[0, 2] - R[2, 0]) / s, (R[0, 1] + R[1, 0]) / s, 0.25 * s, (R[1, 2] + R[2, 1]) / s]
    else:
        s = math.sqrt(1.0 + R[2, 2] - R[0, 0] - R[1, 1]) * 2
        q = [(R[1, 0] - R[0, 1]) / s, (R[0, 2] + R[2, 0]) / s, (R[1, 2] + R[2, 1]) / s, 0.25 * s]
    q = np.array(q)
    return q / np.linalg.norm(q)


def quat2mat(q):
    return qmat(np.asarray(q, np.float64))


def axis_rot(axis, ang):
    a = np.asarray(axis, float) / np.linalg.norm(axis)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + math.sin(ang) * K + (1 - math.cos(ang)) * K @ K


class Sim:
    def __init__(self):
        g = G.load()
        self.g = g
        self.P0 = g['P'].copy()
        self.x = g['P'].astype(np.float64).copy()
        self.N = len(self.x)
        self.v = np.zeros_like(self.x)
        self.xo = np.zeros_like(self.x)
        T = g['T']
        self.T = T
        vol = g['vol']
        mass = np.zeros(self.N)
        np.add.at(mass, T.ravel(), np.repeat(vol * C.RHO / 4, 4))
        self.w = 1.0 / mass
        self.V0 = vol.copy()
        self.E = unique_edges(T)
        d = self.x[self.E[:, 0]] - self.x[self.E[:, 1]]
        self.L0 = np.linalg.norm(d, axis=1)
        self.L0o = self.L0.copy()
        self.bnodes = g['bnodes']
        self.bmap = g['bmap']
        isb = self.bmap >= 0
        self.surf_edge = isb[self.E[:, 0]] & isb[self.E[:, 1]]
        self.base_comp = np.full(len(self.L0), C.SOFT_COMP)
        self.S2 = g['S2']
        self.F2 = g['F2']
        self.A2 = g['A2']
        self.ns = int(g['owner'].max() + 1)
        self.sh_v = list(g['sh_v'])
        self.node_shard = g['node_shard']
        self.rng = np.random.default_rng(C.SEED + 1)
        self.H = np.zeros((HF_NX, HF_NY))
        self.caps_prev = CH.fingers(0.0)
        self.frame = 0

    def surface(self):
        V = self.S2 @ self.x[self.bnodes]
        N = G.normals(V, self.F2, self.A2)
        return V, N

    def coat_arrays(self, coat_node):
        cov = np.zeros(self.N)
        cov[self.bnodes] = coat_node
        ce = np.minimum(cov[self.E[:, 0]], cov[self.E[:, 1]]) * self.surf_edge
        comp = self.base_comp / (1.0 + C.COAT_STIFF * ce)
        yl = np.where(ce > 0.5, C.YIELD_COAT, C.YIELD_IN)
        return comp, yl

    def step_soft(self, t0, t1, coat_node, contact):
        comp, yl = self.coat_arrays(coat_node)
        S = C.SUBSTEPS
        dt = (t1 - t0) / S
        ca = CH.fingers(t0)
        for s in range(S):
            cb = CH.fingers(t0 + (s + 1) * dt)
            soft_substep(self.x, self.v, self.xo, self.w, self.E, self.L0, comp, self.T, self.V0, 1e-14, ca, cb, dt,
                         C.DAMP, C.GROUND_MU, C.FINGER_MU, C.COAT_T, contact)
            ca = cb
        flow = plastic_edges(self.x, self.E, self.L0, yl, self.L0o, 0.0)
        return flow


def settle(sim, frames=24):
    contact = np.zeros(CH.fingers(0.0).shape[0])
    coat = np.ones(len(sim.bnodes))
    for f in range(frames):
        sim.step_soft(-1.0, -1.0 + 1.0 / C.FPS, coat, contact)
    sim.v[:] = 0


def fps_sample(P, k, rng):
    if len(P) <= k:
        return np.arange(len(P))
    idx = [int(rng.integers(len(P)))]
    d = np.linalg.norm(P - P[idx[0]], axis=1)
    for _ in range(k - 1):
        j = int(np.argmax(d))
        idx.append(j)
        d = np.minimum(d, np.linalg.norm(P - P[j], axis=1))
    return np.array(idx)


class Shards:
    def __init__(self, sim, V, N):
        g = sim.g
        self.sim = sim
        rng = sim.rng
        ns = sim.ns
        self.ns = ns
        self.I = [np.asarray(v, np.int64) for v in g['sh_v']]
        self.B = [np.asarray(b, np.int64) for b in g['sh_b']]
        self.rest = [V[I].copy() for I in self.I]
        self.rad = np.array([math.sqrt(np.mean(np.sum((r - r.mean(0)) ** 2, 1))) for r in self.rest])
        nrm = np.array([N[I].mean(0) for I in self.I])
        self.n0 = nrm / np.linalg.norm(nrm, axis=1, keepdims=True)
        self.bottom = self.n0[:, 2] < -0.6
        lo, hi = C.CRACK_EPS
        self.thr0 = lo + (hi - lo) * rng.random(ns)
        side = np.abs(self.n0[:, 1]) > 0.7
        self.thr0[side] *= C.SIDE_TOUGH
        self.thr = self.thr0.copy()
        self.state = np.zeros(ns, np.int64)
        self.t_crack = np.full(ns, -1.0)
        self.f_crack = np.full(ns, -1, np.int64)
        self.rest_g = [None] * ns
        self.last_crack_t = -9.0
        self.delay = np.zeros(ns)
        self.Wc = [None] * ns
        self.Nc = [None] * ns
        self.cc = np.zeros((ns, 3))
        self.Rp = np.tile(np.eye(3), (ns, 1, 1))
        self.tilt_ax = np.zeros((ns, 3))
        self.tilt_ang = np.zeros(ns)
        self.Rrel = np.tile(np.eye(3), (ns, 1, 1))
        self.trel = np.zeros((ns, 3))
        self.t_prev = np.zeros((ns, 3))
        self.still = np.zeros(ns, np.int64)
        self.free_t = np.zeros(ns)
        self.eps_prev = np.zeros(ns)
        # vertex -> shard (for surface offsets) and shard adjacency
        nv = len(V)
        self.vshard = np.full(nv, -1, np.int64)
        for s_, I in enumerate(self.I):
            self.vshard[I] = s_
        cnt = {}
        for s_, I in enumerate(self.I):
            for v in I:
                cnt.setdefault(int(v), []).append(s_)
        adj = [set() for _ in range(ns)]
        for v, lst in cnt.items():
            for a in lst:
                for b in lst:
                    if a != b:
                        adj[a].add(b)
        self.adj = [sorted(a) for a in adj]
        # rigid state
        KMAX = 40
        self.X = np.zeros((ns, 3)); self.Q = np.zeros((ns, 4)); self.Q[:, 0] = 1
        self.Vl = np.zeros((ns, 3)); self.Om = np.zeros((ns, 3))
        self.inv_m = np.zeros(ns); self.invI = np.zeros((ns, 3))
        self.CP = np.zeros((ns, KMAX, 3)); self.ncp = np.zeros(ns, np.int64)
        self.bcp = [None] * ns
        self.allpts = [None] * ns
        self.contact_flag = np.zeros(ns, np.int64)
        self.impact = np.zeros(ns)
        self.was_ground = np.zeros(ns, bool)
        self.events = []

    def coat_node(self):
        return (self.state[self.sim.node_shard] == 0).astype(np.float64)

    def soff(self):
        st = np.where(self.vshard >= 0, self.state[np.maximum(self.vshard, 0)], 9)
        return np.where((st <= 1) | (st == 4), C.COAT_T, 0.0)

    def glue(self, s, f, t, V, eps):
        """The coat cracks around this plate, but the plate stays stuck to the filling for now."""
        self.state[s] = 4
        self.t_crack[s] = t
        self.rest_g[s] = V[self.I[s]].copy()
        lo, hi = C.RELEASE_DELAY
        self.delay[s] = lo + (hi - lo) * self.sim.rng.random()
        for b in self.adj[s]:
            self.thr[b] = max(self.thr0[b] * 0.8, self.thr[b] * 0.93)
        c = V[self.I[s]].mean(0)
        area = len(self.I[s]) * (C.BL / (C.NX * 4)) ** 2
        self.events.append(('crack', f, s, c.tolist(), float(area), float(eps)))

    def crack(self, s, f, t, V, N, eps, event=True):
        rng = self.sim.rng
        I = self.I[s]
        self.state[s] = 1
        self.t_crack[s] = t
        self.f_crack[s] = f
        W = V[I].copy(); Nn = N[I].copy()
        self.Wc[s] = W; self.Nc[s] = Nn
        c = W.mean(0)
        self.cc[s] = c
        pts = np.concatenate([W + Nn * 0.0002, W + Nn * C.COAT_T]) - c
        Iner = (np.sum(pts * pts, 1)[:, None, None] * np.eye(3)[None] - pts[:, :, None] * pts[:, None, :]).sum(0)
        evals, evec = np.linalg.eigh(Iner)
        if np.linalg.det(evec) < 0:
            evec[:, 2] *= -1
        self.Rp[s] = evec
        area = len(I) * (C.BL / (C.NX * 4)) ** 2
        m = 900.0 * area * C.COAT_T
        pm = m / len(pts)
        self.inv_m[s] = 1.0 / m
        self.invI[s] = 1.0 / np.maximum(evals * pm, 1e-12)
        bl = np.unique(self.B[s].ravel())
        sel_b = bl[fps_sample(W[bl], 14, rng)]
        sel_i = fps_sample(W, 5, rng)
        sel = np.unique(np.concatenate([sel_b, sel_i]))
        cps = np.concatenate([W[sel] + Nn[sel] * 0.0002, W[sel] + Nn[sel] * C.COAT_T]) - c
        k = min(len(cps), self.CP.shape[1])
        self.CP[s, :k] = (cps[:k] @ evec)
        self.ncp[s] = k
        self.bcp[s] = cps[:k]
        self.allpts[s] = pts
        nb_ = Nn.mean(0); nb_ /= np.linalg.norm(nb_)
        tang = np.cross(nb_, rng.normal(size=3)); tang /= np.linalg.norm(tang)
        self.tilt_ax[s] = tang
        self.tilt_ang[s] = math.radians(C.TILT_DEG[0] + (C.TILT_DEG[1] - C.TILT_DEG[0]) * rng.random())
        side = abs(nb_[2]) < 0.45
        if event:
            lo, hi = C.RELEASE_DELAY
            self.delay[s] = lo + (hi - lo) * rng.random()
            for b in self.adj[s]:
                self.thr[b] = max(self.thr0[b] * 0.8, self.thr[b] * 0.93)
        self.Rrel[s] = np.eye(3)
        self.trel[s] = c
        self.t_prev[s] = c
        if event:
            self.events.append(('crack', f, s, c.tolist(), float(area), float(eps)))
        self.f_crack[s] = f

    def kin_pose(self, s, t, V, N):
        I = self.I[s]
        Y = V[I]
        R, ca, cb = kabsch(self.Wc[s], Y)
        resid = Y - ((self.Wc[s] - ca) @ R.T + cb)
        mis = math.sqrt(np.mean(np.sum(resid ** 2, 1))) / max(self.rad[s], 1e-6)
        a = min(1.0, max(0.0, (t - self.t_crack[s]) / 0.18))
        a = a * a * (3 - 2 * a)
        Rt = axis_rot(R @ self.tilt_ax[s], self.tilt_ang[s] * a)
        Rr = Rt @ R
        nn = N[I].mean(0); nn /= np.linalg.norm(nn)
        P = (self.Wc[s] - ca) @ Rr.T + cb
        d = np.sum((Y - P) * N[I], 1)
        shift = max(0.0, d.max()) + 0.00035 * a
        if shift > C.SHIFT_RELEASE:
            mis = max(mis, C.RELEASE_EPS * 1.01)
        return Rr, cb + shift * nn, mis, nn

    def release(self, s, f, Rr, tw, nn, kick=None):
        rng = self.sim.rng
        self.state[s] = 2
        self.X[s] = tw
        self.Q[s] = mat2quat(Rr @ self.Rp[s])
        vel = (tw - self.t_prev[s]) * C.FPS
        sp = np.linalg.norm(vel)
        if sp > C.RELEASE_VMAX:
            vel *= C.RELEASE_VMAX / sp
        # a cracked plate comes loose gently: it keeps the surface's motion, no pop
        self.Vl[s] = vel + nn * C.RELEASE_POP * rng.random()
        if kick is not None:
            self.Vl[s] += kick * C.KICK_SCALE
        self.Om[s] = rng.normal(size=3) * C.RELEASE_SPIN
        self.free_t[s] = 0.0
        self.events.append(('release', f, s, tw.tolist()))

    def bake(self, s):
        R = quat2mat(self.Q[s])
        P = self.allpts[s] @ (R @ self.Rp[s].T).T + self.X[s]
        H = self.sim.H
        ix = np.clip(((P[:, 0] - HF_X0) / HF_CELL).astype(int), 0, HF_NX - 1)
        iy = np.clip(((P[:, 1] - HF_Y0) / HF_CELL).astype(int), 0, HF_NY - 1)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                jx = np.clip(ix + dx, 0, HF_NX - 1); jy = np.clip(iy + dy, 0, HF_NY - 1)
                np.maximum.at(H, (jx, jy), P[:, 2] - 0.0002)


def run(n_frames=C.N_FRAMES, out=C.SIM, verbose=True):
    sim = Sim()
    settle(sim, 24)
    V, N = sim.surface()
    sh = Shards(sim, V, N)
    nb_ = len(sim.bnodes)
    rec_x = np.zeros((n_frames, sim.N, 3), np.float32)
    rec_state = np.zeros((n_frames, sh.ns), np.int8)
    rec_R = np.zeros((n_frames, sh.ns, 3, 3), np.float32)
    rec_t = np.zeros((n_frames, sh.ns, 3), np.float32)
    KC = CH.fingers(0.0).shape[0]
    rec_contact = np.zeros((n_frames, KC), np.float32)
    rec_creak = np.zeros(n_frames, np.float32)
    rec_flow = np.zeros(n_frames, np.float32)
    caps_rec = np.zeros((n_frames, KC, 7), np.float32)
    Vprev = V.copy()
    grips = {}
    t0 = time.time()
    for f in range(n_frames):
        t = f / C.FPS
        if f > 0:
            contact = np.zeros(KC)
            Sv = (V - Vprev) * C.FPS
            soff = sh.soff()
            cnt, items = build_hash(V, HASH_O, HASH_CELL, HASH_D)
            sh.contact_flag[:] = 0
            sh.impact[:] = 0
            tp = (f - 1) / C.FPS
            S = C.SUBSTEPS
            dt = 1.0 / C.FPS / S
            comp, yl = sim.coat_arrays(sh.coat_node())
            ca = CH.fingers(tp)
            for s_ in range(S):
                cb = CH.fingers(tp + (s_ + 1) * dt)
                soft_substep(sim.x, sim.v, sim.xo, sim.w, sim.E, sim.L0, comp, sim.T, sim.V0, 1e-14, ca, cb, dt,
                             C.DAMP, C.GROUND_MU, C.FINGER_MU, C.COAT_T, contact)
                ts_ = tp + (s_ + 1) * dt
                for gi, G in enumerate(getattr(CH, 'GRIPS', [])):
                    on, disp = CH.grip_disp(G, ts_)
                    if on:
                        if gi not in grips:
                            sel = np.where(sim.x[:, 0] * G['side'] > C.BL / 2 - G['zone'])[0]
                            grips[gi] = (sel, sim.x[sel].copy())
                        sel, x0 = grips[gi]
                        sim.x[sel] = x0 + disp
                        sim.v[sel] = 0.0
                    elif gi in grips:
                        del grips[gi]
                rigid_substep(sh.state, sh.X, sh.Q, sh.Vl, sh.Om, sh.inv_m, sh.invI, sh.CP, sh.ncp, sim.H, V, N, Sv, soff,
                              cnt, items, HASH_O, HASH_CELL, HASH_D, ca, cb, dt, 0.7, sh.contact_flag, sh.impact)
                ca = cb
            rec_flow[f] = plastic_edges(sim.x, sim.E, sim.L0, yl, sim.L0o, C.RECOVER / C.FPS)
            rec_contact[f] = contact
            Vprev = V
            V, N = sim.surface()
        caps = CH.fingers(t)
        caps_rec[f] = caps
        # intact shards: crack check (the coat cracks where it is pressed; far from a pressing finger it needs more strain)
        cand = []
        creak = 0.0
        act = caps[rec_contact[f] > 0] if f > 0 else caps[:0]
        for s_ in range(sh.ns):
            if sh.state[s_] != 0 or sh.bottom[s_]:
                continue
            Y = V[sh.I[s_]]
            R, ca_, cb_ = kabsch(sh.rest[s_], Y)
            resid = Y - ((sh.rest[s_] - ca_) @ R.T + cb_)
            eps = math.sqrt(np.mean(np.sum(resid ** 2, 1))) / sh.rad[s_]
            near = 1e9
            cen = Y.mean(0)
            for c_ in act:
                a_, b_, r_ = c_[:3], c_[3:6], c_[6]
                ab = b_ - a_
                tt = min(1.0, max(0.0, float((cen - a_) @ ab / (ab @ ab))))
                near = min(near, float(np.linalg.norm(cen - (a_ + tt * ab))) - r_)
            thr = sh.thr[s_] * (1.0 if near < C.NEAR_D else (C.FAR_MULT if t < C.LATE_T else C.FAR_MULT_LATE))
            if eps > 0.55 * thr and eps > sh.eps_prev[s_]:
                creak += (eps - sh.eps_prev[s_]) / thr
            sh.eps_prev[s_] = eps
            if eps > thr:
                cand.append((eps / thr, s_, eps))
        rec_creak[f] = creak
        cand.sort(reverse=True)
        # pacing: the coat gives way across the whole squish, not all on the first press
        n_done = int(np.sum(sh.state != 0)) - int(np.sum(sh.state[sh.bottom] != 0))
        crackable = int(np.sum(~sh.bottom))
        cap = crackable * min(1.0, max(0.0, (t - C.PACE_T0) / (C.PACE_T1 - C.PACE_T0))) + C.PACE_SLACK
        if t - sh.last_crack_t >= C.CRACK_GAP:
            for _, s_, eps in cand[:C.MAX_CRACKS_PER_FRAME]:
                if n_done >= cap:
                    break
                sh.crack(s_, f, t, V, N, eps) if C.CRACK_RIGID else sh.glue(s_, f, t, V, eps)
                sh.last_crack_t = t
                n_done += 1
        # cracked plates stay glued on and follow the squish (the crack shows as a gap), then peel off gently
        for s_ in range(sh.ns):
            if sh.state[s_] != 4:
                continue
            I = sh.I[s_]
            Y = V[I]
            R_, ca_, cb_ = kabsch(sh.rest_g[s_], Y)
            peel = math.sqrt(np.mean(np.sum((Y - ((sh.rest_g[s_] - ca_) @ R_.T + cb_)) ** 2, 1))) / sh.rad[s_]
            nn = N[I].mean(0); nn /= np.linalg.norm(nn)
            age = t - sh.t_crack[s_]
            side = nn[2] < 0.55
            if peel > C.PEEL_EPS or (side and age > sh.delay[s_]) or age > sh.delay[s_] * 3 + 3.0:
                sh.crack(s_, f, t, V, N, 0.0, event=False)
                sh.t_prev[s_] = Vprev[I].mean(0) if f > 0 else Y.mean(0)
                sh.release(s_, f, np.eye(3), Y.mean(0), nn)
        # cracked shards ride the surface until they pop off
        for s_ in range(sh.ns):
            if sh.state[s_] == 1:
                Rr, tw, mis, nn = sh.kin_pose(s_, t, V, N)
                rel = False
                kick = None
                if mis > C.RELEASE_EPS:
                    rel = True
                if (t - sh.t_crack[s_]) > sh.delay[s_] and nn[2] < 0.55:
                    rel = True
                if (t - sh.t_crack[s_]) > sh.delay[s_] * 4 + 2.0:
                    rel = True
                pts = sh.bcp[s_] @ Rr.T + tw
                for k in range(KC):
                    a_, b_, r_ = caps[k, :3], caps[k, 3:6], caps[k, 6]
                    ab = b_ - a_
                    tt = np.clip(((pts - a_) @ ab) / (ab @ ab), 0, 1)
                    dd = np.linalg.norm(pts - (a_ + tt[:, None] * ab), axis=1).min()
                    if dd < r_ + 0.0025:
                        rel = True
                        away_ = tw - (a_ + b_) / 2
                        away_[2] = 0
                        away_ /= max(np.linalg.norm(away_), 1e-6)
                        kick = away_ * 0.10
                        break
                if rel:
                    sh.release(s_, f, Rr, tw, nn, kick)
                else:
                    sh.Rrel[s_] = Rr
                    sh.trel[s_] = tw
                    sh.t_prev[s_] = tw
        # free shards: fingers flick loose shards off the top; sleep on the board
        for s_ in range(sh.ns):
            if sh.state[s_] != 2:
                continue
            sh.free_t[s_] += 1.0 / C.FPS
            R = quat2mat(sh.Q[s_])
            for k in range(KC):
                a_, b_, r_ = caps[k, :3], caps[k, 3:6], caps[k, 6]
                ab = b_ - a_
                p_ = sh.X[s_]
                tt = np.clip(((p_ - a_) @ ab) / (ab @ ab), 0, 1)
                dd = np.linalg.norm(p_ - (a_ + tt * ab))
                if dd < r_ + 0.012 and sh.contact_flag[s_] == 2:
                    away_ = p_ - (a_ + b_) / 2
                    away_[2] = 0.3 * abs(away_[2]) + 0.002
                    away_ /= max(np.linalg.norm(away_), 1e-6)
                    sh.Vl[s_] += away_ * 0.06 * C.KICK_SCALE
            ground = sh.contact_flag[s_] == 1
            if ground and not sh.was_ground[s_] and sh.impact[s_] > 0.05:
                sh.events.append(('land', f, s_, sh.X[s_].tolist(), float(sh.impact[s_])))
            sh.was_ground[s_] = ground
            calm = np.linalg.norm(sh.Vl[s_]) < 0.02 and np.linalg.norm(sh.Om[s_]) < 1.5
            sh.still[s_] = sh.still[s_] + 1 if (ground and calm) else 0
            if sh.still[s_] >= 8 or (ground and sh.free_t[s_] > 5.0):
                sh.state[s_] = 3
                sh.Vl[s_] = 0; sh.Om[s_] = 0
                sh.bake(s_)
            sh.Rrel[s_] = R @ sh.Rp[s_].T
            sh.trel[s_] = sh.X[s_]
        rec_x[f] = sim.x
        rec_state[f] = sh.state
        rec_R[f] = sh.Rrel
        rec_t[f] = sh.trel
        if verbose and (f % 30 == 0 or f == n_frames - 1):
            print(f"frame {f} t={t:.2f}s states {np.bincount(sh.state, minlength=4).tolist()} "
                  f"zmax {sim.x[:, 2].max():.4f} {time.time() - t0:.1f}s", flush=True)
    Wc = np.array([w if w is not None else np.zeros((0, 3)) for w in sh.Wc], dtype=object)
    Nc = np.array([w if w is not None else np.zeros((0, 3)) for w in sh.Nc], dtype=object)
    np.savez(out, x=rec_x, state=rec_state, R=rec_R, t=rec_t, contact=rec_contact, creak=rec_creak, flow=rec_flow,
             caps=caps_rec, f_crack=sh.f_crack, cc=sh.cc, Wc=Wc, Nc=Nc, bottom=sh.bottom,
             events=np.array(json.dumps(sh.events)))
    print('saved', out, 'events', len(sh.events), 'time', time.time() - t0)
    return sh


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('--frames', type=int, default=C.N_FRAMES)
    ap.add_argument('--out', default=C.SIM)
    a = ap.parse_args()
    run(a.frames, a.out)
