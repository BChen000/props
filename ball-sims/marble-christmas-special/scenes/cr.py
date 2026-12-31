"""Cloud renderer with the scene API the Shorts are written against (start, animate, world, light, marbles, snowfall, camera, save)."""
import math, os, subprocess, sys
import numpy as np
import xlib
from paths import *
xlib.XR = os.environ.get('XR', ENG + '/xr')
from scipy.spatial.transform import Rotation as Ro
JOBS = BUILD + '/jobs'
st = {}


def start(F, W=1080, H=1920, fps=30, samples=20, exposure=0.0, bloom=.55, thr=1.1, look='', view='', sat=1.0, rt=True, gain=1.0):
    if os.environ.get('WIDE'): W, H = 1920, 1080
    st.clear(); st.update(F=F, W=W, H=H, fps=fps, ex=1.15 * gain * 2 ** exposure, bloom=bloom / .45, meta={}, dyn=[], sun=False)


def finish_mesh(M, dyn_glow=0.0):
    st['M'] = M; F = st['F']; out = []; base = M.nglow; M.nglow += len(M.dyn)
    for i, d in enumerate(M.dyn):
        for j, (V, N, uv, vc, T, m, g) in enumerate(d): d[j] = (V, N, uv, vc, T, m, np.where(g < 0, base + i, g))
        out.append(i)
    st['base'] = base; st['DX'] = np.tile(np.array([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0], np.float32), (F, max(1, len(M.dyn)), 1)); st['glow'] = np.ones((F, max(1, M.nglow)), np.float32); st['glow'][:, base:] = dyn_glow
    return out


def animate(o, loc=None, rot=None, scale=None, glow=None):
    F = st['F']; A = np.tile(np.eye(3), (F, 1, 1)) if rot is None else np.array(rot, float)
    if scale is not None: s = np.asarray(scale, float); A = A * (s[:, None, None] if s.ndim == 1 else s[:, None, :])
    X = st['DX'][:, o].reshape(F, 3, 4); X[:, :, :3] = A
    if loc is not None: X[:, :, 3] = loc
    st['DX'][:, o] = X.reshape(F, 12)
    if glow is not None: st['glow'][:, st['base'] + o] = glow


def world(z=(.004, .008, .03), h=(.03, .05, .12), stars=1.0, aurora=None, strength=1.0, glow=None, moon=0):
    st['meta'].update(sky0=tuple(np.array(z) * strength), sky1=tuple(np.array(h) * strength), skymode=1, stars=stars, aurora=tuple(np.array(aurora) * .8) if aurora else (0, 0, 0), moon=moon)


def light(kind, loc=(0, 0, 5), look=(0, 0, 0), energy=1.0, col=(1, 1, 1), size=.1, shadow=True, name='', reach=None):
    if kind == 'SUN': st['meta'].update(key=tuple(np.array(loc, float) - np.array(look)), keycol=tuple(np.array(col) * energy / math.pi), keytan=max(.03, size * .8), hl=1.8)
    elif kind == 'AREA': st['M'].bulbs.append([*loc, 60.0, *(np.array(col) * energy / 9.87 * .8), 0])


def _q(rot):
    q = Ro.from_matrix(rot.reshape(-1, 3, 3)).as_quat().reshape(rot.shape[:2] + (4,)); return (np.clip(q, -1, 1) * 32767).astype(np.int16)


KIND = {'plastic': (0, 0, 0), 'metal': (1, 0, 0), 'mint': (0, 1, 0), 'stripe': (0, 3, 0), 'dots': (0, 4, 0), 'ornament': (1, 0, 0), 'glow': (0, 0, 1.6), 'band': (1, 2, 0), 'half': (0, 5, 0), 'glass': (0, 0, 0)}


def marbles(name, pos, rad, col, kind, col2=None, rot=None, cache_dir=None, seg=48):
    F, M = pos.shape[:2]; a = np.zeros((M, 10), np.float32); a[:, 0] = rad; a[:, 1:4] = col; a[:, 4:7] = 1 if col2 is None else col2; k = [KIND[x] for x in np.broadcast_to(kind, (M,))]; a[:, 7:10] = k
    p = st.setdefault('mb', []); p.append((np.asarray(pos, np.float32), a, _q(rot) if rot is not None else np.tile(np.array([0, 0, 0, 32767], np.int16), (F, M, 1))))


def snowfall(center=(0, 0, 2), size=(8, 8, 8), n=2500, r=.012, vel=(.25, .05, -.8), col=(.9, .94, 1.0), emit=.55, seed=1, bright=.8):
    L = float(max(size)); st['meta'].update(snow=(n * (L ** 3) / np.prod(size) * .9, L, r, -vel[2], vel[0], vel[1]), snowcol=tuple(np.array(col) * bright))


def camera(pos, look, fov=45, W=None, H=None, roll=None, F=1, clip=400):
    if os.environ.get('WIDE'):      # closer, lower or wider for the 16:9 cut: 'distance,look dz,fov'
        k, dz, df = [float(x) for x in os.environ['WIDE'].split(',')] if ',' in os.environ['WIDE'] else (1, 0, 0); pos = np.asarray(pos, float); look = np.asarray(look, float); pos, look = np.broadcast_to(pos, (F, 3)), np.broadcast_to(look, (F, 3)); pos = look + (pos - look) * k; pos = pos + (0, 0, dz); look = look + (0, 0, dz); fov = np.asarray(fov, float) + df
    st['cam'] = (pos, look, fov)


def job(name):
    M = st['M']; F = st['F']; j = xlib.Job(f'{JOBS}/{name}', M, F, st['fps']); j.meta.update(dict(bake=(32, 160, 2), bulbk=1.0, aathr=.075, bakever=2)); j.meta.update(st['meta']); j.meta.update(st.get('extra', {})); j.camera(*st['cam'], exposure=st.get('exv', st['ex'])); j.cam[:, 14] = st['bloom']; j.cam[:, 12] = st.get('vig', .22)
    if 'fade' in st: j.cam[:, 11] = st['fade']
    if M.dyn: j.arr['DX.f32'] = st['DX']
    if M.nglow: j.arr['glow.f32'] = st['glow']
    if 'mb' in st:
        P, A, Q = zip(*st['mb']); j.marbles(np.concatenate(P, 1), np.concatenate(A, 0), np.concatenate(Q, 1))
    for k in ('pl.f32', 'gains.f32', 'tex.f32', 'poff.i32', 'pdat.f32', 'focus.f32'):
        if k in st: j.arr[k] = st[k]
    j.write(); return j


def save(path, out):
    st['name'] = out; st['job'] = job(out)


def preview(path, frames, W=360, H=640, spp=10, cols=4, engine=''):
    if st['W'] > st['H']: W, H, cols = 640, 360, 3
    st['job'].stills([f - 1 for f in frames], path, W, H, 3, cols)


def render(out):
    j = st['job']; j.video(out, st['W'], st['H'], 3)
