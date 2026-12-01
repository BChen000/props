"""Real-ESRGAN x4 (ncnn, CPU) on an RGB image, tiled: python3 tools/girl_upscale.py in.png out.png [model]
Run tools/get_models.py first. A 628x344 screenshot takes about 1 min on 2 cores."""
import os
import sys

import numpy as np
import ncnn
from PIL import Image

MODELS = os.environ.get("MGP_MODELS", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "models"))


def upscale(img, model="realesrgan-x4plus", tile=160, pad=12):
    net = ncnn.Net()
    net.opt.use_vulkan_compute = False
    net.opt.num_threads = 2
    net.load_param(f"{MODELS}/{model}.param")
    net.load_model(f"{MODELS}/{model}.bin")
    a = np.asarray(img.convert("RGB"), np.float32) / 255.0
    H, W = a.shape[:2]
    S = 4
    out = np.zeros((H * S, W * S, 3), np.float32)
    for y0 in range(0, H, tile):
        for x0 in range(0, W, tile):
            y1, x1 = min(H, y0 + tile), min(W, x0 + tile)
            ya, xa = max(0, y0 - pad), max(0, x0 - pad)
            yb, xb = min(H, y1 + pad), min(W, x1 + pad)
            t = np.ascontiguousarray(a[ya:yb, xa:xb].transpose(2, 0, 1))
            ex = net.create_extractor()
            ex.input("data", ncnn.Mat(t))
            _, o = ex.extract("output")
            o = np.array(o).transpose(1, 2, 0)
            oy, ox = (y0 - ya) * S, (x0 - xa) * S
            out[y0 * S:y1 * S, x0 * S:x1 * S] = o[oy:oy + (y1 - y0) * S, ox:ox + (x1 - x0) * S]
            print(f"\r{y0},{x0}", end="", flush=True)
    print()
    return Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8))


if __name__ == "__main__":
    m = sys.argv[3] if len(sys.argv) > 3 else "realesrgan-x4plus"
    upscale(Image.open(sys.argv[1]), m).save(sys.argv[2])
