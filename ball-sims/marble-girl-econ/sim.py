"""sim: the episode's marbles with real physics (pybullet): the town jar starts with 30 marbles and 30 more rain in
when "someone made more marbles"; the price tube starts with 5 and 5 more drop in when the shop raises its price.

  python sim.py        -> build/sim.npz: pos (frames, n, 3), quat (frames, n, 4), color index, group, born frame;
                          clacks (frame, intensity, group) for the sound
"""
import json
import os
import sys

import numpy as np
import pybullet as p

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from layout import (DESK_Z, FPS, JAR, MARBLE_R, POUR, T_OFF, TUBE, TUBE_DROP)  # noqa: E402

OUT = os.path.join(HERE, 'build', 'sim.npz')
SUB = 20                      # physics steps per frame


def ring_walls(c, r_in, h, n=28, th=0.004):
    """A cylinder of thin boxes (static), inner radius r_in, from c.z to c.z + h."""
    ids = []
    for i in range(n):
        a = 2 * np.pi * i / n
        w = 2 * (r_in + th) * np.tan(np.pi / n) + 0.001
        col = p.createCollisionShape(p.GEOM_BOX, halfExtents=[th / 2, w / 2, h / 2])
        pos = [c[0] + (r_in + th / 2) * np.cos(a), c[1] + (r_in + th / 2) * np.sin(a), c[2] + h / 2]
        q = p.getQuaternionFromEuler([0, 0, a])
        ids.append(p.createMultiBody(0, col, -1, pos, q))
    return ids


def marble(pos, r=MARBLE_R):
    col = p.createCollisionShape(p.GEOM_SPHERE, radius=r)
    b = p.createMultiBody(0.005, col, -1, pos)
    p.changeDynamics(b, -1, restitution=0.35, lateralFriction=0.45, rollingFriction=0.0004, spinningFriction=0.0008,
                     linearDamping=0.04, angularDamping=0.04)
    return b


def main():
    tl = json.load(open(os.path.join(HERE, 'build', 'voice', 'timeline.json')))
    dur = tl['duration'] + T_OFF + 0.6
    nf = int(np.ceil(dur * FPS))
    p.connect(p.DIRECT)
    p.setGravity(0, 0, -9.81)
    p.setTimeStep(1.0 / (FPS * SUB))
    p.setPhysicsEngineParameter(numSolverIterations=30)
    plane = p.createCollisionShape(p.GEOM_PLANE)
    p.createMultiBody(0, plane, -1, [0, 0, DESK_Z])
    rng = np.random.default_rng(3)
    jc = np.array([JAR['x'], JAR['y'], DESK_Z])
    ring_walls(jc, JAR['r_in'], JAR['h'])
    bot = p.createCollisionShape(p.GEOM_CYLINDER, radius=JAR['r_in'] + 0.004, height=JAR['bottom'])
    p.createMultiBody(0, bot, -1, list(jc + [0, 0, JAR['bottom'] / 2]))
    tc = np.array([TUBE['x'], TUBE['y'], DESK_Z + TUBE['base']])
    ring_walls(tc, TUBE['r_in'], TUBE['h'], n=16, th=0.002)
    tb = p.createCollisionShape(p.GEOM_CYLINDER, radius=TUBE['r_in'] + 0.002, height=0.004)
    p.createMultiBody(0, tb, -1, list(tc + [0, 0, 0.002]))

    bodies, group, born, color = [], [], [], []

    def spawn(pos, g, f, ci):
        b = marble(pos)
        bodies.append(b)
        group.append(g)
        born.append(f)
        color.append(ci)
        return b

    # settle the starting marbles before frame 0
    for i in range(30):
        a = rng.uniform(0, 2 * np.pi)
        r = rng.uniform(0, JAR['r_in'] - MARBLE_R - 0.002)
        spawn([jc[0] + r * np.cos(a), jc[1] + r * np.sin(a), DESK_Z + 0.03 + i * 0.012], 'jar', 0, int(rng.integers(9)))
    for i in range(5):
        spawn(list(tc + [0, 0, 0.012 + i * 0.025]), 'tube', 0, int(rng.integers(9)))
    for _ in range(int(3.0 * FPS * SUB)):
        p.stepSimulation()
    # the pour: 30 marbles rain into the jar's mouth over POUR seconds; the price: 5 drop into the tube
    events = []
    t0, t1 = POUR
    for i in range(30):
        events.append((int(round((t0 + (t1 - t0) * (i / 29) ** 0.9 + rng.uniform(-0.03, 0.03)) * FPS)), 'jar'))
    for i, td in enumerate(TUBE_DROP):
        events.append((int(round(td * FPS)), 'tube'))
    events.sort()
    pos = np.zeros((nf, 70, 3), np.float32)
    quat = np.zeros((nf, 70, 4), np.float32)
    clacks = []
    ev = 0
    prev_v = {}
    for f in range(nf):
        while ev < len(events) and events[ev][0] <= f:
            fr, g = events[ev]
            if g == 'jar':
                a = rng.uniform(0, 2 * np.pi)
                r = rng.uniform(0, 0.022)
                b = spawn([jc[0] + r * np.cos(a), jc[1] + r * np.sin(a), DESK_Z + JAR['h'] + 0.22 + rng.uniform(0, 0.04)],
                          'jar', fr, int(rng.integers(9)))
                p.resetBaseVelocity(b, [rng.uniform(-0.05, 0.05), rng.uniform(-0.05, 0.05), -0.6])
            else:
                spawn(list(tc + [0, 0, TUBE['h'] + 0.10]), 'tube', fr, int(rng.integers(9)))
            ev += 1
        for _ in range(SUB):
            p.stepSimulation()
        for i, b in enumerate(bodies):
            ps, q = p.getBasePositionAndOrientation(b)
            pos[f, i] = ps
            quat[f, i] = (q[3], q[0], q[1], q[2])            # w x y z (Blender order)
            v = np.array(p.getBaseVelocity(b)[0])
            dv = np.linalg.norm(v - prev_v.get(b, v))
            if dv > 0.25 and f > 0:
                clacks.append((f, float(min(dv / 2.0, 1.0)), 0 if group[i] == 'jar' else 1))
            prev_v[b] = v
    n = len(bodies)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    np.savez(OUT, pos=pos[:, :n], quat=quat[:, :n], color=np.array(color), group=np.array(group), born=np.array(born),
             clacks=np.array(clacks, np.float32).reshape(-1, 3), fps=FPS)
    print('frames', nf, 'marbles', n, 'clacks', len(clacks))


if __name__ == '__main__':
    main()
