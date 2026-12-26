"""Steps that come and go: every frame is painted twice, on the full set and on the set without steps, and mixed step by
step. A step's own pixels, the glow round it and the shadow it throws all fade with it.
"""
import cv2
import numpy as np

import compositor as C
import scene as S


class Ghost:
    def __init__(self, full, bare, full_boxes, bare_boxes, shown):
        """shown(t) -> how much of every step can be seen, 0..1."""
        self.full, self.bare, self.boxes, self.shown = full, bare, (full_boxes, bare_boxes), shown
        T, (h, w) = S.T, (S.H, S.W)
        ids = full.I
        own = np.zeros((T, h, w), np.float32)                   # each step's own pixels (tread and pillar)
        for k in range(T):
            m = ((ids == S.OID_TILE0 + k) | (ids == S.OID_PILLAR0 + k)).astype(np.float32)
            own[k] = C.down2(m)
        self.own = own
        # a floor pixel belongs to the step whose shadow would fall on it
        Z = full.Z[::2, ::2]
        d = C.dirs_block(0, 0, C.W2, C.H2)[::2, ::2]
        P = C.CAM32 + d * np.where(Z < 1e6, Z, 0)[..., None]
        L = S.light_dir()
        s = -P[..., 2] / (L[2] if abs(L[2]) > 1e-3 else 1e-3)
        u = np.clip((P[..., 0] + s * L[0]) / S.DX, 0, T - 1.001)
        self.k0 = u.astype(np.uint8)
        self.fr = (u - self.k0).astype(np.float32)
        self.rest = np.clip(1 - own.sum(0), 0, 1)
        q = 4                                                    # the glow round a step reaches past its edge
        self.near = np.stack([cv2.resize(np.minimum(1, 1.8 * cv2.GaussianBlur(cv2.resize(o, (w // q, h // q), interpolation=cv2.INTER_AREA),
                              (0, 0), 0.011 * h / q)), (w, h)) for o in own]).astype(np.float32)

    def render(self, f, **k):
        v = self.shown(f / S.FPS).astype(np.float32)
        if v.max() < 0.004:
            C.set_boxes(self.boxes[1])
            return self.bare.render(f, **k)
        C.set_boxes(self.boxes[0])
        a = self.full.render(f, **k)
        if v.min() > 0.996:
            return a
        C.set_boxes(self.boxes[1])
        b = self.bare.render(f, **k)
        w = cv2.LUT(self.k0, np.resize(v, 256)) * (1 - self.fr) + cv2.LUT(self.k0, np.resize(np.append(v[1:], v[-1]), 256)) * self.fr
        for i in range(S.T):
            if v[i] > 0.004:
                np.maximum(w, self.near[i] * v[i], out=w)
        w *= self.rest
        for i in range(S.T):
            if v[i] > 0.004:
                w += self.own[i] * v[i]
        w = np.clip(w, 0, 1)
        return cv2.blendLinear(a, b, w, 1 - w)
