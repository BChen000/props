"""Post-processes traced G-buffers (denoise + painted textures, then the director's coverage table).

    python3 post_loop.py --once     # everything traced so far, then exit
    python3 post_loop.py            # keep watching build/g while render_gbuf.py runs (touch build/post_stop to end)
"""
import os
import subprocess
import sys
import time

once = "--once" in sys.argv
while True:
    todo = []
    for f in sorted(os.listdir("build/g")):
        if f.endswith("_I.u8"):
            pre = f[:-5]
            if not os.path.exists(f"build/g/{pre}_D.f16") and os.path.exists(f"build/g/{pre}_D.f32"):
                todo.append(pre)
    for pre in todo:
        name, tag = (pre[:-5], "gate") if pre.endswith("_gate") else (pre, "")
        subprocess.run([sys.executable, "textures.py", name + ("+gate" if tag else "")], check=True)
        if not tag:
            subprocess.run([sys.executable, "-c", f"import director; director.coverage('{name}')"], check=True)
    if once or os.path.exists("build/post_stop"):
        break
    time.sleep(20)
