"""Path-traces the G-buffer of every broadcast camera (and the gate-up version of the start camera) with gptrace.

    python3 render_gbuf.py                 # every camera in ORDER that isn't traced yet (~2.5-3.5 h on 2 cores)
    python3 render_gbuf.py cam1,cam2       # just these
Each camera takes 3-9 min at 2880x1620 with SAMPLES (4, 4). Post-process with post_loop.py afterwards.
"""
import os
import subprocess
import sys
import time

import set_mesh
import scene

HERE = os.path.dirname(os.path.abspath(__file__))
GATE_CAMS = ["grid_front"]
ORDER = ["finish_headon", "summit_wide", "lastchance", "grid_front", "launch_chase", "hairpin_top", "esses_side",
         "cork_top", "cork_side", "rainbow_headon", "rainbow_side", "bowl", "underpass_long", "tube_low", "summit_side",
         "wide_front", "top_down", "room_wide", "tube_top",
         # close-ups and far views added for the close/far rhythm
         "lastchance_head", "launch_head", "bowl_head", "esses_head", "hairpin_head", "chicane_head", "rainbow_tail",
         "wide_left_t", "wide_back"]
SAMPLES = tuple(int(x) for x in os.environ.get("SAMPLES", "4,4").split(","))
TRACER = os.path.join(HERE, "gptrace")


def compile_tracer():
    if not os.path.exists(TRACER):
        subprocess.run(["gcc", "-O3", "-march=native", "-fopenmp", "-o", TRACER, os.path.join(HERE, "gptrace.c"), "-lm"],
                       check=True)
    return TRACER


def mesh(gate):
    p = os.path.abspath(f"build/set{'_gate' if gate else ''}.bin")
    M, tq = set_mesh.build(gate=gate)
    M.write(p)
    return p


def render(name, meshp, tag=""):
    os.makedirs("build/g", exist_ok=True)
    pre = f"build/g/{name}{tag}"
    if os.path.exists(pre + "_I.u8"):
        return
    st = pre + ".txt"
    scene.write_scene(st, name, meshp, scene.GW, scene.GH, *SAMPLES)
    t = time.time()
    subprocess.run([compile_tracer(), st, pre + ".tmp"], check=True)
    for suf in ("D.f32", "A.f32", "O.f32", "Z.f32", "N.f32", "GA.f32", "GC.f32", "GZ.f32", "preview.ppm", "I.u8"):
        os.replace(f"{pre}.tmp_{suf}", f"{pre}_{suf}")
    print(f"{name}{tag} {time.time() - t:.0f}s", flush=True)


if __name__ == "__main__":
    os.makedirs("build", exist_ok=True)
    compile_tracer()
    names = sys.argv[1].split(",") if len(sys.argv) > 1 else ORDER
    m0 = mesh(False)
    m1 = mesh(True)
    for n in names:
        render(n, m0)
        if n in GATE_CAMS:
            render(n, m1, "_gate")
